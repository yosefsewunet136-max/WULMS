"""
WU-ILMS — Booking Module (Phase 4)
Equipment booking + Laboratory booking with conflict detection.
"""
import sqlite3
import os
from datetime import datetime, timedelta

DB_PATH = os.path.join("data", "laboratory.db")

BOOKING_STATUSES = ["pending", "approved", "rejected", "cancelled", "completed"]

LAB_LABELS = {
    "veterinary": "Veterinary (Animal Science)",
    "biotechnology": "Biotechnology",
    "biology": "Biology",
    "industrial_chemistry": "Industrial Chemistry",
    "chemistry": "Chemistry",
    "medical_health": "Medical Health",
}


def get_connection():
    os.makedirs("data", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_booking_tables():
    conn = get_connection()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS equipment_bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_code TEXT UNIQUE NOT NULL,
            equipment_pk INTEGER,
            equipment_code TEXT,
            equipment_name TEXT NOT NULL,
            laboratory TEXT,
            requested_by TEXT NOT NULL,
            purpose TEXT,
            start_at TEXT NOT NULL,
            end_at TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            approved_by TEXT,
            approved_at TEXT,
            rejection_reason TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS lab_bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_code TEXT UNIQUE NOT NULL,
            laboratory TEXT NOT NULL,
            requested_by TEXT NOT NULL,
            purpose TEXT,
            expected_participants INTEGER,
            start_at TEXT NOT NULL,
            end_at TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            approved_by TEXT,
            approved_at TEXT,
            rejection_reason TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    c.execute("CREATE INDEX IF NOT EXISTS idx_eq_book_time ON equipment_bookings(equipment_pk, start_at, end_at)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_lab_book_time ON lab_bookings(laboratory, start_at, end_at)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_eq_book_status ON equipment_bookings(status)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_lab_book_status ON lab_bookings(status)")
    conn.commit()
    conn.close()


# ---------- code generators ----------

def generate_booking_code(prefix):
    conn = get_connection()
    year = datetime.now().year
    if prefix == "EQ":
        row = conn.execute(
            "SELECT COUNT(*) AS n FROM equipment_bookings WHERE booking_code LIKE ?",
            (f"BKG-EQ-{year}-%",),
        ).fetchone()
    else:
        row = conn.execute(
            "SELECT COUNT(*) AS n FROM lab_bookings WHERE booking_code LIKE ?",
            (f"BKG-LAB-{year}-%",),
        ).fetchone()
    conn.close()
    return f"BKG-{prefix}-{year}-{row['n'] + 1:04d}"


def _normalize_dt(value):
    """Accept datetime or 'YYYY-MM-DD HH:MM[:SS]' string -> canonical 'YYYY-MM-DD HH:MM'."""
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M")
    s = str(value).strip().replace("T", " ")
    return s[:16]  # drop seconds


def _validate_range(start_at, end_at):
    s = _normalize_dt(start_at)
    e = _normalize_dt(end_at)
    if s >= e:
        raise ValueError("End time must be after start time.")
    return s, e


# ---------- conflict detection ----------

def check_equipment_conflict(equipment_pk, start_at, end_at, exclude_id=None):
    s, e = _validate_range(start_at, end_at)
    conn = get_connection()
    q = """
        SELECT * FROM equipment_bookings
        WHERE equipment_pk = ?
          AND status IN ('pending', 'approved')
          AND start_at < ? AND end_at > ?
    """
    args = [equipment_pk, e, s]
    if exclude_id:
        q += " AND id != ?"
        args.append(exclude_id)
    row = conn.execute(q, args).fetchone()
    conn.close()
    return dict(row) if row else None


def check_lab_conflict(laboratory, start_at, end_at, exclude_id=None):
    s, e = _validate_range(start_at, end_at)
    conn = get_connection()
    q = """
        SELECT * FROM lab_bookings
        WHERE laboratory = ?
          AND status IN ('pending', 'approved')
          AND start_at < ? AND end_at > ?
    """
    args = [laboratory, e, s]
    if exclude_id:
        q += " AND id != ?"
        args.append(exclude_id)
    row = conn.execute(q, args).fetchone()
    conn.close()
    return dict(row) if row else None


# ---------- equipment booking ----------

def create_equipment_booking(equipment_pk, equipment_code, equipment_name,
                              laboratory, requested_by, purpose, start_at, end_at):
    s, e = _validate_range(start_at, end_at)
    conflict = check_equipment_conflict(equipment_pk, s, e)
    if conflict:
        raise ValueError(
            f"Conflict: '{conflict['equipment_name']}' is already booked by "
            f"{conflict['requested_by']} from {conflict['start_at']} to {conflict['end_at']} "
            f"(status: {conflict['status']})."
        )
    code = generate_booking_code("EQ")
    conn = get_connection()
    conn.execute("""
        INSERT INTO equipment_bookings
        (booking_code, equipment_pk, equipment_code, equipment_name, laboratory,
         requested_by, purpose, start_at, end_at, status)
        VALUES (?,?,?,?,?,?,?,?,?,'pending')
    """, (code, equipment_pk, equipment_code, equipment_name, laboratory,
          requested_by, purpose, s, e))
    conn.commit()
    bid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.close()
    return {"id": bid, "booking_code": code}


def get_equipment_bookings(status=None, laboratory=None, requested_by=None, search=None):
    conn = get_connection()
    q = "SELECT * FROM equipment_bookings WHERE 1=1"
    args = []
    if status:
        q += " AND status=?"; args.append(status)
    if laboratory:
        q += " AND laboratory=?"; args.append(laboratory)
    if requested_by:
        q += " AND requested_by=?"; args.append(requested_by)
    if search:
        q += " AND (booking_code LIKE ? OR equipment_name LIKE ? OR requested_by LIKE ?)"
        args += [f"%{search}%"] * 3
    q += " ORDER BY start_at DESC"
    rows = [dict(r) for r in conn.execute(q, args).fetchall()]
    conn.close()
    return rows


# ---------- lab booking ----------

def create_lab_booking(laboratory, requested_by, purpose, expected_participants,
                       start_at, end_at):
    s, e = _validate_range(start_at, end_at)
    conflict = check_lab_conflict(laboratory, s, e)
    if conflict:
        raise ValueError(
            f"Conflict: laboratory '{laboratory}' is already booked by "
            f"{conflict['requested_by']} from {conflict['start_at']} to {conflict['end_at']} "
            f"(status: {conflict['status']})."
        )
    code = generate_booking_code("LAB")
    conn = get_connection()
    conn.execute("""
        INSERT INTO lab_bookings
        (booking_code, laboratory, requested_by, purpose, expected_participants,
         start_at, end_at, status)
        VALUES (?,?,?,?,?,?,?,'pending')
    """, (code, laboratory, requested_by, purpose, expected_participants, s, e))
    conn.commit()
    bid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.close()
    return {"id": bid, "booking_code": code}


def get_lab_bookings(status=None, laboratory=None, requested_by=None, search=None):
    conn = get_connection()
    q = "SELECT * FROM lab_bookings WHERE 1=1"
    args = []
    if status:
        q += " AND status=?"; args.append(status)
    if laboratory:
        q += " AND laboratory=?"; args.append(laboratory)
    if requested_by:
        q += " AND requested_by=?"; args.append(requested_by)
    if search:
        q += " AND (booking_code LIKE ? OR laboratory LIKE ? OR requested_by LIKE ? OR purpose LIKE ?)"
        args += [f"%{search}%"] * 4
    q += " ORDER BY start_at DESC"
    rows = [dict(r) for r in conn.execute(q, args).fetchall()]
    conn.close()
    return rows


# ---------- status changes ----------

def _table_for(kind):
    if kind not in ("equipment", "lab"):
        raise ValueError("kind must be 'equipment' or 'lab'")
    return "equipment_bookings" if kind == "equipment" else "lab_bookings"


def approve_booking(kind, booking_id, approver):
    table = _table_for(kind)
    conn = get_connection()
    row = conn.execute(f"SELECT * FROM {table} WHERE id=?", (booking_id,)).fetchone()
    if not row:
        conn.close()
        raise ValueError("Booking not found")
    if row["status"] != "pending":
        conn.close()
        raise ValueError(f"Only pending bookings can be approved (current: {row['status']})")
    conn.execute(f"""
        UPDATE {table}
        SET status='approved', approved_by=?, approved_at=CURRENT_TIMESTAMP
        WHERE id=?
    """, (approver, booking_id))
    conn.commit()
    conn.close()


def reject_booking(kind, booking_id, approver, reason=""):
    table = _table_for(kind)
    conn = get_connection()
    row = conn.execute(f"SELECT * FROM {table} WHERE id=?", (booking_id,)).fetchone()
    if not row:
        conn.close()
        raise ValueError("Booking not found")
    if row["status"] != "pending":
        conn.close()
        raise ValueError(f"Only pending bookings can be rejected (current: {row['status']})")
    conn.execute(f"""
        UPDATE {table}
        SET status='rejected', approved_by=?, approved_at=CURRENT_TIMESTAMP,
            rejection_reason=?
        WHERE id=?
    """, (approver, reason or "Rejected", booking_id))
    conn.commit()
    conn.close()


def cancel_booking(kind, booking_id, user):
    table = _table_for(kind)
    conn = get_connection()
    row = conn.execute(f"SELECT * FROM {table} WHERE id=?", (booking_id,)).fetchone()
    if not row:
        conn.close()
        raise ValueError("Booking not found")
    if row["status"] not in ("pending", "approved"):
        conn.close()
        raise ValueError(f"Cannot cancel booking with status {row['status']}")
    conn.execute(f"UPDATE {table} SET status='cancelled' WHERE id=?", (booking_id,))
    conn.commit()
    conn.close()


# ---------- calendar / upcoming ----------

def get_upcoming_bookings(days=14):
    """Return combined upcoming approved/pending bookings within the next N days."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    until = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d %H:%M")
    conn = get_connection()

    eq = conn.execute("""
        SELECT 'equipment' AS kind, booking_code, equipment_name AS item,
               laboratory, requested_by, purpose, start_at, end_at, status
        FROM equipment_bookings
        WHERE status IN ('pending','approved')
          AND end_at >= ?
          AND start_at <= ?
        ORDER BY start_at
    """, (now, until)).fetchall()

    lb = conn.execute("""
        SELECT 'lab' AS kind, booking_code, laboratory AS item,
               laboratory, requested_by, purpose, start_at, end_at, status
        FROM lab_bookings
        WHERE status IN ('pending','approved')
          AND end_at >= ?
          AND start_at <= ?
        ORDER BY start_at
    """, (now, until)).fetchall()

    conn.close()
    combined = [dict(r) for r in eq] + [dict(r) for r in lb]
    combined.sort(key=lambda x: x["start_at"])
    return combined
