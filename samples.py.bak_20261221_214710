"""
WU-ILMS — Sample Management Module
Handles: sample registration, QR labels, status tracking, chain of custody.
"""
import sqlite3
import os
import json
import io
from datetime import datetime, date

DB_PATH = os.path.join("data", "laboratory.db")

LAB_PREFIX = {
    "veterinary": "VET",
    "biotechnology": "BIO",
    "biology": "BIOL",
    "industrial_chemistry": "IND",
    "chemistry": "CHEM",
    "medical_health": "MED",
}

LAB_LABELS = {
    "veterinary": "Veterinary (Animal Science)",
    "biotechnology": "Biotechnology",
    "biology": "Biology",
    "industrial_chemistry": "Industrial Chemistry",
    "chemistry": "Chemistry",
    "medical_health": "Medical Health",
}

SAMPLE_STATUSES = [
    "received", "in_analysis", "awaiting_result",
    "completed", "rejected", "disposed", "archived",
]

SAMPLE_TYPES = {
    "veterinary": ["blood", "serum", "plasma", "milk", "feces", "urine", "tissue", "swab"],
    "biotechnology": ["dna", "rna", "culture", "primer", "enzyme", "plasmid", "tissue"],
    "biology": ["specimen", "culture", "soil", "water", "plant", "insect"],
    "industrial_chemistry": ["raw_material", "product", "water", "effluent", "batch"],
    "chemistry": ["solution", "reagent", "water", "solid", "mixture"],
    "medical_health": ["blood", "serum", "urine", "stool", "sputum", "swab", "tissue"],
}

SOURCE_TYPES = [
    "patient", "animal", "environment", "student_practical",
    "research", "industrial", "other",
]

def get_connection():
    os.makedirs("data", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_sample_tables():
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS samples (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sample_code TEXT UNIQUE NOT NULL,
            laboratory TEXT NOT NULL,
            sample_type TEXT NOT NULL,
            source_type TEXT NOT NULL,
            source_reference TEXT,
            source_details TEXT,
            collected_at TEXT,
            received_at TEXT NOT NULL,
            received_by TEXT NOT NULL,
            quantity REAL,
            unit TEXT,
            storage_location TEXT,
            storage_condition TEXT,
            priority TEXT DEFAULT 'routine',
            status TEXT DEFAULT 'received',
            requested_by TEXT,
            disposal_method TEXT,
            disposed_at TEXT,
            disposed_by TEXT,
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS sample_status_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sample_id INTEGER NOT NULL,
            from_status TEXT,
            to_status TEXT NOT NULL,
            changed_by TEXT NOT NULL,
            changed_at TEXT DEFAULT CURRENT_TIMESTAMP,
            comment TEXT,
            FOREIGN KEY (sample_id) REFERENCES samples(id)
        )
    """)
    c.execute("CREATE INDEX IF NOT EXISTS idx_samples_lab_status ON samples(laboratory, status)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_samples_code ON samples(sample_code)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_history_sample ON sample_status_history(sample_id)")
    conn.commit()
    conn.close()

def generate_sample_code(laboratory):
    conn = get_connection()
    prefix = LAB_PREFIX.get(laboratory, "LAB")
    year = date.today().year
    row = conn.execute(
        "SELECT COUNT(*) AS n FROM samples WHERE sample_code LIKE ?",
        (f"{prefix}-{year}-%",),
    ).fetchone()
    conn.close()
    return f"{prefix}-{year}-{row['n'] + 1:04d}"

def add_sample(laboratory, sample_type, source_type, received_by,
               source_reference=None, source_details=None, collected_at=None,
               quantity=None, unit=None, storage_location=None,
               storage_condition=None, priority="routine",
               requested_by=None, notes=None):
    init_sample_tables()
    conn = get_connection()
    c = conn.cursor()
    code = generate_sample_code(laboratory)
    received_at = datetime.now().isoformat(timespec="seconds")
    details_json = json.dumps(source_details) if source_details else None
    c.execute("""
        INSERT INTO samples (
            sample_code, laboratory, sample_type, source_type,
            source_reference, source_details, collected_at, received_at,
            received_by, quantity, unit, storage_location, storage_condition,
            priority, requested_by, notes
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, (
        code, laboratory, sample_type, source_type,
        source_reference, details_json, collected_at, received_at,
        received_by, quantity, unit, storage_location, storage_condition,
        priority, requested_by, notes,
    ))
    sample_id = c.lastrowid
    c.execute("""
        INSERT INTO sample_status_history (sample_id, from_status, to_status, changed_by, comment)
        VALUES (?, NULL, 'received', ?, 'Sample registered')
    """, (sample_id, received_by))
    conn.commit()
    conn.close()
    return {"id": sample_id, "sample_code": code}

def get_sample_by_code(code):
    conn = get_connection()
    row = conn.execute("SELECT * FROM samples WHERE sample_code = ?", (code,)).fetchone()
    conn.close()
    return dict(row) if row else None

def get_sample_history(sample_code):
    conn = get_connection()
    row = conn.execute("SELECT id FROM samples WHERE sample_code = ?", (sample_code,)).fetchone()
    if not row:
        conn.close()
        return []
    rows = conn.execute(
        "SELECT * FROM sample_status_history WHERE sample_id = ? ORDER BY id",
        (row["id"],),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def update_sample_status(sample_code, new_status, changed_by, comment=None):
    if new_status not in SAMPLE_STATUSES:
        raise ValueError(f"Invalid status: {new_status}")
    conn = get_connection()
    c = conn.cursor()
    row = c.execute(
        "SELECT id, status FROM samples WHERE sample_code = ?", (sample_code,),
    ).fetchone()
    if not row:
        conn.close()
        raise ValueError(f"Sample {sample_code} not found")
    c.execute("UPDATE samples SET status = ? WHERE id = ?", (new_status, row["id"]))
    c.execute("""
        INSERT INTO sample_status_history (sample_id, from_status, to_status, changed_by, comment)
        VALUES (?, ?, ?, ?, ?)
    """, (row["id"], row["status"], new_status, changed_by, comment))
    conn.commit()
    conn.close()

def get_samples(laboratory=None, status=None, search=None):
    conn = get_connection()
    q = "SELECT * FROM samples WHERE 1=1"
    args = []
    if laboratory:
        q += " AND laboratory = ?"; args.append(laboratory)
    if status:
        q += " AND status = ?"; args.append(status)
    if search:
        q += " AND (sample_code LIKE ? OR source_reference LIKE ?)"
        args.extend([f"%{search}%", f"%{search}%"])
    q += " ORDER BY received_at DESC"
    rows = conn.execute(q, args).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def make_qr_png(sample_code):
    try:
        import qrcode
        img = qrcode.make(sample_code)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
    except ImportError:
        return None
