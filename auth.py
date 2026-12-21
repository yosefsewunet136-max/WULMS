import sqlite3
import os
import bcrypt

AUTH_DB = "data/auth.db"


def connect_auth():
    os.makedirs("data", exist_ok=True)
    conn = sqlite3.connect(AUTH_DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_auth_db():
    conn = connect_auth()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            fullname TEXT,
            role TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


def hash_password(pw: str) -> str:
    return bcrypt.hashpw(pw.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(pw: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(pw.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


def create_user(username, password, role, fullname=""):
    init_auth_db()
    conn = connect_auth()
    try:
        conn.execute(
            "INSERT INTO users (username, password_hash, fullname, role) VALUES (?, ?, ?, ?)",
            (username, hash_password(password), fullname, role),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def authenticate(username, password):
    init_auth_db()
    conn = connect_auth()
    row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    if not row:
        return False, None
    if verify_password(password, row["password_hash"]):
        return True, dict(row)
    return False, None


def get_all_users():
    init_auth_db()
    conn = connect_auth()
    rows = conn.execute(
        "SELECT id, username, fullname, role, created_at FROM users ORDER BY username"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_user(username):
    conn = connect_auth()
    cur = conn.execute("DELETE FROM users WHERE username = ?", (username,))
    conn.commit()
    ok = cur.rowcount > 0
    conn.close()
    return ok


def update_password(username, new_password):
    conn = connect_auth()
    cur = conn.execute(
        "UPDATE users SET password_hash = ? WHERE username = ?",
        (hash_password(new_password), username),
    )
    conn.commit()
    ok = cur.rowcount > 0
    conn.close()
    return ok


def ensure_default_admin():
    init_auth_db()
    conn = connect_auth()
    count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    conn.close()
    if count == 0:
        create_user("admin", "admin123", "Admin", "System Administrator")
        return True
    return False


# ==================================================
# RBAC — Role-Based Access Control
# ==================================================
ALL_PERMISSIONS = [
    "equipment.view", "equipment.create", "equipment.edit", "equipment.delete",
    "chemical.view", "chemical.create", "chemical.edit", "chemical.delete",
    "stock.view", "stock.in", "stock.out", "stock.history",
    "consumable.view", "consumable.create", "consumable.edit",
    "consumable.delete", "consumable.stock",
    "activity.view", "activity.create", "activity.edit",
    "activity.delete", "activity.usage",
    "report.view", "report.export",
    "user.manage",
    "samples.view", "samples.create", "samples.edit", "samples.delete",
    "tests.view", "tests.create", "tests.request", "tests.result", "tests.verify",
    "booking.view", "booking.request", "booking.approve", "booking.cancel",
]

ROLE_PERMISSIONS = {
    "Admin": set(ALL_PERMISSIONS),
    "Manager": set(ALL_PERMISSIONS) - {"user.manage"},
    "Staff": {
        "equipment.view", "equipment.create", "equipment.edit",
        "chemical.view", "chemical.create", "chemical.edit",
        "stock.view", "stock.in", "stock.out", "stock.history",
        "consumable.view", "consumable.create", "consumable.edit",
        "consumable.stock",
        "activity.view", "activity.create", "activity.edit", "activity.usage",
        "report.view", "report.export",
        "samples.view", "samples.create", "samples.edit",
        "tests.view", "tests.request", "tests.result",
        "booking.view", "booking.request", "booking.cancel",
    },
    "Viewer": {
        "report.view", "report.export",
        "samples.view",
        "tests.view",
        "booking.view",
    },
}


def has_permission(role, perm):
    return perm in ROLE_PERMISSIONS.get(role, set())


def get_role_permissions(role):
    return sorted(ROLE_PERMISSIONS.get(role, set()))


def get_roles():
    return ["Admin", "Manager", "Staff", "Viewer"]


# =========================================================
# Password Reset Requests (WU-ILMS Forgot Password)
# =========================================================
import sqlite3 as _sqlite3_reset
import secrets as _secrets_reset
import string as _string_reset
import inspect as _inspect_reset

def _reset_conn():
    # Find auth.db path used by auth.py
    db_path = "data/auth.db"
    if "AUTH_DB" in globals():
        try:
            db_path = AUTH_DB
        except Exception:
            pass
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    conn = _sqlite3_reset.connect(db_path)
    conn.row_factory = _sqlite3_reset.Row
    return conn

def init_password_reset_table():
    conn = _reset_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS password_reset_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            contact TEXT,
            reason TEXT,
            status TEXT DEFAULT 'pending',
            requested_at TEXT DEFAULT CURRENT_TIMESTAMP,
            handled_by TEXT,
            handled_at TEXT,
            temp_password TEXT,
            note TEXT
        )
    """)
    conn.commit()
    conn.close()

def create_password_reset_request(username, contact="", reason=""):
    init_password_reset_table()
    conn = _reset_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO password_reset_requests (username, contact, reason)
        VALUES (?, ?, ?)
    """, (username.strip(), contact.strip(), reason.strip()))
    rid = cur.lastrowid
    conn.commit()
    conn.close()
    return {"id": rid, "username": username}

def get_password_reset_requests(status="pending"):
    init_password_reset_table()
    conn = _reset_conn()
    if status and status != "all":
        rows = conn.execute(
            "SELECT * FROM password_reset_requests WHERE status=? ORDER BY id DESC",
            (status,)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM password_reset_requests ORDER BY id DESC"
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def _set_user_password_in_db(username, new_password):
    """Use existing update_password() if possible; otherwise update users table directly."""
    try:
        sig = _inspect_reset.signature(update_password)
        params = list(sig.parameters.keys())
        if len(params) >= 2:
            first, second = params[0], params[1]
            if "user" in first.lower() or "name" in first.lower():
                update_password(username, new_password)
            else:
                # maybe expects user_id first; look up id
                conn = _reset_conn()
                cols = [r[1] for r in conn.execute("PRAGMA table_info(users)")]
                uname_col = "username" if "username" in cols else ("user_name" if "user_name" in cols else cols[1])
                row = conn.execute(f"SELECT id FROM users WHERE {uname_col}=?", (username,)).fetchone()
                conn.close()
                if row:
                    update_password(row["id"], new_password)
                else:
                    raise ValueError(f"User {username} not found")
            return
    except Exception:
        pass

    # Fallback: direct update if update_password signature is unusual
    conn = _reset_conn()
    cols = [r[1] for r in conn.execute("PRAGMA table_info(users)")]
    uname_col = "username" if "username" in cols else ("user_name" if "user_name" in cols else None)
    pass_col = "password" if "password" in cols else ("password_hash" if "password_hash" in cols else None)
    if not uname_col or not pass_col:
        conn.close()
        raise ValueError("Cannot determine username/password columns in users table")
    # Try hashing via auth module's internal method if present
    hashed = new_password
    for fn_name in ("hash_password", "_hash_password", "make_password_hash"):
        if fn_name in globals():
            try:
                hashed = globals()[fn_name](new_password)
                break
            except Exception:
                pass
    conn.execute(f"UPDATE users SET {pass_col}=? WHERE {uname_col}=?", (hashed, username))
    conn.commit()
    conn.close()

def approve_password_reset_request(request_id, handled_by="admin"):
    init_password_reset_table()
    conn = _reset_conn()
    row = conn.execute("SELECT * FROM password_reset_requests WHERE id=?", (request_id,)).fetchone()
    conn.close()
    if not row:
        raise ValueError("Reset request not found")
    if row["status"] != "pending":
        raise ValueError(f"Request already {row['status']}")

    # Generate temp password like WU-AB12CD
    alphabet = _string_reset.ascii_uppercase + _string_reset.digits
    temp_pw = "WU-" + "".join(_secrets_reset.choice(alphabet) for _ in range(6))

    _set_user_password_in_db(row["username"], temp_pw)

    conn = _reset_conn()
    conn.execute("""
        UPDATE password_reset_requests
        SET status='approved', handled_by=?, handled_at=CURRENT_TIMESTAMP, temp_password=?
        WHERE id=?
    """, (handled_by, temp_pw, request_id))
    conn.commit()
    conn.close()
    return {"username": row["username"], "temp_password": temp_pw}

def reject_password_reset_request(request_id, handled_by="admin", note=""):
    init_password_reset_table()
    conn = _reset_conn()
    conn.execute("""
        UPDATE password_reset_requests
        SET status='rejected', handled_by=?, handled_at=CURRENT_TIMESTAMP, note=?
        WHERE id=?
    """, (handled_by, note, request_id))
    conn.commit()
    conn.close()
    return True
