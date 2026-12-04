"""
utils/auth.py
--------------
All the "behind the scenes" login logic. This file has NO Streamlit UI code
so it is easy to test on its own.

What it does:
  1. Stores users in a small SQLite database file (data/users.db).
  2. Never stores a real password - only a salted PBKDF2 hash of it.
  3. Sign up / sign in with validation and a simple lockout after wrong tries.

Only the Python standard library is used, so requirements.txt needs no change.
"""

import hashlib
import hmac
import os
import re
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

# ----------------------------------------------------------------------
# Settings
# ----------------------------------------------------------------------
_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_DIR = os.path.join(_BASE_DIR, "data")
DB_PATH = os.path.join(DB_DIR, "users.db")

PBKDF2_ITERATIONS = 200_000   # higher = slower for attackers to guess
LOGIN_MAX_ATTEMPTS = 5        # wrong passwords before temporary lock
LOCK_MINUTES = 5              # how long the temporary lock lasts

EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


# ----------------------------------------------------------------------
# Small helpers
# ----------------------------------------------------------------------
def _now() -> datetime:
    return datetime.now(timezone.utc)


def _to_text(moment: datetime) -> str:
    return moment.isoformat()


def _from_text(text: str) -> datetime:
    return datetime.fromisoformat(text)


def normalize_email(email: str) -> str:
    """'  Alice@Mail.COM ' -> 'alice@mail.com' so the same email always matches."""
    return (email or "").strip().lower()


def is_valid_email(email: str) -> bool:
    return bool(EMAIL_PATTERN.match(email))


def check_password_strength(password: str) -> str:
    """Returns an error message, or '' if the password is acceptable."""
    if len(password) < 8:
        return "Password must be at least 8 characters long."
    if not re.search(r"[a-z]", password):
        return "Password must contain a lowercase letter."
    if not re.search(r"[A-Z]", password):
        return "Password must contain an uppercase letter."
    if not re.search(r"\d", password):
        return "Password must contain a number."
    return ""


# ----------------------------------------------------------------------
# Password hashing
# ----------------------------------------------------------------------
def hash_password(password: str) -> str:
    """Turns a password into 'pbkdf2$iterations$salt$hash' (all text).

    A random salt means two users with the same password get different
    hashes. The original password cannot be recovered from the hash."""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return f"pbkdf2${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """Hashes the typed password the same way and compares with the stored one."""
    try:
        _, iterations, salt_hex, digest_hex = stored.split("$")
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iterations),
        )
        # compare_digest avoids timing leaks that normal == can have
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, AttributeError):
        return False


# ----------------------------------------------------------------------
# Database
# ----------------------------------------------------------------------
@contextmanager
def _db():
    """Opens the database, makes sure the tables exist, saves on success."""
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS users (
                   id              INTEGER PRIMARY KEY AUTOINCREMENT,
                   name            TEXT NOT NULL,
                   email           TEXT NOT NULL UNIQUE,
                   password_hash   TEXT NOT NULL,
                   failed_attempts INTEGER NOT NULL DEFAULT 0,
                   locked_until    TEXT,
                   created_at      TEXT NOT NULL
               )"""
        )
        yield conn
        conn.commit()
    finally:
        conn.close()


# ----------------------------------------------------------------------
# Sign up
# ----------------------------------------------------------------------
def sign_up(name: str, email: str, password: str, confirm: str):
    """Creates an account. Returns (ok, message)."""
    name = (name or "").strip()
    email = normalize_email(email)

    if len(name) < 2:
        return False, "Please enter your name (at least 2 characters)."
    if len(name) > 60:
        return False, "Name is too long (maximum 60 characters)."
    if not is_valid_email(email):
        return False, "Please enter a valid email address."
    problem = check_password_strength(password)
    if problem:
        return False, problem
    if password != confirm:
        return False, "Passwords do not match."

    try:
        with _db() as conn:
            conn.execute(
                "INSERT INTO users (name, email, password_hash, created_at) "
                "VALUES (?, ?, ?, ?)",
                (name, email, hash_password(password), _to_text(_now())),
            )
    except sqlite3.IntegrityError:  # the UNIQUE email rule was broken
        return False, "An account with this email already exists. Please sign in."
    return True, "Account created successfully. Please sign in."


# ----------------------------------------------------------------------
# Sign in
# ----------------------------------------------------------------------
def sign_in(email: str, password: str):
    """Checks the login. Returns (ok, message, user_dict_or_None)."""
    email = normalize_email(email)
    if not email or not password:
        return False, "Please enter your email and password.", None

    wrong = "Invalid email or password."  # same message for both cases on purpose

    with _db() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if row is None:
            return False, wrong, None

        # Temporarily locked after too many wrong passwords?
        if row["locked_until"]:
            locked_until = _from_text(row["locked_until"])
            if locked_until > _now():
                minutes = int((locked_until - _now()).total_seconds() // 60) + 1
                return (
                    False,
                    f"Too many failed attempts. Try again in about {minutes} minute(s).",
                    None,
                )

        if not verify_password(password, row["password_hash"]):
            attempts = row["failed_attempts"] + 1
            if attempts >= LOGIN_MAX_ATTEMPTS:
                conn.execute(
                    "UPDATE users SET failed_attempts = 0, locked_until = ? WHERE id = ?",
                    (_to_text(_now() + timedelta(minutes=LOCK_MINUTES)), row["id"]),
                )
                return (
                    False,
                    f"Too many failed attempts. Account locked for {LOCK_MINUTES} minutes.",
                    None,
                )
            conn.execute(
                "UPDATE users SET failed_attempts = ? WHERE id = ?", (attempts, row["id"])
            )
            return False, wrong, None

        # Correct password: clear the failed-attempt counter
        conn.execute(
            "UPDATE users SET failed_attempts = 0, locked_until = NULL WHERE id = ?",
            (row["id"],),
        )
        return True, "Signed in.", {"id": row["id"], "name": row["name"], "email": row["email"]}
