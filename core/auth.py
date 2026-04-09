"""
auth.py
=======
Authentication, password hashing, and session management for SSMAT.

Key design decisions:
  - bcrypt via the 'bcrypt' library (work factor 12 — good balance of
    security vs login latency on modest hardware).
  - Session tokens are random UUIDs; stored in DB; never exposed to disk.
  - In-memory session state (current_session) is the single source of
    truth for the running process.
  - Inactivity timeout is enforced by the UI via a QTimer that calls
    check_inactivity(); this module records whether the session is still
    valid.
  - Failed-login lockout: 5 failures → 1-minute ban (configurable below).
"""

import uuid
import logging
from datetime import datetime, timedelta

import bcrypt

from core import database as db

logger = logging.getLogger(__name__)

# ── Configuration ──────────────────────────────────────────────────────────
BCRYPT_ROUNDS       = 12          # bcrypt work factor
SESSION_LIFETIME    = timedelta(hours=8)    # absolute session max
INACTIVITY_TIMEOUT  = timedelta(minutes=5)  # auto-logout after idle
MAX_FAILED_ATTEMPTS = 5           # failed logins before lockout
LOCKOUT_DURATION    = timedelta(minutes=1)  # lockout duration

# ── In-memory session state ────────────────────────────────────────────────
# These are cleared on logout and never written to any file.
current_session: dict | None = None   # row from sessions table
current_user:    dict | None = None   # row from users table (+ role_name)


# ── Password utilities ─────────────────────────────────────────────────────

def hash_password(plaintext: str) -> str:
    """
    Hash a plaintext password with bcrypt.
    Returns the hash as a UTF-8 string suitable for storage in SQLite.
    """
    salt = bcrypt.gensalt(rounds=BCRYPT_ROUNDS)
    hashed = bcrypt.hashpw(plaintext.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plaintext: str, stored_hash: str) -> bool:
    """
    Constant-time comparison of plaintext against the stored bcrypt hash.
    Returns True only if they match.
    """
    try:
        return bcrypt.checkpw(
            plaintext.encode("utf-8"),
            stored_hash.encode("utf-8")
        )
    except Exception:
        return False


# ── Login / logout ─────────────────────────────────────────────────────────

class AuthError(Exception):
    """Raised when login fails for any reason (message is user-safe)."""


def login(username: str, password: str) -> dict:
    """
    Attempt to authenticate a user.

    Returns the user dict on success.
    Raises AuthError with a descriptive (but non-leaking) message on failure.
    Side effects: writes to logs and updates user row in DB.
    """
    global current_session, current_user

    # ── 1. Validate inputs ─────────────────────────────────────────────
    username = username.strip()
    if not username or not password:
        db.add_log("LOGIN_FAIL", f"Empty credentials for '{username}'")
        raise AuthError("Username and password are required.")

    # ── 2. Look up user ────────────────────────────────────────────────
    user = db.get_user_by_username(username)
    if not user:
        # Log the attempt but do NOT reveal whether the username exists.
        db.add_log("LOGIN_FAIL", f"Unknown username: {username}")
        raise AuthError("Invalid username or password.")

    # ── 3. Check account active ────────────────────────────────────────
    if not user["is_active"]:
        db.add_log("LOGIN_FAIL", f"Disabled account: {username}",
                   user_id=user["id"])
        raise AuthError("This account has been disabled. Contact your manager.")

    # ── 4. Check lockout ───────────────────────────────────────────────
    if user["locked_until"]:
        locked_until_dt = datetime.fromisoformat(user["locked_until"])
        if datetime.utcnow() < locked_until_dt:
            remaining = int((locked_until_dt - datetime.utcnow()).total_seconds())
            db.add_log("LOGIN_FAIL",
                       f"Login attempt during lockout: {username}",
                       user_id=user["id"])
            raise AuthError(
                f"Account locked due to too many failed attempts. "
                f"Try again in {remaining} seconds."
            )
        else:
            # Lockout expired — reset counter
            db.clear_failed_attempts(user["id"])
            user = db.get_user_by_username(username)   # refresh

    # ── 5. Verify password ─────────────────────────────────────────────
    if not verify_password(password, user["password_hash"]):
        count = db.increment_failed_attempts(user["id"])
        db.add_log("LOGIN_FAIL",
                   f"Wrong password for '{username}' (attempt {count})",
                   user_id=user["id"])
        if count >= MAX_FAILED_ATTEMPTS:
            locked_until = (datetime.utcnow() + LOCKOUT_DURATION).isoformat()
            db.set_lockout(user["id"], locked_until)
            raise AuthError(
                f"Too many failed attempts. Account locked for "
                f"{int(LOCKOUT_DURATION.total_seconds())} seconds."
            )
        remaining = MAX_FAILED_ATTEMPTS - count
        raise AuthError(
            f"Invalid username or password. "
            f"{remaining} attempt(s) remaining before lockout."
        )

    # ── 6. Clear any stale lockout and create session ──────────────────
    db.clear_failed_attempts(user["id"])
    db.record_last_login(user["id"])

    token      = str(uuid.uuid4())
    expires_at = (datetime.utcnow() + SESSION_LIFETIME).isoformat()
    session_id = db.create_session(user["id"], token, expires_at)

    # Fetch role name from roles table
    all_roles = db.get_all_roles()
    role_map  = {r["id"]: r["name"] for r in all_roles}
    role_name = role_map.get(user["role_id"], "Staff")
    user["role_name"] = role_name

    # Store in module-level globals (in-memory only)
    current_session = db.get_active_session(token)
    current_session["id"] = session_id
    current_user = user

    db.add_log("LOGIN_OK",
               f"Successful login for '{username}' role={role_name}",
               user_id=user["id"])

    logger.info("User '%s' logged in (session %s)", username, session_id)
    return user


def logout():
    """Invalidate the current session and clear in-memory state."""
    global current_session, current_user

    if current_session and current_user:
        db.invalidate_session(current_session["id"])
        db.add_log("LOGOUT",
                   f"User '{current_user['username']}' logged out",
                   user_id=current_user["id"])
        logger.info("User '%s' logged out", current_user["username"])

    current_session = None
    current_user    = None


def touch_session():
    """Call this on every user interaction to reset the inactivity timer."""
    if current_session:
        db.touch_session(current_session["id"])


def check_inactivity() -> bool:
    """
    Return True if the session has been idle longer than INACTIVITY_TIMEOUT.
    Called by the UI timer every 30 seconds.
    """
    if not current_session:
        return False
    last = datetime.fromisoformat(current_session["last_activity_at"])
    return (datetime.utcnow() - last) > INACTIVITY_TIMEOUT


def is_logged_in() -> bool:
    return current_session is not None and current_user is not None


def is_manager() -> bool:
    return is_logged_in() and current_user.get("role_name") == "Manager"


