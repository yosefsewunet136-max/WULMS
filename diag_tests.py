import os, re, importlib

print("=" * 60)
print("A. File check")
print("=" * 60)
for f in ["tests_module.py", "app.py", "auth.py", "samples.py", "database.py"]:
    if os.path.exists(f):
        print(f"  OK  {f:22} {os.path.getsize(f):>7} bytes")
    else:
        print(f"  MISSING  {f}")

print("\n" + "=" * 60)
print("B. tests_module import")
print("=" * 60)
try:
    import tests_module
    print("  OK: tests_module imports")
    print(f"  DEFAULT_TESTS labs: {len(tests_module.DEFAULT_TESTS)}")
    print(f"  functions: add_test_request={hasattr(tests_module,'add_test_request')}, add_test_result={hasattr(tests_module,'add_test_result')}, verify_test_request={hasattr(tests_module,'verify_test_request')}")
except Exception as e:
    print(f"  FAIL: {type(e).__name__}: {e}")
    raise SystemExit(1)

print("\n" + "=" * 60)
print("C. auth.py — tests permissions")
print("=" * 60)
import auth
print(f"  ALL_PERMISSIONS has tests.view: {'tests.view' in auth.ALL_PERMISSIONS}")
for role in ["Admin", "Manager", "Staff", "Viewer"]:
    perms = auth.ROLE_PERMISSIONS.get(role, set())
    print(f"  {role:8} tests.view={('tests.view' in perms)}  tests.request={('tests.request' in perms)}")

print("\n" + "=" * 60)
print("D. app.py — is Test Management wired in?")
print("=" * 60)
app = open("app.py", encoding="utf-8-sig").read()
checks = {
    "import tests_module block": "from tests_module import" in app,
    "menu entry in _module_perms": "Test Management" in app,
    "sample_management_page/ test page func": "def test_management_page" in app,
    "dispatcher elif menu": 'elif menu == "Test Management"' in app,
    "init_test_tables called": "init_test_tables()" in app,
}
for k, v in checks.items():
    print(f"  {'OK ' if v else 'MISSING'}  {k}")

print("\n" + "=" * 60)
print("E. Syntax check — can app.py compile?")
print("=" * 60)
import py_compile
try:
    py_compile.compile("app.py", doraise=True)
    print("  OK: app.py compiles cleanly")
except py_compile.PyCompileError as e:
    print(f"  FAIL: {e}")

print("\n" + "=" * 60)
print("F. Database — test tables exist?")
print("=" * 60)
import sqlite3
conn = sqlite3.connect("data/laboratory.db")
for t in ["test_catalog", "test_requests", "test_results"]:
    try:
        n = conn.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
        print(f"  {t:18} {n:>4} rows")
    except Exception as e:
        print(f"  {t:18} ERROR: {e}")
conn.close()
