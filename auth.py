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
    },
    "Viewer": {
        "report.view", "report.export",
        "samples.view",
    },
}


def has_permission(role, perm):
    return perm in ROLE_PERMISSIONS.get(role, set())


def get_role_permissions(role):
    return sorted(ROLE_PERMISSIONS.get(role, set()))


def get_roles():
    return ["Admin", "Manager", "Staff", "Viewer"]
