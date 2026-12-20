"""security_test.py - automated RBAC and auth security tests
Run:  python security_test.py"""

import auth

PASS = 0
FAIL = 0
results = []


def test(name, condition, detail=""):
    global PASS, FAIL
    if condition:
        PASS += 1
        results.append(f"  ✅ PASS  {name}")
    else:
        FAIL += 1
        results.append(f"  ❌ FAIL  {name}  {detail}")


print("=" * 60)
print("WULMS SECURITY TEST REPORT")
print("=" * 60)

# ---------- 1) Password hashing ----------
print("\n[1] Password hashing")
conn = auth.connect_auth()
rows = conn.execute("SELECT username, password_hash, role FROM users").fetchall()
conn.close()
test("At least 1 user exists", len(rows) > 0)
for r in rows:
    test(f"Password for '{r['username']}' is bcrypt-hashed",
         r["password_hash"].startswith("$2b$") or r["password_hash"].startswith("$2a$"),
         f"got: {r['password_hash'][:10]}")
    test(f"Password for '{r['username']}' is not plain text",
         r["password_hash"] != "admin123" and len(r["password_hash"]) > 30)

# ---------- 2) Authentication logic ----------
print("\n[2] Authentication")
ok, user = auth.authenticate("nonexistent_user_xyz", "anything")
test("Non-existent user rejected", ok is False)
test("Returns None user on failure", user is None)

# Test wrong password against real admin (if exists)
admin_row = next((r for r in rows if r["username"] == "admin"), None)
if admin_row:
    ok, _ = auth.authenticate("admin", "wrong_password_xyz_12345")
    test("Wrong password rejected for admin", ok is False)

# ---------- 3) RBAC permission matrix ----------
print("\n[3] RBAC permission matrix")
test("Admin has user.manage", auth.has_permission("Admin", "user.manage"))
test("Manager does NOT have user.manage",
     not auth.has_permission("Manager", "user.manage"))
test("Staff does NOT have user.manage",
     not auth.has_permission("Staff", "user.manage"))
test("Viewer does NOT have user.manage",
     not auth.has_permission("Viewer", "user.manage"))

test("Admin can delete equipment",
     auth.has_permission("Admin", "equipment.delete"))
test("Manager can delete equipment",
     auth.has_permission("Manager", "equipment.delete"))
test("Staff CANNOT delete equipment",
     not auth.has_permission("Staff", "equipment.delete"))
test("Viewer CANNOT delete equipment",
     not auth.has_permission("Viewer", "equipment.delete"))

test("Staff can create equipment",
     auth.has_permission("Staff", "equipment.create"))
test("Staff can do stock.in",
     auth.has_permission("Staff", "stock.in"))
test("Staff can do stock.out",
     auth.has_permission("Staff", "stock.out"))

test("Viewer CANNOT view equipment",
     not auth.has_permission("Viewer", "equipment.view"))
test("Viewer CAN view reports",
     auth.has_permission("Viewer", "report.view"))
test("Viewer CAN export reports",
     auth.has_permission("Viewer", "report.export"))
test("Viewer CANNOT view chemicals",
     not auth.has_permission("Viewer", "chemical.view"))

test("Unknown role has no permissions",
     not auth.has_permission("HackerRole", "equipment.view"))
test("Empty role has no permissions",
     not auth.has_permission("", "equipment.view"))

# ---------- 4) Role coverage ----------
print("\n[4] Role coverage")
roles = auth.get_roles()
test("Roles list = Admin, Manager, Staff, Viewer",
     roles == ["Admin", "Manager", "Staff", "Viewer"],
     f"got: {roles}")

test("All permissions count = 25",
     len(auth.ALL_PERMISSIONS) == 25,
     f"got: {len(auth.ALL_PERMISSIONS)}")

test("Admin has all 25 permissions",
     len(auth.get_role_permissions("Admin")) == 25)
test("Manager has 24 permissions (all except user.manage)",
     len(auth.get_role_permissions("Manager")) == 24)
test("Staff has fewer than Manager",
     len(auth.get_role_permissions("Staff")) < len(auth.get_role_permissions("Manager")))
test("Viewer has fewest permissions",
     len(auth.get_role_permissions("Viewer")) == len(auth.get_role_permissions("Viewer")) and
     len(auth.get_role_permissions("Viewer")) < len(auth.get_role_permissions("Staff")))

# ---------- 5) Duplicate / constraint checks ----------
print("\n[5] Database constraint checks")
test("Duplicate username rejected",
     not auth.create_user("admin", "any", "Viewer"),
     "create_user('admin') should return False")

# ---------- 6) Last-admin logic (indirect test) ----------
print("\n[6] Last-admin protection")
conn = auth.connect_auth()
admin_count = conn.execute(
    "SELECT COUNT(*) FROM users WHERE role = 'Admin'"
).fetchone()[0]
conn.close()
test("At least one Admin exists", admin_count >= 1)
if admin_count == 1:
    results.append("  ℹ️  Only 1 Admin — last-admin guard will block deletion in UI")

# ---------- Summary ----------
print("\n" + "=" * 60)
print("RESULTS")
print("=" * 60)
for line in results:
    print(line)

print("\n" + "=" * 60)
print(f"TOTAL: {PASS} passed, {FAIL} failed")
print("=" * 60)

if FAIL == 0:
    print("\n✅ ALL BACKEND SECURITY TESTS PASSED")
else:
    print(f"\n⚠️  {FAIL} test(s) FAILED — review the ❌ lines above")
