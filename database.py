import sqlite3
import os

os.makedirs("data", exist_ok=True)


def connect_db():
    conn = sqlite3.connect("data/laboratory.db")
    conn.row_factory = sqlite3.Row
    return conn


# ==================================================
# EQUIPMENT
# ==================================================
def create_equipment_table():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS equipment (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            equipment_name TEXT NOT NULL,
            equipment_id TEXT UNIQUE NOT NULL,
            laboratory TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            condition TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def add_equipment(name, equipment_id, laboratory, quantity, condition):
    conn = connect_db()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO equipment
            (equipment_name, equipment_id, laboratory, quantity, condition)
            VALUES (?, ?, ?, ?, ?)
        """, (name, equipment_id, laboratory, quantity, condition))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def get_all_equipment():
    conn = connect_db()
    rows = conn.execute("""
        SELECT id, equipment_name, equipment_id, laboratory, quantity, condition
        FROM equipment ORDER BY equipment_name ASC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def search_equipment(keyword):
    conn = connect_db()
    like = f"%{keyword}%"
    rows = conn.execute("""
        SELECT id, equipment_name, equipment_id, laboratory, quantity, condition
        FROM equipment
        WHERE equipment_name LIKE ? OR equipment_id LIKE ?
        ORDER BY equipment_name ASC
    """, (like, like)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_equipment_by_id(equipment_id):
    conn = connect_db()
    row = conn.execute("""
        SELECT id, equipment_name, equipment_id, laboratory, quantity, condition
        FROM equipment WHERE equipment_id = ?
    """, (equipment_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_equipment(original_equipment_id, name, new_equipment_id,
                     laboratory, quantity, condition):
    conn = connect_db()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE equipment
            SET equipment_name = ?, equipment_id = ?, laboratory = ?,
                quantity = ?, condition = ?
            WHERE equipment_id = ?
        """, (name, new_equipment_id, laboratory, quantity, condition,
              original_equipment_id))
        conn.commit()
        return cursor.rowcount > 0
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def delete_equipment(equipment_id):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM equipment WHERE equipment_id = ?", (equipment_id,))
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()
    return deleted


# ==================================================
# SHARED CONDITION HELPER
# ==================================================
def _derive_condition(quantity, min_stock, current_condition=None):
    if current_condition == "Expired":
        return "Expired"
    ms = float(min_stock) if min_stock is not None else 5.0
    q = float(quantity)
    if q <= 0:
        return "Out of Stock"
    if q <= ms:
        return "Low Stock"
    return "Available"


# ==================================================
# CHEMICALS
# ==================================================
def create_chemical_table():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chemicals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chemical_name TEXT NOT NULL,
            chemical_id TEXT UNIQUE NOT NULL,
            laboratory TEXT NOT NULL,
            quantity REAL NOT NULL,
            unit TEXT NOT NULL,
            hazard_level TEXT NOT NULL,
            condition TEXT NOT NULL,
            min_stock REAL DEFAULT 5.0
        )
    """)
    conn.commit()
    conn.close()


def migrate_add_min_stock():
    conn = connect_db()
    try:
        conn.execute("ALTER TABLE chemicals ADD COLUMN min_stock REAL DEFAULT 5.0")
    except sqlite3.OperationalError:
        pass
    conn.commit()
    conn.close()


def add_chemical(name, chemical_id, laboratory, quantity, unit,
                 hazard_level, condition, min_stock=5.0):
    conn = connect_db()
    cursor = conn.cursor()
    auto_cond = _derive_condition(quantity, min_stock, condition)
    try:
        cursor.execute("""
            INSERT INTO chemicals
            (chemical_name, chemical_id, laboratory, quantity, unit,
             hazard_level, condition, min_stock)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (name, chemical_id, laboratory, quantity, unit,
              hazard_level, auto_cond, min_stock))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def get_all_chemicals():
    conn = connect_db()
    rows = conn.execute("""
        SELECT id, chemical_name, chemical_id, laboratory, quantity, unit,
               hazard_level, condition, min_stock
        FROM chemicals ORDER BY chemical_name ASC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def search_chemicals(keyword):
    conn = connect_db()
    like = f"%{keyword}%"
    rows = conn.execute("""
        SELECT id, chemical_name, chemical_id, laboratory, quantity, unit,
               hazard_level, condition, min_stock
        FROM chemicals
        WHERE chemical_name LIKE ? OR chemical_id LIKE ?
        ORDER BY chemical_name ASC
    """, (like, like)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_chemical_by_id(chemical_id):
    conn = connect_db()
    row = conn.execute("""
        SELECT id, chemical_name, chemical_id, laboratory, quantity, unit,
               hazard_level, condition, min_stock
        FROM chemicals WHERE chemical_id = ?
    """, (chemical_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_chemical(original_chemical_id, name, new_chemical_id,
                    laboratory, quantity, unit, hazard_level, condition,
                    min_stock=None):
    conn = connect_db()
    cursor = conn.cursor()
    auto_cond = _derive_condition(quantity, min_stock, condition)
    try:
        if min_stock is None:
            cursor.execute("""
                UPDATE chemicals
                SET chemical_name = ?, chemical_id = ?, laboratory = ?,
                    quantity = ?, unit = ?, hazard_level = ?, condition = ?
                WHERE chemical_id = ?
            """, (name, new_chemical_id, laboratory, quantity, unit,
                  hazard_level, auto_cond, original_chemical_id))
        else:
            cursor.execute("""
                UPDATE chemicals
                SET chemical_name = ?, chemical_id = ?, laboratory = ?,
                    quantity = ?, unit = ?, hazard_level = ?, condition = ?,
                    min_stock = ?
                WHERE chemical_id = ?
            """, (name, new_chemical_id, laboratory, quantity, unit,
                  hazard_level, auto_cond, min_stock, original_chemical_id))
        conn.commit()
        return cursor.rowcount > 0
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def delete_chemical(chemical_id):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM chemicals WHERE chemical_id = ?", (chemical_id,))
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()
    return deleted


# ==================================================
# CHEMICAL STOCK MOVEMENTS
# ==================================================
def create_stock_transactions_table():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chemical_id TEXT NOT NULL,
            transaction_type TEXT NOT NULL,
            quantity REAL NOT NULL,
            unit TEXT NOT NULL,
            reason TEXT,
            performed_by TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


def add_stock_movement(chemical_id, transaction_type, quantity,
                       reason="", performed_by=""):
    if transaction_type not in ("IN", "OUT"):
        return False, "Invalid transaction type."
    if quantity <= 0:
        return False, "Quantity must be positive."
    conn = connect_db()
    cursor = conn.cursor()
    row = cursor.execute("""
        SELECT quantity, unit, min_stock, condition
        FROM chemicals WHERE chemical_id = ?
    """, (chemical_id,)).fetchone()
    if not row:
        conn.close()
        return False, f"Chemical '{chemical_id}' not found."
    current_qty = float(row["quantity"])
    unit = row["unit"]
    min_stock = float(row["min_stock"]) if row["min_stock"] is not None else 5.0
    current_cond = row["condition"]
    if transaction_type == "OUT":
        if quantity > current_qty:
            conn.close()
            return False, (f"Insufficient stock. Current: {current_qty} {unit}, "
                           f"requested: {quantity} {unit}.")
        new_qty = current_qty - quantity
    else:
        new_qty = current_qty + quantity
    cursor.execute("UPDATE chemicals SET quantity = ? WHERE chemical_id = ?",
                   (new_qty, chemical_id))
    new_cond = _derive_condition(new_qty, min_stock, current_cond)
    cursor.execute("UPDATE chemicals SET condition = ? WHERE chemical_id = ?",
                   (new_cond, chemical_id))
    cursor.execute("""
        INSERT INTO stock_transactions
        (chemical_id, transaction_type, quantity, unit, reason, performed_by)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (chemical_id, transaction_type, quantity, unit, reason, performed_by))
    conn.commit()
    conn.close()
    return True, f"Stock {transaction_type}: {quantity} {unit}. New balance: {new_qty} {unit}."


def get_stock_transactions(chemical_id=None, limit=100):
    conn = connect_db()
    if chemical_id:
        rows = conn.execute("""
            SELECT id, chemical_id, transaction_type, quantity, unit,
                   reason, performed_by, timestamp
            FROM stock_transactions WHERE chemical_id = ?
            ORDER BY timestamp DESC, id DESC LIMIT ?
        """, (chemical_id, limit)).fetchall()
    else:
        rows = conn.execute("""
            SELECT id, chemical_id, transaction_type, quantity, unit,
                   reason, performed_by, timestamp
            FROM stock_transactions
            ORDER BY timestamp DESC, id DESC LIMIT ?
        """, (limit,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_low_stock_chemicals():
    conn = connect_db()
    rows = conn.execute("""
        SELECT id, chemical_name, chemical_id, laboratory, quantity, unit,
               hazard_level, condition, min_stock
        FROM chemicals
        WHERE (quantity <= COALESCE(min_stock, 5.0)) OR condition = 'Expired'
        ORDER BY quantity ASC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ==================================================
# CONSUMABLES
# ==================================================
def create_consumables_table():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS consumables (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            consumable_name TEXT NOT NULL,
            consumable_id TEXT UNIQUE NOT NULL,
            laboratory TEXT NOT NULL,
            quantity REAL NOT NULL,
            unit TEXT NOT NULL,
            category TEXT NOT NULL,
            condition TEXT NOT NULL,
            min_stock REAL DEFAULT 5.0
        )
    """)
    conn.commit()
    conn.close()


def add_consumable(name, consumable_id, laboratory, quantity, unit,
                   category, condition, min_stock=5.0):
    conn = connect_db()
    cursor = conn.cursor()
    auto_cond = _derive_condition(quantity, min_stock, condition)
    try:
        cursor.execute("""
            INSERT INTO consumables
            (consumable_name, consumable_id, laboratory, quantity, unit,
             category, condition, min_stock)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (name, consumable_id, laboratory, quantity, unit,
              category, auto_cond, min_stock))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def get_all_consumables():
    conn = connect_db()
    rows = conn.execute("""
        SELECT id, consumable_name, consumable_id, laboratory, quantity, unit,
               category, condition, min_stock
        FROM consumables ORDER BY consumable_name ASC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def search_consumables(keyword):
    conn = connect_db()
    like = f"%{keyword}%"
    rows = conn.execute("""
        SELECT id, consumable_name, consumable_id, laboratory, quantity, unit,
               category, condition, min_stock
        FROM consumables
        WHERE consumable_name LIKE ? OR consumable_id LIKE ? OR category LIKE ?
        ORDER BY consumable_name ASC
    """, (like, like, like)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_consumable_by_id(consumable_id):
    conn = connect_db()
    row = conn.execute("""
        SELECT id, consumable_name, consumable_id, laboratory, quantity, unit,
               category, condition, min_stock
        FROM consumables WHERE consumable_id = ?
    """, (consumable_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_consumable(original_consumable_id, name, new_consumable_id,
                      laboratory, quantity, unit, category, condition,
                      min_stock=None):
    conn = connect_db()
    cursor = conn.cursor()
    auto_cond = _derive_condition(quantity, min_stock, condition)
    try:
        if min_stock is None:
            cursor.execute("""
                UPDATE consumables
                SET consumable_name = ?, consumable_id = ?, laboratory = ?,
                    quantity = ?, unit = ?, category = ?, condition = ?
                WHERE consumable_id = ?
            """, (name, new_consumable_id, laboratory, quantity, unit,
                  category, auto_cond, original_consumable_id))
        else:
            cursor.execute("""
                UPDATE consumables
                SET consumable_name = ?, consumable_id = ?, laboratory = ?,
                    quantity = ?, unit = ?, category = ?, condition = ?,
                    min_stock = ?
                WHERE consumable_id = ?
            """, (name, new_consumable_id, laboratory, quantity, unit,
                  category, auto_cond, min_stock, original_consumable_id))
        conn.commit()
        return cursor.rowcount > 0
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def delete_consumable(consumable_id):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM consumables WHERE consumable_id = ?",
                   (consumable_id,))
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()
    return deleted


def create_consumable_stock_transactions_table():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS consumable_stock_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            consumable_id TEXT NOT NULL,
            transaction_type TEXT NOT NULL,
            quantity REAL NOT NULL,
            unit TEXT NOT NULL,
            reason TEXT,
            performed_by TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


def add_consumable_stock_movement(consumable_id, transaction_type, quantity,
                                   reason="", performed_by=""):
    if transaction_type not in ("IN", "OUT"):
        return False, "Invalid transaction type."
    if quantity <= 0:
        return False, "Quantity must be positive."
    conn = connect_db()
    cursor = conn.cursor()
    row = cursor.execute("""
        SELECT quantity, unit, min_stock, condition
        FROM consumables WHERE consumable_id = ?
    """, (consumable_id,)).fetchone()
    if not row:
        conn.close()
        return False, f"Consumable '{consumable_id}' not found."
    current_qty = float(row["quantity"])
    unit = row["unit"]
    min_stock = float(row["min_stock"]) if row["min_stock"] is not None else 5.0
    current_cond = row["condition"]
    if transaction_type == "OUT":
        if quantity > current_qty:
            conn.close()
            return False, (f"Insufficient stock. Current: {current_qty} {unit}, "
                           f"requested: {quantity} {unit}.")
        new_qty = current_qty - quantity
    else:
        new_qty = current_qty + quantity
    cursor.execute("UPDATE consumables SET quantity = ? WHERE consumable_id = ?",
                   (new_qty, consumable_id))
    new_cond = _derive_condition(new_qty, min_stock, current_cond)
    cursor.execute("UPDATE consumables SET condition = ? WHERE consumable_id = ?",
                   (new_cond, consumable_id))
    cursor.execute("""
        INSERT INTO consumable_stock_transactions
        (consumable_id, transaction_type, quantity, unit, reason, performed_by)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (consumable_id, transaction_type, quantity, unit, reason, performed_by))
    conn.commit()
    conn.close()
    return True, f"Stock {transaction_type}: {quantity} {unit}. New balance: {new_qty} {unit}."


def get_consumable_stock_transactions(consumable_id=None, limit=100):
    conn = connect_db()
    if consumable_id:
        rows = conn.execute("""
            SELECT id, consumable_id, transaction_type, quantity, unit,
                   reason, performed_by, timestamp
            FROM consumable_stock_transactions WHERE consumable_id = ?
            ORDER BY timestamp DESC, id DESC LIMIT ?
        """, (consumable_id, limit)).fetchall()
    else:
        rows = conn.execute("""
            SELECT id, consumable_id, transaction_type, quantity, unit,
                   reason, performed_by, timestamp
            FROM consumable_stock_transactions
            ORDER BY timestamp DESC, id DESC LIMIT ?
        """, (limit,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_low_stock_consumables():
    conn = connect_db()
    rows = conn.execute("""
        SELECT id, consumable_name, consumable_id, laboratory, quantity, unit,
               category, condition, min_stock
        FROM consumables
        WHERE quantity <= COALESCE(min_stock, 5.0)
        ORDER BY quantity ASC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ==================================================
# LABORATORY ACTIVITIES
# ==================================================
def create_activities_table():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            activity_title TEXT NOT NULL,
            activity_code TEXT UNIQUE NOT NULL,
            activity_date TEXT NOT NULL,
            researcher TEXT NOT NULL,
            laboratory TEXT NOT NULL,
            description TEXT,
            chemicals_used TEXT,
            consumables_used TEXT,
            equipment_used TEXT,
            status TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def add_activity(title, code, act_date, researcher, laboratory, description,
                 chemicals_used, consumables_used, equipment_used, status):
    conn = connect_db()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO activities
            (activity_title, activity_code, activity_date, researcher,
             laboratory, description, chemicals_used, consumables_used,
             equipment_used, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (title, code, act_date, researcher, laboratory, description,
              chemicals_used, consumables_used, equipment_used, status))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def get_all_activities():
    conn = connect_db()
    rows = conn.execute("""
        SELECT id, activity_title, activity_code, activity_date, researcher,
               laboratory, description, chemicals_used, consumables_used,
               equipment_used, status
        FROM activities ORDER BY activity_date DESC, id DESC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def search_activities(keyword):
    conn = connect_db()
    like = f"%{keyword}%"
    rows = conn.execute("""
        SELECT id, activity_title, activity_code, activity_date, researcher,
               laboratory, description, chemicals_used, consumables_used,
               equipment_used, status
        FROM activities
        WHERE activity_title LIKE ? OR activity_code LIKE ?
           OR researcher LIKE ? OR laboratory LIKE ?
        ORDER BY activity_date DESC, id DESC
    """, (like, like, like, like)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_activity_by_code(activity_code):
    conn = connect_db()
    row = conn.execute("""
        SELECT id, activity_title, activity_code, activity_date, researcher,
               laboratory, description, chemicals_used, consumables_used,
               equipment_used, status
        FROM activities WHERE activity_code = ?
    """, (activity_code,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_activity(original_code, title, new_code, act_date, researcher,
                    laboratory, description, chemicals_used, consumables_used,
                    equipment_used, status):
    conn = connect_db()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE activities
            SET activity_title = ?, activity_code = ?, activity_date = ?,
                researcher = ?, laboratory = ?, description = ?,
                chemicals_used = ?, consumables_used = ?, equipment_used = ?,
                status = ?
            WHERE activity_code = ?
        """, (title, new_code, act_date, researcher, laboratory, description,
              chemicals_used, consumables_used, equipment_used, status,
              original_code))
        conn.commit()
        return cursor.rowcount > 0
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def delete_activity(activity_code):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM activities WHERE activity_code = ?",
                   (activity_code,))
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()
    return deleted


# ==================================================
# Auto-create everything on import
# ==================================================
create_equipment_table()
create_chemical_table()
migrate_add_min_stock()
create_stock_transactions_table()
create_consumables_table()
create_consumable_stock_transactions_table()
create_activities_table()