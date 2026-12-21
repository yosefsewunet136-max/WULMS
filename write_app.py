import sqlite3
from pathlib import Path
import pandas as pd

DB_PATH = Path(__file__).resolve().parent / "wulms.db"
EQUIPMENT_STATUSES = ["Operational", "Maintenance", "Out of Service"]


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS equipment (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                asset_id TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                lab TEXT NOT NULL,
                calibration_due TEXT,
                status TEXT NOT NULL DEFAULT 'Operational'
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chemicals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cas_number TEXT,
                name TEXT NOT NULL,
                quantity REAL NOT NULL DEFAULT 0,
                unit TEXT NOT NULL DEFAULT 'mL',
                storage_location TEXT,
                expiry_date TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS consumables (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item TEXT NOT NULL UNIQUE,
                quantity INTEGER NOT NULL DEFAULT 0,
                unit TEXT NOT NULL DEFAULT 'Box',
                reorder_level INTEGER NOT NULL DEFAULT 5
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS activities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                activity_date TEXT NOT NULL,
                lab TEXT NOT NULL,
                title TEXT NOT NULL,
                supervisor TEXT,
                status TEXT NOT NULL DEFAULT 'Scheduled'
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                module TEXT NOT NULL,
                action TEXT NOT NULL,
                target_id TEXT NOT NULL,
                actor_role TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


def log_action(module: str, action: str, target_id: str, actor_role: str) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO audit_log (module, action, target_id, actor_role)
            VALUES (?, ?, ?, ?)
            """,
            (module, action, target_id, actor_role),
        )
        conn.commit()


def get_equipment() -> pd.DataFrame:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT asset_id, name, lab, calibration_due, status
            FROM equipment
            ORDER BY asset_id ASC
            """
        ).fetchall()
    return pd.DataFrame(
        [dict(row) for row in rows],
        columns=["asset_id", "name", "lab", "calibration_due", "status"],
    )


def add_equipment(
    asset_id: str,
    name: str,
    lab: str,
    calibration_due: str,
    status: str,
    actor_role: str = "Lab Technician",
) -> tuple[bool, str]:
    try:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO equipment (asset_id, name, lab, calibration_due, status)
                VALUES (?, ?, ?, ?, ?)
                """,
                (asset_id, name, lab, calibration_due, status),
            )
            conn.commit()
        log_action("Equipment", "CREATE", asset_id, actor_role)
        return True, f"Saved {asset_id} to wulms.db."
    except sqlite3.IntegrityError:
        return False, f"Asset ID '{asset_id}' already exists."


def update_equipment_status(
    asset_id: str, status: str, actor_role: str = "Lab Technician"
) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE equipment SET status = ? WHERE asset_id = ?",
            (status, asset_id),
        )
        conn.commit()
    log_action("Equipment", f"STATUS -> {status}", asset_id, actor_role)


def delete_equipment(asset_id: str, actor_role: str = "Admin") -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM equipment WHERE asset_id = ?", (asset_id,))
        conn.commit()
    log_action("Equipment", "DELETE", asset_id, actor_role)


def get_dashboard_counts() -> dict[str, int]:
    with get_connection() as conn:
        total_eq = conn.execute("SELECT COUNT(*) FROM equipment").fetchone()[0]
        op_eq = conn.execute(
            "SELECT COUNT(*) FROM equipment WHERE status = 'Operational'"
        ).fetchone()[0]
        down_eq = conn.execute(
            "SELECT COUNT(*) FROM equipment WHERE status != 'Operational'"
        ).fetchone()[0]
        total_chem = conn.execute("SELECT COUNT(*) FROM chemicals").fetchone()[0]
        total_cons = conn.execute("SELECT COUNT(*) FROM consumables").fetchone()[0]
        total_act = conn.execute("SELECT COUNT(*) FROM activities").fetchone()[0]
    return {
        "equipment_total": total_eq,
        "equipment_operational": op_eq,
        "equipment_down": down_eq,
        "chemicals_total": total_chem,
        "consumables_total": total_cons,
        "activities_total": total_act,
    }


def get_audit_log(limit: int = 25) -> pd.DataFrame:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT created_at, module, action, target_id, actor_role
            FROM audit_log
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return pd.DataFrame(
        [dict(row) for row in rows],
        columns=["created_at", "module", "action", "target_id", "actor_role"],
    )