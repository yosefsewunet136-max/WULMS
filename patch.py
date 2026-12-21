import shutil
from datetime import datetime

stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy("auth.py", f"auth_backup_{stamp}.py")
shutil.copy("app.py", f"app_backup_{stamp}.py")
print(f"OK: backups created (stamp {stamp})")

# ---- 1. Patch auth.py ----
with open("auth.py", "r", encoding="utf-8-sig") as f:
    auth = f.read()

auth_replacements = [
    (
        '''    "user.manage",
]''',
        '''    "user.manage",
    "samples.view", "samples.create", "samples.edit", "samples.delete",
]'''
    ),
    (
        '''        "report.view", "report.export",
    },
    "Viewer":''',
        '''        "report.view", "report.export",
        "samples.view", "samples.create", "samples.edit",
    },
    "Viewer":'''
    ),
    (
        '''    "Viewer": {
        "report.view", "report.export",
    },''',
        '''    "Viewer": {
        "report.view", "report.export",
        "samples.view",
    },'''
    ),
]

for old, new in auth_replacements:
    if old not in auth:
        print("FAIL auth.py: pattern not found:")
        print(repr(old[:60]))
        raise SystemExit(1)
    auth = auth.replace(old, new, 1)

with open("auth.py", "w", encoding="utf-8") as f:
    f.write(auth)
print("OK: auth.py patched")

# ---- 2. Patch app.py ----
with open("app.py", "r", encoding="utf-8-sig") as f:
    app = f.read()

# 2a. Import samples module
old_imp = "ensure_default_admin()"
new_imp = """ensure_default_admin()

# ---- Samples module (WU-ILMS Phase 2) ----
from samples import (
    init_sample_tables, add_sample, get_samples, get_sample_by_code,
    update_sample_status, get_sample_history, make_qr_png,
    SAMPLE_STATUSES, SAMPLE_TYPES, SOURCE_TYPES, LAB_PREFIX, LAB_LABELS,
)
init_sample_tables()"""

if old_imp not in app:
    print("FAIL app.py: ensure_default_admin() not found")
    raise SystemExit(1)
app = app.replace(old_imp, new_imp, 1)

# 2b. Add Samples to _module_perms
old_mp = '    ("Laboratory Activities", "activity.view"),\n    ("Reports", "report.view"),'
new_mp = ('    ("Laboratory Activities", "activity.view"),\n'
          '    ("Samples Management", "samples.view"),\n'
          '    ("Reports", "report.view"),')

if old_mp not in app:
    print("FAIL app.py: _module_perms block not found")
    raise SystemExit(1)
app = app.replace(old_mp, new_mp, 1)

# 2c. Add sample_management_page() function before Dashboard dispatcher
sample_page_code = '''
def sample_management_page():
    st.header("Sample Management")
    user = st.session_state.get("fullname", "admin")

    tab_register, tab_search, tab_track = st.tabs(
        ["Register Sample", "Search & View", "Update Status"]
    )

    with tab_register:
        with st.form("register_sample_form"):
            col1, col2 = st.columns(2)
            with col1:
                lab = st.selectbox("Laboratory", list(LAB_LABELS.keys()),
                                   format_func=lambda x: LAB_LABELS[x])
                sample_type = st.selectbox("Sample type", SAMPLE_TYPES[lab])
                source_type = st.selectbox("Source type", SOURCE_TYPES)
                source_ref = st.text_input("Source reference (coded ID)")
            with col2:
                quantity = st.number_input("Quantity", min_value=0.0, step=0.1)
                unit = st.text_input("Unit", value="ml")
                storage_loc = st.text_input("Storage location", value="Fridge-1")
                storage_cond = st.text_input("Storage condition", value="4C")
                priority = st.selectbox("Priority", ["routine", "urgent", "critical"])
            notes = st.text_area("Notes (optional)")
            submit = st.form_submit_button("Register & Generate QR")
            if submit:
                try:
                    result = add_sample(
                        laboratory=lab, sample_type=sample_type,
                        source_type=source_type, received_by=user,
                        source_reference=source_ref or None,
                        quantity=quantity or None, unit=unit,
                        storage_location=storage_loc,
                        storage_condition=storage_cond,
                        priority=priority, notes=notes or None,
                    )
                    st.success(f"Registered: **{result['sample_code']}**")
                    st.session_state["last_sample_code"] = result["sample_code"]
                except Exception as e:
                    st.error(f"Failed: {e}")
        last_code = st.session_state.get("last_sample_code")
        if last_code:
            qr = make_qr_png(last_code)
            if qr:
                st.image(qr, caption=last_code, width=180)
                st.download_button("Download QR (PNG)", qr,
                    file_name=f"{last_code}_qr.png", mime="image/png")

    with tab_search:
        c1, c2, c3 = st.columns(3)
        f_lab = c1.selectbox("Lab filter", ["all"] + list(LAB_LABELS.keys()),
            format_func=lambda x: "All" if x == "all" else LAB_LABELS[x],
            key="sample_f_lab")
        f_status = c2.selectbox("Status filter", ["all"] + SAMPLE_STATUSES,
                                key="sample_f_status")
        f_search = c3.text_input("Search (code / ref)", key="sample_f_search")
        rows = get_samples(
            laboratory=None if f_lab == "all" else f_lab,
            status=None if f_status == "all" else f_status,
            search=f_search or None,
        )
        if rows:
            st.dataframe(rows, use_container_width=True)
            st.caption(f"{len(rows)} sample(s) found")
        else:
            st.info("No samples match the filters.")
        st.markdown("---")
        st.subheader("Sample Detail")
        code = st.text_input("Enter sample code to view detail",
                             key="sample_detail_code")
        if code:
            s = get_sample_by_code(code)
            if not s:
                st.warning(f"No sample with code **{code}**.")
            else:
                col_a, col_b = st.columns([2, 1])
                with col_a:
                    st.json({k: v for k, v in s.items() if k != "source_details"})
                with col_b:
                    qr = make_qr_png(code)
                    if qr:
                        st.image(qr, width=150)
                st.write("**Status history:**")
                hist = get_sample_history(code)
                if hist:
                    st.dataframe(hist, use_container_width=True)

    with tab_track:
        st.subheader("Change sample status")
        code = st.text_input("Sample code", key="status_code")
        new_status = st.selectbox("New status", SAMPLE_STATUSES, key="status_new")
        comment = st.text_input("Comment (required for reject/dispose)",
                                key="status_comment")
        if st.button("Update status"):
            if not code:
                st.warning("Enter a sample code.")
            elif new_status in ("rejected", "disposed") and not comment:
                st.warning("Please provide a comment for reject/dispose.")
            else:
                try:
                    update_sample_status(code, new_status, user, comment or None)
                    st.success(f"Sample {code} -> **{new_status}**")
                except Exception as e:
                    st.error(str(e))


'''

old_dash = 'if menu == "Dashboard":'
new_dash = sample_page_code + 'if menu == "Dashboard":'

if old_dash not in app:
    print("FAIL app.py: Dashboard dispatcher not found")
    raise SystemExit(1)
app = app.replace(old_dash, new_dash, 1)

# 2d. Add dispatcher branch before Reports
old_disp = 'elif menu == "Reports":'
new_disp = ('elif menu == "Samples Management":\n'
            '    sample_management_page()\n\n'
            'elif menu == "Reports":')

if old_disp not in app:
    print("FAIL app.py: Reports dispatcher not found")
    raise SystemExit(1)
app = app.replace(old_disp, new_disp, 1)

with open("app.py", "w", encoding="utf-8") as f:
    f.write(app)
print("OK: app.py patched")

print("=" * 50)
print("ALL PATCHES APPLIED SUCCESSFULLY")
print("Now stop Streamlit (Ctrl+C) and restart: streamlit run app.py")
