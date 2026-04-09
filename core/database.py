"""
database.py
===========
Central database layer for SSMAT.
Handles SQLite schema creation, connection management, and all
parameterized queries.  No raw string interpolation is used anywhere
in this file to prevent SQL-injection.

All public functions return plain Python dicts / lists so that the UI
layer never needs to import sqlite3 directly.
"""

import sqlite3
import os
import stat
import logging
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)

# ── Paths ──────────────────────────────────────────────────────────────────
# Store the database in %APPDATA%\SSMAT so it survives app reinstalls and
# is not writable by non-admin OS users on a shared machine.
APP_DIR = Path(os.environ.get("APPDATA", Path.home())) / "SSMAT"
DB_PATH = APP_DIR / "ssmat.db"


def _get_app_dir() -> Path:
    """Create the application data directory if it does not exist."""
    APP_DIR.mkdir(parents=True, exist_ok=True)
    return APP_DIR


def get_connection() -> sqlite3.Connection:
    """
    Open (or create) the SQLite database and return a connection.
    Row factory is set so rows behave like dicts.
    Foreign-key enforcement is turned on for every connection.
    """
    _get_app_dir()
    conn = sqlite3.connect(str(DB_PATH), detect_types=sqlite3.PARSE_DECLTYPES)
    conn.row_factory = sqlite3.Row          # rows accessible by column name
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")   # better concurrent read perf
    return conn


# ── Schema ─────────────────────────────────────────────────────────────────

SCHEMA_SQL = """
-- ── roles ──────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS roles (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL UNIQUE,          -- 'Manager' | 'Staff'
    permissions TEXT    NOT NULL DEFAULT ''       -- comma-separated capability keys
);

-- ── users ──────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    username        TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    password_hash   TEXT    NOT NULL,
    full_name       TEXT    NOT NULL DEFAULT '',
    role_id         INTEGER NOT NULL REFERENCES roles(id),
    email           TEXT             DEFAULT '',
    phone           TEXT             DEFAULT '',
    department      TEXT             DEFAULT '',
    is_active       INTEGER NOT NULL DEFAULT 1,   -- 1=active 0=disabled
    created_at      TEXT    NOT NULL,
    last_login_at   TEXT             DEFAULT NULL,
    failed_attempts INTEGER NOT NULL DEFAULT 0,
    locked_until    TEXT             DEFAULT NULL
);

-- ── sessions ───────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS sessions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL REFERENCES users(id),
    session_token   TEXT    NOT NULL UNIQUE,
    created_at      TEXT    NOT NULL,
    last_activity_at TEXT   NOT NULL,
    expires_at      TEXT    NOT NULL,
    is_active       INTEGER NOT NULL DEFAULT 1
);

-- ── schedules ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS schedules (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(id),
    date        TEXT    NOT NULL,          -- ISO date  YYYY-MM-DD
    shift_start TEXT    NOT NULL,          -- HH:MM
    shift_end   TEXT    NOT NULL,          -- HH:MM
    notes       TEXT             DEFAULT '',
    created_by  INTEGER NOT NULL REFERENCES users(id),
    updated_at  TEXT    NOT NULL
);

-- ── payroll ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS payroll (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(id),
    period      TEXT    NOT NULL,          -- e.g. '2024-06'
    salary      REAL    NOT NULL DEFAULT 0,
    allowances  REAL    NOT NULL DEFAULT 0,
    deductions  REAL    NOT NULL DEFAULT 0,
    net_pay     REAL    NOT NULL DEFAULT 0,
    notes       TEXT             DEFAULT '',
    created_by  INTEGER REFERENCES users(id),
    created_at  TEXT    NOT NULL,
    updated_at  TEXT    NOT NULL
);

-- ── audit logs ─────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS logs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER          REFERENCES users(id),  -- nullable (pre-auth events)
    event_type  TEXT    NOT NULL,   -- LOGIN_OK | LOGIN_FAIL | LOGOUT | etc.
    timestamp   TEXT    NOT NULL,
    details     TEXT             DEFAULT '',
    ip_address  TEXT             DEFAULT 'localhost'
);
"""

SEED_ROLES_SQL = """
INSERT OR IGNORE INTO roles (name, permissions) VALUES
    ('Manager', 'manage_users,manage_payroll,manage_schedules,view_logs,export_data'),
    ('Staff',   'view_own_profile,view_own_schedule,view_own_payroll');
"""


def initialise_schema():
    """
    Create all tables and seed the roles table.
    Safe to call on every startup (CREATE IF NOT EXISTS / INSERT OR IGNORE).
    """
    with get_connection() as conn:
        conn.executescript(SCHEMA_SQL)
        conn.executescript(SEED_ROLES_SQL)

    # Restrict file permissions so only the current OS user can read the DB.
    try:
        os.chmod(str(DB_PATH), stat.S_IRUSR | stat.S_IWUSR)
    except Exception:
        pass   # On Windows this may be a no-op; ACLs handle it instead.

    logger.info("Database schema initialised at %s", DB_PATH)


def is_first_run() -> bool:
    """Return True if no users exist yet (triggers first-run wizard)."""
    with get_connection() as conn:
        row = conn.execute("SELECT COUNT(*) AS cnt FROM users").fetchone()
        return row["cnt"] == 0


# ── User helpers ───────────────────────────────────────────────────────────

def create_user(username: str, password_hash: str, full_name: str,
                role_id: int, email: str = "", phone: str = "",
                department: str = "") -> int:
    """Insert a new user row and return its id."""
    now = datetime.utcnow().isoformat()
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO users
               (username, password_hash, full_name, role_id, email,
                phone, department, created_at)
               VALUES (?,?,?,?,?,?,?,?)""",
            (username, password_hash, full_name, role_id,
             email, phone, department, now)
        )
        conn.commit()
        return cur.lastrowid


def get_user_by_username(username: str) -> dict | None:
    """Return a user row as a dict, or None if not found."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ? COLLATE NOCASE",
            (username,)
        ).fetchone()
        return dict(row) if row else None


def get_user_by_id(user_id: int) -> dict | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        return dict(row) if row else None


def get_all_users() -> list[dict]:
    """Return all users joined with their role name."""
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT u.*, r.name AS role_name
               FROM users u
               JOIN roles r ON u.role_id = r.id
               ORDER BY u.full_name"""
        ).fetchall()
        return [dict(r) for r in rows]


def update_user(user_id: int, full_name: str, email: str, phone: str,
                department: str, role_id: int, is_active: int):
    with get_connection() as conn:
        conn.execute(
            """UPDATE users SET full_name=?, email=?, phone=?,
               department=?, role_id=?, is_active=? WHERE id=?""",
            (full_name, email, phone, department, role_id, is_active, user_id)
        )
        conn.commit()


def update_user_password(user_id: int, new_hash: str):
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET password_hash=? WHERE id=?",
            (new_hash, user_id)
        )
        conn.commit()


def delete_user(user_id: int):
    """Soft-delete by deactivating rather than hard-deleting."""
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET is_active=0 WHERE id=?", (user_id,)
        )
        conn.commit()


def hard_delete_user(user_id: int):
    """Permanently remove user (cascades via FK)."""
    with get_connection() as conn:
        conn.execute("DELETE FROM payroll   WHERE user_id=?", (user_id,))
        conn.execute("DELETE FROM schedules WHERE user_id=?", (user_id,))
        conn.execute("DELETE FROM sessions  WHERE user_id=?", (user_id,))
        conn.execute("DELETE FROM users     WHERE id=?",      (user_id,))
        conn.commit()


def increment_failed_attempts(user_id: int) -> int:
    """Increment failed login counter; return new count."""
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET failed_attempts = failed_attempts + 1 WHERE id=?",
            (user_id,)
        )
        conn.commit()
        row = conn.execute(
            "SELECT failed_attempts FROM users WHERE id=?", (user_id,)
        ).fetchone()
        return row["failed_attempts"]


def set_lockout(user_id: int, until_iso: str | None):
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET locked_until=? WHERE id=?", (until_iso, user_id)
        )
        conn.commit()


def clear_failed_attempts(user_id: int):
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET failed_attempts=0, locked_until=NULL WHERE id=?",
            (user_id,)
        )
        conn.commit()


def record_last_login(user_id: int):
    now = datetime.utcnow().isoformat()
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET last_login_at=? WHERE id=?", (now, user_id)
        )
        conn.commit()


# ── Role helpers ───────────────────────────────────────────────────────────

def get_all_roles() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM roles ORDER BY id").fetchall()
        return [dict(r) for r in rows]


def get_role_by_name(name: str) -> dict | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM roles WHERE name=?", (name,)
        ).fetchone()
        return dict(row) if row else None


# ── Session helpers ────────────────────────────────────────────────────────

def create_session(user_id: int, token: str, expires_at: str) -> int:
    now = datetime.utcnow().isoformat()
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO sessions
               (user_id, session_token, created_at, last_activity_at, expires_at)
               VALUES (?,?,?,?,?)""",
            (user_id, token, now, now, expires_at)
        )
        conn.commit()
        return cur.lastrowid


def touch_session(session_id: int):
    """Update last_activity_at to now (called on every user action)."""
    now = datetime.utcnow().isoformat()
    with get_connection() as conn:
        conn.execute(
            "UPDATE sessions SET last_activity_at=? WHERE id=?",
            (now, session_id)
        )
        conn.commit()


def invalidate_session(session_id: int):
    with get_connection() as conn:
        conn.execute(
            "UPDATE sessions SET is_active=0 WHERE id=?", (session_id,)
        )
        conn.commit()


def get_active_session(token: str) -> dict | None:
    with get_connection() as conn:
        row = conn.execute(
            """SELECT * FROM sessions
               WHERE session_token=? AND is_active=1""",
            (token,)
        ).fetchone()
        return dict(row) if row else None


# ── Schedule helpers ───────────────────────────────────────────────────────

def get_schedules_for_user(user_id: int) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT s.*, u.full_name AS staff_name
               FROM schedules s JOIN users u ON s.user_id = u.id
               WHERE s.user_id=? ORDER BY s.date DESC""",
            (user_id,)
        ).fetchall()
        return [dict(r) for r in rows]


def get_all_schedules() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT s.*, u.full_name AS staff_name
               FROM schedules s JOIN users u ON s.user_id = u.id
               ORDER BY s.date DESC, u.full_name"""
        ).fetchall()
        return [dict(r) for r in rows]


def upsert_schedule(schedule_id: int | None, user_id: int, date: str,
                    shift_start: str, shift_end: str, notes: str,
                    created_by: int) -> int:
    now = datetime.utcnow().isoformat()
    with get_connection() as conn:
        if schedule_id:
            conn.execute(
                """UPDATE schedules SET user_id=?, date=?, shift_start=?,
                   shift_end=?, notes=?, updated_at=? WHERE id=?""",
                (user_id, date, shift_start, shift_end, notes, now, schedule_id)
            )
            conn.commit()
            return schedule_id
        else:
            cur = conn.execute(
                """INSERT INTO schedules
                   (user_id, date, shift_start, shift_end, notes, created_by, updated_at)
                   VALUES (?,?,?,?,?,?,?)""",
                (user_id, date, shift_start, shift_end, notes, created_by, now)
            )
            conn.commit()
            return cur.lastrowid


def delete_schedule(schedule_id: int):
    with get_connection() as conn:
        conn.execute("DELETE FROM schedules WHERE id=?", (schedule_id,))
        conn.commit()


# ── Payroll helpers ────────────────────────────────────────────────────────

def get_payroll_for_user(user_id: int) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM payroll WHERE user_id=? ORDER BY period DESC",
            (user_id,)
        ).fetchall()
        return [dict(r) for r in rows]


def get_all_payroll() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT p.*, u.full_name AS staff_name
               FROM payroll p JOIN users u ON p.user_id = u.id
               ORDER BY p.period DESC, u.full_name"""
        ).fetchall()
        return [dict(r) for r in rows]


def upsert_payroll(payroll_id: int | None, user_id: int, period: str,
                   salary: float, allowances: float, deductions: float,
                   notes: str, created_by: int) -> int:
    net = salary + allowances - deductions
    now = datetime.utcnow().isoformat()
    with get_connection() as conn:
        if payroll_id:
            conn.execute(
                """UPDATE payroll SET user_id=?, period=?, salary=?,
                   allowances=?, deductions=?, net_pay=?, notes=?,
                   updated_at=? WHERE id=?""",
                (user_id, period, salary, allowances, deductions,
                 net, notes, now, payroll_id)
            )
            conn.commit()
            return payroll_id
        else:
            cur = conn.execute(
                """INSERT INTO payroll
                   (user_id, period, salary, allowances, deductions,
                    net_pay, notes, created_by, created_at, updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (user_id, period, salary, allowances, deductions,
                 net, notes, created_by, now, now)
            )
            conn.commit()
            return cur.lastrowid


def delete_payroll(payroll_id: int):
    with get_connection() as conn:
        conn.execute("DELETE FROM payroll WHERE id=?", (payroll_id,))
        conn.commit()


# ── Log helpers ────────────────────────────────────────────────────────────

def add_log(event_type: str, details: str = "",
            user_id: int | None = None, ip: str = "localhost"):
    now = datetime.utcnow().isoformat()
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO logs (user_id, event_type, timestamp, details, ip_address)
               VALUES (?,?,?,?,?)""",
            (user_id, event_type, now, details, ip)
        )
        conn.commit()


def get_all_logs(limit: int = 500) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT l.*, u.username
               FROM logs l
               LEFT JOIN users u ON l.user_id = u.id
               ORDER BY l.timestamp DESC
               LIMIT ?""",
            (limit,)
        ).fetchall()
        return [dict(r) for r in rows]
