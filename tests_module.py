"""
WU-ILMS — Test Catalog, Test Requests, and Test Results (Phase 3)
"""
import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join("data", "laboratory.db")

LAB_LABELS = {
    "veterinary": "Veterinary (Animal Science)",
    "biotechnology": "Biotechnology",
    "biology": "Biology",
    "industrial_chemistry": "Industrial Chemistry",
    "chemistry": "Chemistry",
    "medical_health": "Medical Health",
}

LAB_PREFIX = {
    "veterinary": "VET",
    "biotechnology": "BIO",
    "biology": "BIOL",
    "industrial_chemistry": "IND",
    "chemistry": "CHEM",
    "medical_health": "MED",
}

TEST_STATUSES = ["pending", "in_progress", "awaiting_verification", "verified", "completed", "cancelled"]
PRIORITIES = ["routine", "urgent", "critical"]

DEFAULT_TESTS = {
    "veterinary": [
        ("Blood smear (parasitology)", "VET-PAR-01", "parasitology", "", "", 24, 1),
        ("Fecal examination", "VET-FEC-01", "parasitology", "", "", 24, 1),
        ("Serology test", "VET-SER-01", "serology", "", "", 48, 1),
        ("Milk quality analysis", "VET-MLK-01", "quality", "", "", 24, 1),
        ("Complete blood count", "VET-CBC-01", "hematology", "cells/uL", "", 24, 1),
    ],
    "biotechnology": [
        ("DNA extraction", "BIO-DNA-01", "molecular", "ng/uL", "", 48, 1),
        ("PCR amplification", "BIO-PCR-01", "molecular", "", "positive/negative", 48, 1),
        ("Gel electrophoresis", "BIO-GEL-01", "molecular", "bp", "", 24, 1),
        ("Plasmid prep", "BIO-PLS-01", "molecular", "ng/uL", "", 48, 1),
    ],
    "biology": [
        ("Microscopy examination", "BIOL-MIC-01", "microscopy", "", "", 24, 1),
        ("Culture identification", "BIOL-CUL-01", "microbiology", "", "", 72, 1),
        ("Specimen identification", "BIOL-ID-01", "taxonomy", "", "", 24, 1),
    ],
    "industrial_chemistry": [
        ("Moisture content", "IND-MOI-01", "physical", "%", "", 24, 1),
        ("pH measurement", "IND-PH-01", "physical", "", "6.5-8.5", 24, 1),
        ("Density test", "IND-DEN-01", "physical", "g/mL", "", 24, 1),
        ("Ash content", "IND-ASH-01", "physical", "%", "", 24, 1),
    ],
    "chemistry": [
        ("pH measurement", "CHEM-PH-01", "physical", "", "6.5-8.5", 24, 1),
        ("Titration analysis", "CHEM-TIT-01", "volumetric", "mL", "", 24, 1),
        ("Reagent purity", "CHEM-PUR-01", "quality", "%", ">=99", 24, 1),
    ],
    "medical_health": [
        ("Complete blood count", "MED-CBC-01", "hematology", "cells/uL", "", 24, 1),
        ("Urinalysis", "MED-URN-01", "clinical", "", "", 24, 1),
        ("Blood glucose", "MED-GLU-01", "clinical", "mg/dL", "70-110", 24, 1),
        ("Stool examination", "MED-STL-01", "parasitology", "", "", 24, 1),
    ],
}


def get_connection():
    os.makedirs("data", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_test_tables():
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS test_catalog (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            laboratory TEXT NOT NULL,
            test_name TEXT NOT NULL,
            test_code TEXT UNIQUE NOT NULL,
            category TEXT,
            unit TEXT,
            reference_range TEXT,
            turnaround_hours INTEGER,
            requires_verification INTEGER DEFAULT 1,
            is_active INTEGER DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS test_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            request_code TEXT UNIQUE NOT NULL,
            sample_code TEXT NOT NULL,
            laboratory TEXT NOT NULL,
            test_id INTEGER NOT NULL,
            requested_by TEXT NOT NULL,
            assigned_to TEXT,
            priority TEXT DEFAULT 'routine',
            status TEXT DEFAULT 'pending',
            requested_at TEXT DEFAULT CURRENT_TIMESTAMP,
            started_at TEXT,
            completed_at TEXT,
            verified_by TEXT,
            verified_at TEXT,
            notes TEXT,
            FOREIGN KEY (test_id) REFERENCES test_catalog(id)
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS test_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            request_id INTEGER NOT NULL,
            result_value TEXT,
            result_unit TEXT,
            qualitative_result TEXT,
            reference_range TEXT,
            is_abnormal INTEGER DEFAULT 0,
            is_critical INTEGER DEFAULT 0,
            interpretation TEXT,
            entered_by TEXT NOT NULL,
            entered_at TEXT DEFAULT CURRENT_TIMESTAMP,
            verified_by TEXT,
            verified_at TEXT,
            FOREIGN KEY (request_id) REFERENCES test_requests(id)
        )
    """)
    c.execute("CREATE INDEX IF NOT EXISTS idx_req_sample ON test_requests(sample_code)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_req_status ON test_requests(status)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_res_req ON test_results(request_id)")
    conn.commit()
    conn.close()


def seed_default_tests():
    conn = get_connection()
    for lab, tests in DEFAULT_TESTS.items():
        for name, code, cat, unit, ref, hours, req_v in tests:
            try:
                conn.execute("""
                    INSERT OR IGNORE INTO test_catalog
                    (laboratory, test_name, test_code, category, unit, reference_range,
                     turnaround_hours, requires_verification)
                    VALUES (?,?,?,?,?,?,?,?)
                """, (lab, name, code, cat, unit, ref, hours, req_v))
            except sqlite3.IntegrityError:
                pass
    conn.commit()
    conn.close()


def get_catalog(laboratory=None, search=None):
    conn = get_connection()
    q = "SELECT * FROM test_catalog WHERE is_active=1"
    args = []
    if laboratory:
        q += " AND laboratory=?"; args.append(laboratory)
    if search:
        q += " AND (test_name LIKE ? OR test_code LIKE ?)"
        args += [f"%{search}%", f"%{search}%"]
    q += " ORDER BY laboratory, test_name"
    rows = [dict(r) for r in conn.execute(q, args).fetchall()]
    conn.close()
    return rows


def get_test_by_id(test_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM test_catalog WHERE id=?", (test_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def add_test_to_catalog(laboratory, test_name, test_code, category=None, unit=None,
                        reference_range=None, turnaround_hours=None,
                        requires_verification=True):
    conn = get_connection()
    try:
        conn.execute("""
            INSERT INTO test_catalog
            (laboratory, test_name, test_code, category, unit, reference_range,
             turnaround_hours, requires_verification)
            VALUES (?,?,?,?,?,?,?,?)
        """, (laboratory, test_name, test_code, category, unit, reference_range,
              turnaround_hours, 1 if requires_verification else 0))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def generate_request_code(laboratory):
    conn = get_connection()
    prefix = LAB_PREFIX.get(laboratory, "LAB")
    year = datetime.now().year
    row = conn.execute(
        "SELECT COUNT(*) AS n FROM test_requests WHERE request_code LIKE ?",
        (f"TR-{prefix}-{year}-%",)
    ).fetchone()
    conn.close()
    return f"TR-{prefix}-{year}-{row['n'] + 1:04d}"


def add_test_request(sample_code, laboratory, test_id, requested_by,
                     priority="routine", assigned_to=None, notes=None):
    conn = get_connection()
    code = generate_request_code(laboratory)
    conn.execute("""
        INSERT INTO test_requests
        (request_code, sample_code, laboratory, test_id, requested_by,
         assigned_to, priority, notes)
        VALUES (?,?,?,?,?,?,?,?)
    """, (code, sample_code, laboratory, test_id, requested_by,
          assigned_to, priority, notes))
    conn.commit()
    req_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.close()
    return {"id": req_id, "request_code": code}


def get_test_requests(laboratory=None, status=None, sample_code=None, search=None):
    conn = get_connection()
    q = """SELECT r.*, c.test_name, c.test_code, c.unit, c.reference_range,
                  c.requires_verification
           FROM test_requests r
           JOIN test_catalog c ON c.id = r.test_id
           WHERE 1=1"""
    args = []
    if laboratory:
        q += " AND r.laboratory=?"; args.append(laboratory)
    if status:
        q += " AND r.status=?"; args.append(status)
    if sample_code:
        q += " AND r.sample_code=?"; args.append(sample_code)
    if search:
        q += " AND (r.request_code LIKE ? OR r.sample_code LIKE ? OR c.test_name LIKE ?)"
        args += [f"%{search}%"] * 3
    q += " ORDER BY r.id DESC"
    rows = [dict(r) for r in conn.execute(q, args).fetchall()]
    conn.close()
    return rows


def get_test_request(request_id):
    conn = get_connection()
    row = conn.execute("""
        SELECT r.*, c.test_name, c.test_code, c.unit, c.reference_range,
               c.requires_verification
        FROM test_requests r
        JOIN test_catalog c ON c.id = r.test_id
        WHERE r.id=?
    """, (request_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def start_test_request(request_id, user):
    conn = get_connection()
    conn.execute("""
        UPDATE test_requests
        SET status='in_progress', assigned_to=COALESCE(assigned_to, ?),
            started_at=CURRENT_TIMESTAMP
        WHERE id=? AND status='pending'
    """, (user, request_id))
    conn.commit()
    conn.close()


def add_test_result(request_id, entered_by, result_value=None, result_unit=None,
                    qualitative_result=None, reference_range=None,
                    is_abnormal=False, is_critical=False, interpretation=None):
    conn = get_connection()
    req = conn.execute("""
        SELECT r.sample_code, c.requires_verification
        FROM test_requests r JOIN test_catalog c ON c.id=r.test_id
        WHERE r.id=?
    """, (request_id,)).fetchone()
    if not req:
        conn.close()
        raise ValueError("Request not found")
    new_status = "awaiting_verification" if req["requires_verification"] else "completed"
    conn.execute("""
        INSERT INTO test_results
        (request_id, result_value, result_unit, qualitative_result,
         reference_range, is_abnormal, is_critical, interpretation, entered_by)
        VALUES (?,?,?,?,?,?,?,?,?)
    """, (request_id, result_value, result_unit, qualitative_result,
          reference_range, 1 if is_abnormal else 0, 1 if is_critical else 0,
          interpretation, entered_by))
    conn.execute("""
        UPDATE test_requests SET status=?, completed_at=CURRENT_TIMESTAMP WHERE id=?
    """, (new_status, request_id))
    if new_status == "completed":
        _maybe_complete_sample(conn, req["sample_code"])
    conn.commit()
    conn.close()
    return {"status": new_status}


def get_results_for_request(request_id):
    conn = get_connection()
    rows = [dict(r) for r in conn.execute(
        "SELECT * FROM test_results WHERE request_id=? ORDER BY id DESC",
        (request_id,)
    ).fetchall()]
    conn.close()
    return rows


def verify_test_request(request_id, verified_by):
    conn = get_connection()
    row = conn.execute("SELECT sample_code FROM test_requests WHERE id=?", (request_id,)).fetchone()
    conn.execute("""
        UPDATE test_requests SET status='completed', verified_by=?, verified_at=CURRENT_TIMESTAMP
        WHERE id=? AND status='awaiting_verification'
    """, (verified_by, request_id))
    conn.execute("""
        UPDATE test_results SET verified_by=?, verified_at=CURRENT_TIMESTAMP
        WHERE request_id=? AND verified_at IS NULL
    """, (verified_by, request_id))
    if row:
        _maybe_complete_sample(conn, row["sample_code"])
    conn.commit()
    conn.close()


def cancel_test_request(request_id, user, reason=None):
    conn = get_connection()
    note = f"Cancelled by {user}: {reason}" if reason else f"Cancelled by {user}"
    conn.execute("""
        UPDATE test_requests SET status='cancelled', notes=COALESCE(?, notes)
        WHERE id=?
    """, (note, request_id))
    conn.commit()
    conn.close()


def _maybe_complete_sample(conn, sample_code):
    """If all requests for this sample are completed/cancelled, mark sample completed."""
    try:
        pending = conn.execute(
            "SELECT COUNT(*) FROM test_requests WHERE sample_code=? AND status NOT IN ('completed','cancelled')",
            (sample_code,)
        ).fetchone()[0]
        if pending == 0:
            conn.execute(
                "UPDATE samples SET status='completed' WHERE sample_code=? AND status IN ('in_analysis','awaiting_result','received')",
                (sample_code,)
            )
    except Exception:
        pass
