import sqlite3, os, re, glob

print("=" * 60)
print("1. CWD:", os.getcwd())
print("=" * 60)

# Where is laboratory.db?
print("\n2. DB files found:")
for p in glob.glob("**/*.db", recursive=True):
    print(f"   {p}  ({os.path.getsize(p)} bytes)")

# Check if the code uses a different path
print("\n3. DB_PATH references in code:")
for fname in ["database.py", "samples.py", "app.py", "auth.py"]:
    if os.path.exists(fname):
        for i, line in enumerate(open(fname, encoding="utf-8-sig").read().splitlines(), 1):
            if "laboratory.db" in line or "auth.db" in line or "DB_PATH" in line or ".connect(" in line:
                print(f"   {fname}:{i}: {line.strip()[:100]}")

# Row counts + latest equipment
print("\n4. Current DB contents:")
conn = sqlite3.connect("data/laboratory.db")
for t in ["equipment", "chemicals", "consumables", "activities", "samples"]:
    try:
        n = conn.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
        print(f"   {t:15} {n:>5} rows")
    except Exception as e:
        print(f"   {t:15} ERROR: {e}")

print("\n5. Latest 2 equipment rows:")
cur = conn.execute('SELECT * FROM equipment ORDER BY rowid DESC LIMIT 2')
cols = [d[0] for d in cur.description]
for row in cur:
    print("  ", dict(zip(cols, row)))
conn.close()

# ---- Show the add_equipment function ----
print("\n6. add_equipment function source:")
src = open("database.py", encoding="utf-8-sig").read()
m = re.search(r'^def add_equipment\b.*?(?=\ndef |\Z)', src, re.S | re.M)
if m:
    print(m.group()[:2000])
else:
    print("   NOT FOUND")

# ---- Show the equipment form in app.py ----
print("\n7. Equipment registration form block in app.py:")
app = open("app.py", encoding="utf-8-sig").read()
m = re.search(r'if st\.form_submit_button\(["\']Register["\']\):', app)
if m:
    start = max(0, m.start() - 200)
    print(app[start:m.end() + 500])
else:
    print("   form_submit_button('Register') NOT FOUND")
