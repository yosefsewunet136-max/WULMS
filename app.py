import streamlit as st

DEVELOPER_NAME = "Yosef Sewunet"
DEVELOPER_CREDENTIAL = "BSc Biotechnology, 4th Year"
import auth as auth_mod
import io
import csv
import os
import zipfile
from datetime import date
from database import (
    add_equipment, create_equipment_table, get_all_equipment, search_equipment,
    get_equipment_by_id, update_equipment, delete_equipment,
    add_chemical, create_chemical_table, get_all_chemicals, search_chemicals,
    get_chemical_by_id, update_chemical, delete_chemical,
    create_stock_transactions_table, add_stock_movement,
    get_stock_transactions, get_low_stock_chemicals,
    add_consumable, create_consumables_table, get_all_consumables,
    search_consumables, get_consumable_by_id, update_consumable,
    delete_consumable, create_consumable_stock_transactions_table,
    add_consumable_stock_movement, get_consumable_stock_transactions,
    get_low_stock_consumables,
    add_activity, create_activities_table, get_all_activities,
    search_activities, get_activity_by_code, update_activity, delete_activity,
)

from auth import (
    ensure_default_admin, authenticate, create_user,
    get_all_users, delete_user, update_password,
    has_permission, get_role_permissions, ROLE_PERMISSIONS,
    ALL_PERMISSIONS, get_roles,
)


# =========================================================
# Forgot Password UI helpers (WU-ILMS)
# =========================================================
def forgot_password_section():
    with st.expander("🔑 Forgot Password?"):
        st.caption("Submit a password reset request. An Administrator or Laboratory Manager will give you a temporary password.")
        with st.form("forgot_password_form"):
            fp_username = st.text_input("Your Username", key="fp_username")
            fp_contact = st.text_input("Registered Email / Phone / Staff or Student ID", key="fp_contact")
            fp_reason = st.text_area("Reason (optional)", key="fp_reason")
            fp_submit = st.form_submit_button("Submit Reset Request")
            if fp_submit:
                if not fp_username.strip():
                    st.warning("Please enter your username.")
                else:
                    try:
                        res = auth_mod.create_password_reset_request(
                            fp_username.strip(), fp_contact.strip(), fp_reason.strip()
                        )
                        st.toast(f"✅ Request submitted (ID #{res['id']}) for user **{res['username']}**. Contact ICT/Admin to receive a temporary password.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Could not submit request: {e}")


def password_reset_admin_panel():
    try:
        auth_mod.init_password_reset_table()
        pending = auth_mod.get_password_reset_requests("pending")
    except Exception as e:
        st.error(f"Reset panel error: {e}")
        return

    st.subheader("🔑 Password Reset Requests")
    if not pending:
        st.info("No pending password reset requests.")
        return

    for req in pending:
        with st.container(border=True):
            st.write(f"**Request #{req['id']}** — Username: **{req['username']}**")
            st.caption(f"Contact: {req.get('contact') or '—'} | Reason: {req.get('reason') or '—'} | Requested: {req.get('requested_at')}")
            c1, c2 = st.columns(2)
            if c1.button("Approve & Generate Temp Password", key=f"approve_reset_{req['id']}"):
                try:
                    out = auth_mod.approve_password_reset_request(
                        req["id"], st.session_state.get("fullname", "admin")
                    )
                    st.toast(f"✅ Temporary password for **{out['username']}**: `{out['temp_password']}` — give this to the user.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
            if c2.button("Reject", key=f"reject_reset_{req['id']}"):
                try:
                    auth_mod.reject_password_reset_request(
                        req["id"], st.session_state.get("fullname", "admin"), "Rejected by admin"
                    )
                    st.warning("Request rejected.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))



ensure_default_admin()

# ---- Samples module (WU-ILMS Phase 2) ----
from samples import (
    init_sample_tables, add_sample, get_samples, get_sample_by_code,
    update_sample_status, get_sample_history, make_qr_png,
    SAMPLE_STATUSES, SAMPLE_TYPES, SOURCE_TYPES, LAB_PREFIX, LAB_LABELS,
)
init_sample_tables()

# ---- Tests module (WU-ILMS Phase 3) ----
from tests_module import (
    init_test_tables, seed_default_tests,
    get_catalog, add_test_to_catalog, get_test_by_id,
    add_test_request, get_test_requests, get_test_request,
    start_test_request, add_test_result, get_results_for_request,
    verify_test_request, cancel_test_request,
    TEST_STATUSES, PRIORITIES,
)
init_test_tables()
seed_default_tests()

# ---- Booking module (WU-ILMS Phase 4) ----
from datetime import datetime as _bk_dt
from booking_module import (
    init_booking_tables, create_equipment_booking, create_lab_booking,
    get_equipment_bookings, get_lab_bookings,
    approve_booking, reject_booking, cancel_booking,
    check_equipment_conflict, check_lab_conflict,
    get_upcoming_bookings, BOOKING_STATUSES, LAB_LABELS as BKG_LAB_LABELS,
)
init_booking_tables()

create_equipment_table()
create_chemical_table()
create_stock_transactions_table()
create_consumables_table()
create_consumable_stock_transactions_table()
create_activities_table()

st.set_page_config(page_title="WULMS", page_icon="🔬", layout="wide")

# ================= AUTH =================
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = ""
if "fullname" not in st.session_state:
    st.session_state.fullname = ""
if "role" not in st.session_state:
    st.session_state.role = ""


def is_admin():
    return st.session_state.get("role") == "Admin"


def can(perm):
    return has_permission(st.session_state.get("role", ""), perm)


def _do_logout():
    st.session_state.logged_in = False
    st.session_state.username = ""
    st.session_state.fullname = ""
    st.session_state.role = ""
    st.rerun()


def _show_login():
    _c1, _c2, _c3 = st.columns([1, 2, 1])
    with _c2:
        st.title("🔐 WULMS Login")
        st.caption("Wollo University — Laboratory Management System")
        st.caption(f"👨‍💻 Developed by: **{DEVELOPER_NAME}** — {DEVELOPER_CREDENTIAL}")
        with st.form("login_form"):
            _u = st.text_input("Username", key="login_username")
            _p = st.text_input("Password", type="password", key="login_password")
            _ok = st.form_submit_button("Log In", type="primary", use_container_width=True)
        if _ok:
            _success, _user = authenticate(_u.strip(), _p)
            if _success:
                st.session_state.logged_in = True
                st.session_state.username = _user["username"]
                st.session_state.fullname = _user["fullname"] or _user["username"]
                st.session_state.role = _user["role"]
                st.rerun()
            else:
                st.error("❌ Invalid username or password.")
        st.info("First run? Default admin → username: **admin** | password: **admin123** — change it after login.")

    forgot_password_section()


if not st.session_state.logged_in:
    _show_login()
    st.stop()
# ================= END AUTH =================

st.title("🔬 Wollo University")
st.subheader("Laboratory Management System")
st.write("Centralized laboratory resource and activity management.")

LABS = [
    "Biotechnology Laboratory",
    "Microbiology Laboratory",
    "Molecular Biology Laboratory",
    "Biochemistry Laboratory",
    "Other",
]
EQUIPMENT_CONDITIONS = ["Available", "Under Maintenance", "Damaged"]
CHEMICAL_UNITS = ["mL", "L", "g", "kg", "mg", "Bottles", "Boxes", "Units"]
CHEMICAL_HAZARDS = ["Low", "Medium", "High", "Flammable", "Corrosive", "Toxic"]
CHEMICAL_CONDITIONS = ["Available", "Low Stock", "Expired", "Out of Stock"]
CONSUMABLE_UNITS = ["Pieces", "Boxes", "Packs", "Rolls", "Pairs", "Units"]
CONSUMABLE_CATEGORIES = ["Gloves", "Pipette Tips", "Tubes & Plates", "PPE",
                         "Cleaning", "Stationery", "Culture Media", "Other"]
CONSUMABLE_CONDITIONS = ["Available", "Low Stock", "Out of Stock"]
ACTIVITY_STATUSES = ["Planned", "In Progress", "Completed", "Cancelled"]

st.sidebar.title("WULMS Navigation")
st.sidebar.caption(f"👤 **{st.session_state.fullname}**")
st.sidebar.caption(f"Role: **{st.session_state.role}**")
if st.sidebar.button("🚪 Log out", use_container_width=True):
    _do_logout()
st.sidebar.divider()
st.sidebar.caption(f"👨‍💻 Developed by: **{DEVELOPER_NAME}** — {DEVELOPER_CREDENTIAL}")
_module_perms = [
    ("Dashboard", None),
    ("Equipment Management", "equipment.view"),
    ("Chemical Management", "chemical.view"),
    ("Stock Management", "stock.view"),
    ("Consumables Management", "consumable.view"),
    ("Laboratory Activities", "activity.view"),
    ("Samples Management", "samples.view"),
    ("Test Management", "tests.view"),
    ("Booking Management", "booking.view"),
    ("Reports", "report.view"),
    ("User Management", "user.manage"),
]
_modules = [n for n, p in _module_perms if p is None or can(p)]

menu = st.sidebar.selectbox("Select a Module", _modules)

# ---- permission-based module gate (defense in depth) ----
for _name, _perm in _module_perms:
    if menu == _name and _perm and not can(_perm):
        st.error("🔒 Access denied. Your role cannot open this module.")
        st.stop()

# ============================================================
# DASHBOARD
# ============================================================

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
                    st.toast(f"Registered: **{result['sample_code']}**")
                    st.rerun()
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
                    st.toast(f"Sample {code} -> **{new_status}**")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))


def test_management_page():
    st.header("Test Management")
    user = st.session_state.get("fullname", "admin")
    tabs = st.tabs(["Test Catalog", "Request Test", "Results Entry", "Verify Results"])

    with tabs[0]:
        st.subheader("Test Catalog")
        c1, c2 = st.columns(2)
        f_lab = c1.selectbox("Filter lab", ["all"] + list(LAB_LABELS.keys()),
            format_func=lambda x: "All" if x == "all" else LAB_LABELS[x], key="tcat_lab")
        f_search = c2.text_input("Search tests", key="tcat_search")
        rows = get_catalog(laboratory=None if f_lab == "all" else f_lab, search=f_search or None)
        if rows:
            st.dataframe(rows, use_container_width=True)
        else:
            st.info("No tests in catalog yet.")
        with st.expander("Add new test to catalog"):
            with st.form("add_test_form"):
                tlab = st.selectbox("Laboratory", list(LAB_LABELS.keys()),
                    format_func=lambda x: LAB_LABELS[x], key="tnew_lab")
                c1, c2 = st.columns(2)
                tname = c1.text_input("Test name", key="tnew_name")
                tcode = c2.text_input("Test code (unique)", key="tnew_code")
                c3, c4 = st.columns(2)
                tcat = c3.text_input("Category", value="general", key="tnew_cat")
                tunit = c4.text_input("Unit", value="", key="tnew_unit")
                c5, c6 = st.columns(2)
                tref = c5.text_input("Reference range", value="", key="tnew_ref")
                thours = c6.number_input("Turnaround (hours)", min_value=1, value=24, key="tnew_hours")
                treqv = st.checkbox("Requires verification", value=True, key="tnew_reqv")
                if st.form_submit_button("Add Test"):
                    if not tname or not tcode:
                        st.warning("Name and code required.")
                    else:
                        ok = add_test_to_catalog(tlab, tname, tcode, tcat, tunit, tref, thours, treqv)
                        if ok:
                            st.toast(f"Added test {tcode}")
                            st.rerun()
                        else:
                            st.error("Test code already exists.")

    with tabs[1]:
        st.subheader("Create Test Request for a Sample")
        with st.form("request_test_form"):
            sample_code = st.text_input("Sample code (e.g., VET-2026-0001)", key="treq_sample")
            req_lab = st.selectbox("Laboratory", list(LAB_LABELS.keys()),
                format_func=lambda x: LAB_LABELS[x], key="treq_lab")
            cat_tests = get_catalog(laboratory=req_lab)
            if cat_tests:
                test_options = {f"{t['test_name']} ({t['test_code']})": t["id"] for t in cat_tests}
                selected = st.selectbox("Test", list(test_options.keys()), key="treq_test")
            else:
                test_options = {}
                st.info("No tests in this laboratory's catalog.")
                selected = None
            prio = st.selectbox("Priority", PRIORITIES, key="treq_prio")
            assignee = st.text_input("Assign to (username, optional)", key="treq_assign")
            notes = st.text_area("Notes (optional)", key="treq_notes")
            if st.form_submit_button("Create Request"):
                if not sample_code or not test_options:
                    st.warning("Sample code and a valid test are required.")
                else:
                    tid = test_options[selected]
                    res = add_test_request(sample_code, req_lab, tid, user, prio, assignee or None, notes or None)
                    st.toast(f"Request {res['request_code']} created")
                    st.rerun()

        st.markdown("---")
        st.subheader("Existing Requests")
        c1, c2, c3 = st.columns(3)
        rf_lab = c1.selectbox("Filter lab", ["all"] + list(LAB_LABELS.keys()),
            format_func=lambda x: "All" if x == "all" else LAB_LABELS[x], key="treq_flab")
        rf_status = c2.selectbox("Filter status", ["all"] + TEST_STATUSES, key="treq_fstatus")
        rf_search = c3.text_input("Search", key="treq_fsearch")
        reqs = get_test_requests(
            laboratory=None if rf_lab == "all" else rf_lab,
            status=None if rf_status == "all" else rf_status,
            search=rf_search or None,
        )
        if reqs:
            st.dataframe(reqs, use_container_width=True)
        else:
            st.info("No test requests found.")

    with tabs[2]:
        st.subheader("Enter Test Results")
        st.caption("Enter request code from the table above")
        req_code = st.text_input("Request code (TR-...)", key="res_reqcode")
        if req_code:
            all_reqs = get_test_requests(search=req_code)
            match = [r for r in all_reqs if r["request_code"] == req_code.strip()]
            if not match:
                st.warning("No request found with that code.")
            else:
                req = match[0]
                st.info(f"Sample: **{req['sample_code']}** | Test: **{req['test_name']}** | Status: **{req['status']}**")
                if req["status"] == "pending":
                    if st.button("Start Test", key=f"start_{req['id']}"):
                        start_test_request(req["id"], user)
                        st.toast("Test started")
                        st.rerun()
                elif req["status"] == "in_progress":
                    with st.form("enter_result_form"):
                        st.write(f"Unit: {req.get('unit') or '-'}  |  Reference: {req.get('reference_range') or '-'}")
                        rval = st.text_input("Result value (numeric or text)", key="res_val")
                        qval = st.text_input("Qualitative result (optional)", key="res_qval")
                        interp = st.text_area("Interpretation (optional)", key="res_interp")
                        c1, c2 = st.columns(2)
                        abn = c1.checkbox("Abnormal?", key="res_abn")
                        crit = c2.checkbox("Critical?", key="res_crit")
                        if st.form_submit_button("Save Result"):
                            try:
                                out = add_test_result(
                                    req["id"], user,
                                    result_value=rval or None,
                                    result_unit=req.get("unit") or None,
                                    qualitative_result=qval or None,
                                    reference_range=req.get("reference_range") or None,
                                    is_abnormal=abn, is_critical=crit,
                                    interpretation=interp or None,
                                )
                                st.toast(f"Result saved. Status: {out['status']}")
                                st.rerun()
                            except Exception as e:
                                st.error(str(e))
                else:
                    st.info(f"This request is {req['status']} - no result entry needed.")
                results = get_results_for_request(req["id"])
                if results:
                    st.write("**Existing results:**")
                    st.dataframe(results, use_container_width=True)

    with tabs[3]:
        st.subheader("Verify Test Results")
        pending_v = get_test_requests(status="awaiting_verification")
        if not pending_v:
            st.info("No results awaiting verification.")
        else:
            for req in pending_v:
                with st.container(border=True):
                    st.write(f"**{req['request_code']}** - Sample: {req['sample_code']} - Test: {req['test_name']}")
                    st.caption(f"Lab: {req['laboratory']} | Priority: {req['priority']} | Assigned: {req['assigned_to'] or '-'}")
                    results = get_results_for_request(req["id"])
                    if results:
                        st.dataframe(results, use_container_width=True)
                    c1, c2 = st.columns(2)
                    if c1.button("Verify & Complete", key=f"verify_{req['id']}"):
                        verify_test_request(req["id"], user)
                        st.toast(f"{req['request_code']} verified")
                        st.rerun()
                    if c2.button("Cancel Request", key=f"cancel_{req['id']}"):
                        cancel_test_request(req["id"], user, "Cancelled during verification")
                        st.toast(f"{req['request_code']} cancelled")
                        st.rerun()


def booking_management_page():
    st.header("Booking Management")
    user = st.session_state.get("fullname", "admin")
    role = st.session_state.get("role", "Viewer")
    can_approve = can("booking.approve")

    tabs = st.tabs(["Book Equipment", "Book Laboratory", "Manage Bookings", "Calendar"])

    # ============ TAB 1 — Book Equipment ============
    with tabs[0]:
        st.subheader("Reserve an Equipment Item")
        eq_list = get_all_equipment() or []
        if not eq_list:
            st.info("No equipment registered yet. Go to Equipment Management to add some.")
        else:
            eq_options = {}
            for eq in eq_list:
                name = eq.get("equipment_name") or eq.get("name") or "Unnamed"
                code = eq.get("equipment_id") or str(eq.get("id"))
                lab = eq.get("laboratory", "")
                label = f"{name} [{code}] — {lab}"
                eq_options[label] = eq

            with st.form("book_equipment_form"):
                sel = st.selectbox("Select equipment", list(eq_options.keys()), key="bke_sel")
                c1, c2 = st.columns(2)
                d1 = c1.date_input("Date", key="bke_date")
                t_start = c2.time_input("Start time", key="bke_tstart")
                c3, c4 = st.columns(2)
                t_end = c3.time_input("End time", key="bke_tend")
                purpose = c4.text_input("Purpose", key="bke_purpose")
                submitted = st.form_submit_button("Request Booking")

                if submitted:
                    eq = eq_options[sel]
                    try:
                        eq_pk = eq.get("id")
                        eq_code = eq.get("equipment_id") or str(eq_pk)
                        eq_name = eq.get("equipment_name") or eq.get("name") or "Equipment"
                        eq_lab = eq.get("laboratory", "")
                        start_dt = f"{d1} {t_start.strftime('%H:%M')}"
                        end_dt = f"{d1} {t_end.strftime('%H:%M')}"
                        res = create_equipment_booking(
                            equipment_pk=eq_pk, equipment_code=eq_code,
                            equipment_name=eq_name, laboratory=eq_lab,
                            requested_by=user, purpose=purpose,
                            start_at=start_dt, end_at=end_dt,
                        )
                        st.toast(f"Booking {res['booking_code']} created (pending approval)")
                        st.rerun()
                    except Exception as e:
                        st.error(str(e))

    # ============ TAB 2 — Book Laboratory ============
    with tabs[1]:
        st.subheader("Reserve a Whole Laboratory")
        with st.form("book_lab_form"):
            lab_key = st.selectbox(
                "Laboratory", list(BKG_LAB_LABELS.keys()),
                format_func=lambda x: BKG_LAB_LABELS[x], key="bkl_lab"
            )
            c1, c2 = st.columns(2)
            d1 = c1.date_input("Date", key="bkl_date")
            t_start = c2.time_input("Start time", key="bkl_tstart")
            c3, c4 = st.columns(2)
            t_end = c3.time_input("End time", key="bkl_tend")
            participants = c4.number_input("Expected participants", min_value=1, value=10, key="bkl_part")
            purpose = st.text_area("Purpose / class", key="bkl_purpose")
            submitted = st.form_submit_button("Request Lab Booking")

            if submitted:
                try:
                    start_dt = f"{d1} {t_start.strftime('%H:%M')}"
                    end_dt = f"{d1} {t_end.strftime('%H:%M')}"
                    res = create_lab_booking(
                        laboratory=lab_key, requested_by=user, purpose=purpose,
                        expected_participants=participants,
                        start_at=start_dt, end_at=end_dt,
                    )
                    st.toast(f"Booking {res['booking_code']} created (pending approval)")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

    # ============ TAB 3 — Manage Bookings ============
    with tabs[2]:
        st.subheader("Approve / Reject / Cancel Bookings")
        c1, c2, c3 = st.columns(3)
        kind = c1.selectbox("Type", ["equipment", "lab"], key="mng_kind")
        f_status = c2.selectbox("Status filter", ["all"] + BOOKING_STATUSES, key="mng_status")
        f_search = c3.text_input("Search", key="mng_search")

        if kind == "equipment":
            rows = get_equipment_bookings(
                status=None if f_status == "all" else f_status,
                search=f_search or None,
            )
        else:
            rows = get_lab_bookings(
                status=None if f_status == "all" else f_status,
                search=f_search or None,
            )

        if not rows:
            st.info("No bookings found.")
        else:
            for r in rows:
                with st.container(border=True):
                    if kind == "equipment":
                        title = f"**{r['booking_code']}** — {r['equipment_name']} ({r.get('laboratory','')})"
                    else:
                        title = f"**{r['booking_code']}** — Lab: {r['laboratory']}"
                    st.write(title)
                    st.caption(
                        f"By: {r['requested_by']} | {r['start_at']} → {r['end_at']} | "
                        f"Status: **{r['status']}** | Purpose: {r.get('purpose') or '-'}"
                    )
                    if r["status"] == "pending" and can_approve:
                        c_a, c_b = st.columns(2)
                        if c_a.button("✅ Approve", key=f"app_{kind}_{r['id']}"):
                            try:
                                approve_booking(kind, r["id"], user)
                                st.toast(f"{r['booking_code']} approved")
                                st.rerun()
                            except Exception as e:
                                st.error(str(e))
                        if c_b.button("❌ Reject", key=f"rej_{kind}_{r['id']}"):
                            try:
                                reject_booking(kind, r["id"], user, "Rejected by manager")
                                st.toast(f"{r['booking_code']} rejected")
                                st.rerun()
                            except Exception as e:
                                st.error(str(e))
                    if r["status"] in ("pending", "approved") and r["requested_by"] == user:
                        if st.button("Cancel Booking", key=f"cancel_{kind}_{r['id']}"):
                            try:
                                cancel_booking(kind, r["id"], user)
                                st.toast(f"{r['booking_code']} cancelled")
                                st.rerun()
                            except Exception as e:
                                st.error(str(e))

    # ============ TAB 4 — Calendar ============
    with tabs[3]:
        st.subheader("Upcoming Bookings (next 14 days)")
        upcoming = get_upcoming_bookings(days=14)
        if not upcoming:
            st.info("No upcoming bookings.")
        else:
            for u in upcoming:
                icon = "🔧" if u["kind"] == "equipment" else "🏫"
                st.write(
                    f"{icon} **{u['booking_code']}** — {u['item']} | "
                    f"{u['start_at']} → {u['end_at']} | "
                    f"By {u['requested_by']} | Status: **{u['status']}**"
                )


if menu == "Dashboard":
    st.header("Laboratory Dashboard")
    all_eq = get_all_equipment()
    all_ch = get_all_chemicals()
    all_cn = get_all_consumables()

    st.subheader("🧪 Equipment Overview")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Equipment Types", len(all_eq))
    c2.metric("Total Units", sum(r["quantity"] for r in all_eq) if all_eq else 0)
    c3.metric("Available", sum(1 for r in all_eq if r["condition"] == "Available"))
    c4.metric("Under Maintenance", sum(1 for r in all_eq if r["condition"] == "Under Maintenance"))

    st.subheader("⚗️ Chemical Overview")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Chemical Types", len(all_ch))
    c2.metric("Available", sum(1 for r in all_ch if r["condition"] == "Available"))
    c3.metric("Low Stock", sum(1 for r in all_ch if r["condition"] == "Low Stock"))
    c4.metric("Expired", sum(1 for r in all_ch if r["condition"] == "Expired"))

    st.subheader("🧤 Consumables Overview")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Consumable Types", len(all_cn))
    c2.metric("Available", sum(1 for r in all_cn if r["condition"] == "Available"))
    c3.metric("Low Stock", sum(1 for r in all_cn if r["condition"] == "Low Stock"))
    c4.metric("Out of Stock", sum(1 for r in all_cn if r["condition"] == "Out of Stock"))

    st.divider()
    st.subheader("⚠️ Stock Alerts")
    low_ch = get_low_stock_chemicals()
    low_cn = get_low_stock_consumables()
    if low_ch or low_cn:
        if low_ch:
            st.markdown(f"**Chemicals needing attention ({len(low_ch)})**")
            for item in low_ch:
                ms = item["min_stock"] if item["min_stock"] is not None else 5.0
                if item["condition"] == "Expired":
                    st.error(f"🕒 **EXPIRED:** {item['chemical_name']} ({item['chemical_id']}) — {item['quantity']} {item['unit']}")
                else:
                    st.warning(f"🟡 **LOW:** {item['chemical_name']} ({item['chemical_id']}) — {item['quantity']} {item['unit']} (min: {ms} {item['unit']})")
        if low_cn:
            st.markdown(f"**Consumables needing attention ({len(low_cn)})**")
            for item in low_cn:
                ms = item["min_stock"] if item["min_stock"] is not None else 5.0
                st.warning(f"🟡 **LOW:** {item['consumable_name']} ({item['consumable_id']}) — {item['quantity']} {item['unit']} (min: {ms} {item['unit']})")
    else:
        st.toast("✅ All chemicals and consumables are above minimum stock levels.")
        st.rerun()

# ============================================================
# EQUIPMENT MANAGEMENT
# ============================================================
elif menu == "Equipment Management":
    st.header("Equipment Management")
    tab_register, tab_edit, tab_delete, tab_inventory = st.tabs(
        ["📝 Register", "✏️ Edit", "🗑️ Delete", "📋 Inventory"]
    )

    with tab_register:
        st.subheader("Register New Equipment")
        with st.form("equipment_form", clear_on_submit=True):
            en = st.text_input("Equipment Name")
            ei = st.text_input("Equipment ID")
            lab = st.selectbox("Laboratory", LABS, key="eq_lab")
            qty = st.number_input("Quantity", min_value=1, step=1)
            cond = st.selectbox("Equipment Condition", EQUIPMENT_CONDITIONS)
            sub = st.form_submit_button("Register Equipment")
        if sub:
            if en.strip() and ei.strip():
                if add_equipment(en.strip(), ei.strip(), lab, int(qty), cond):
                    st.toast("Equipment registered successfully!")
                    st.rerun()
                else:
                    st.error(f"Equipment ID '{ei}' already exists.")
            else:
                st.error("Please enter equipment name and ID.")

    with tab_edit:
        st.subheader("Edit Existing Equipment")
        all_eq = get_all_equipment()
        if not all_eq:
            st.info("No equipment registered yet.")
        else:
            l2i = {f"{r['equipment_id']} — {r['equipment_name']}": r["equipment_id"] for r in all_eq}
            ch = st.selectbox("Select equipment to edit", list(l2i.keys()), key="eq_edit_select")
            sid = l2i[ch]
            cur = get_equipment_by_id(sid)
            with st.form("edit_eq_form"):
                nn = st.text_input("Equipment Name", value=cur["equipment_name"])
                ni = st.text_input("Equipment ID", value=cur["equipment_id"])
                li = LABS.index(cur["laboratory"]) if cur["laboratory"] in LABS else 0
                nl = st.selectbox("Laboratory", LABS, index=li, key="eq_edit_lab")
                nq = st.number_input("Quantity", min_value=1, step=1, value=int(cur["quantity"]))
                ci = EQUIPMENT_CONDITIONS.index(cur["condition"]) if cur["condition"] in EQUIPMENT_CONDITIONS else 0
                nc = st.selectbox("Condition", EQUIPMENT_CONDITIONS, index=ci)
                upd = st.form_submit_button("💾 Update Equipment")
            if upd:
                if not nn.strip() or not ni.strip():
                    st.error("Name and ID are required.")
                elif update_equipment(sid, nn.strip(), ni.strip(), nl, int(nq), nc):
                    st.toast(f"Equipment '{ni}' updated.")
                    st.rerun()
                else:
                    st.error(f"Could not update — ID '{ni}' is already used.")

    with tab_delete:
        st.subheader("Delete Equipment")
        all_eq = get_all_equipment()
        if not all_eq:
            st.info("No equipment registered yet.")
        else:
            l2i = {f"{r['equipment_id']} — {r['equipment_name']} ({r['laboratory']})": r["equipment_id"] for r in all_eq}
            ch = st.selectbox("Select equipment to delete", list(l2i.keys()), key="eq_del_select")
            sid = l2i[ch]
            st.warning(f"You are about to delete **{sid}**. This cannot be undone.")
            conf = st.checkbox("I confirm I want to delete this equipment", key="eq_del_confirm")
            if not can("equipment.delete"):
                st.info("🔒 Your role cannot delete records.")
            if st.button("🗑️ Delete Equipment", type="primary", disabled=(not conf) or (not can("equipment.delete")), key="eq_del_btn"):
                if delete_equipment(sid):
                    st.toast(f"Deleted '{sid}'.")
                    st.rerun()
                else:
                    st.error(f"Could not delete '{sid}'.")

    with tab_inventory:
        st.subheader("📋 Equipment Inventory")
        kw = st.text_input("🔍 Search by name or equipment ID", placeholder="e.g. Microscope or MIC-001", key="eq_search")
        if kw.strip():
            rows = search_equipment(kw.strip())
            st.caption(f"Showing {len(rows)} result(s) for '{kw}'" if rows else f"No equipment matched '{kw}'.")
        else:
            rows = get_all_equipment()
            st.caption(f"Showing all equipment ({len(rows)} item(s))")
        if rows:
            st.dataframe([{"ID": r["id"], "Name": r["equipment_name"], "Equipment ID": r["equipment_id"],
                           "Laboratory": r["laboratory"], "Quantity": r["quantity"],
                           "Condition": r["condition"]} for r in rows],
                         use_container_width=True, hide_index=True)
        else:
            st.info("No equipment registered yet.")

# ============================================================
# CHEMICAL MANAGEMENT
# ============================================================
elif menu == "Chemical Management":
    st.header("Chemical Management")
    st.caption("💡 Use **Stock Management** for Stock IN / Stock OUT.")
    tab_register, tab_edit, tab_delete, tab_inventory = st.tabs(
        ["📝 Register", "✏️ Edit", "🗑️ Delete", "📋 Inventory"]
    )

    with tab_register:
        st.subheader("Register New Chemical")
        with st.form("chemical_form", clear_on_submit=True):
            cn = st.text_input("Chemical Name")
            ci = st.text_input("Chemical ID")
            lab = st.selectbox("Laboratory", LABS, key="ch_lab")
            colq, colu = st.columns([2, 1])
            with colq:
                qty = st.number_input("Initial Quantity", min_value=0.0, step=0.5, format="%.2f")
            with colu:
                unit = st.selectbox("Unit", CHEMICAL_UNITS)
            ms = st.number_input("Minimum Stock Threshold", min_value=0.0, step=0.5, format="%.2f", value=5.0)
            haz = st.selectbox("Hazard Level", CHEMICAL_HAZARDS)
            cond = st.selectbox("Condition", CHEMICAL_CONDITIONS)
            sub = st.form_submit_button("Register Chemical")
        if sub:
            if cn.strip() and ci.strip():
                if add_chemical(cn.strip(), ci.strip(), lab, float(qty), unit, haz, cond, float(ms)):
                    st.toast("Chemical registered successfully!")
                    st.rerun()
                else:
                    st.error(f"Chemical ID '{ci}' already exists.")
            else:
                st.error("Please enter chemical name and ID.")

    with tab_edit:
        st.subheader("Edit Existing Chemical")
        all_ch = get_all_chemicals()
        if not all_ch:
            st.info("No chemicals registered yet.")
        else:
            l2i = {f"{r['chemical_id']} — {r['chemical_name']}": r["chemical_id"] for r in all_ch}
            ch = st.selectbox("Select chemical to edit", list(l2i.keys()), key="ch_edit_select")
            sid = l2i[ch]
            cur = get_chemical_by_id(sid)
            with st.form("edit_ch_form"):
                nn = st.text_input("Chemical Name", value=cur["chemical_name"])
                ni = st.text_input("Chemical ID", value=cur["chemical_id"])
                li = LABS.index(cur["laboratory"]) if cur["laboratory"] in LABS else 0
                nl = st.selectbox("Laboratory", LABS, index=li, key="ch_edit_lab")
                colq, colu = st.columns([2, 1])
                with colq:
                    nq = st.number_input("Quantity", min_value=0.0, step=0.5, format="%.2f", value=float(cur["quantity"]))
                with colu:
                    ui = CHEMICAL_UNITS.index(cur["unit"]) if cur["unit"] in CHEMICAL_UNITS else 0
                    nu = st.selectbox("Unit", CHEMICAL_UNITS, index=ui)
                cm = cur["min_stock"] if cur["min_stock"] is not None else 5.0
                nm = st.number_input("Minimum Stock Threshold", min_value=0.0, step=0.5, format="%.2f", value=float(cm))
                hi = CHEMICAL_HAZARDS.index(cur["hazard_level"]) if cur["hazard_level"] in CHEMICAL_HAZARDS else 0
                nh = st.selectbox("Hazard Level", CHEMICAL_HAZARDS, index=hi)
                ci2 = CHEMICAL_CONDITIONS.index(cur["condition"]) if cur["condition"] in CHEMICAL_CONDITIONS else 0
                nc = st.selectbox("Condition", CHEMICAL_CONDITIONS, index=ci2)
                upd = st.form_submit_button("💾 Update Chemical")
            if upd:
                if not nn.strip() or not ni.strip():
                    st.error("Name and ID are required.")
                elif update_chemical(sid, nn.strip(), ni.strip(), nl, float(nq), nu, nh, nc, float(nm)):
                    st.toast(f"Chemical '{ni}' updated.")
                    st.rerun()
                else:
                    st.error(f"Could not update — ID '{ni}' is already used.")

    with tab_delete:
        st.subheader("Delete Chemical")
        all_ch = get_all_chemicals()
        if not all_ch:
            st.info("No chemicals registered yet.")
        else:
            l2i = {f"{r['chemical_id']} — {r['chemical_name']} ({r['laboratory']})": r["chemical_id"] for r in all_ch}
            ch = st.selectbox("Select chemical to delete", list(l2i.keys()), key="ch_del_select")
            sid = l2i[ch]
            st.warning(f"You are about to delete **{sid}**. This cannot be undone.")
            conf = st.checkbox("I confirm I want to delete this chemical", key="ch_del_confirm")
            if not can("chemical.delete"):
                st.info("🔒 Your role cannot delete records.")
            if st.button("🗑️ Delete Chemical", type="primary", disabled=(not conf) or (not can("chemical.delete")), key="ch_del_btn"):
                if delete_chemical(sid):
                    st.toast(f"Deleted '{sid}'.")
                    st.rerun()
                else:
                    st.error(f"Could not delete '{sid}'.")

    with tab_inventory:
        st.subheader("📋 Chemical Inventory")
        kw = st.text_input("🔍 Search by name or chemical ID", placeholder="e.g. Ethanol or ETH-001", key="ch_search")
        if kw.strip():
            rows = search_chemicals(kw.strip())
            st.caption(f"Showing {len(rows)} result(s) for '{kw}'" if rows else f"No chemical matched '{kw}'.")
        else:
            rows = get_all_chemicals()
            st.caption(f"Showing all chemicals ({len(rows)} item(s))")
        if rows:
            st.dataframe([{"ID": r["id"], "Name": r["chemical_name"], "Chemical ID": r["chemical_id"],
                           "Laboratory": r["laboratory"], "Quantity": f"{r['quantity']} {r['unit']}",
                           "Min Stock": f"{(r['min_stock'] if r['min_stock'] is not None else 5.0)} {r['unit']}",
                           "Hazard": r["hazard_level"], "Condition": r["condition"]} for r in rows],
                         use_container_width=True, hide_index=True)
        else:
            st.info("No chemicals registered yet.")

# ============================================================
# STOCK MANAGEMENT
# ============================================================
elif menu == "Stock Management":
    st.header("📦 Stock Management")
    st.caption("Record Stock IN (deliveries / restocks) and Stock OUT (usage / disposal).")
    all_ch = get_all_chemicals()
    all_tx = get_stock_transactions(limit=1000)
    low_stock = get_low_stock_chemicals()
    today_str = date.today().isoformat()
    tx_today = [t for t in all_tx if t["timestamp"] and str(t["timestamp"]).startswith(today_str)]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Registered Chemicals", len(all_ch))
    c2.metric("Low Stock / Expired", len(low_stock))
    c3.metric("Total Transactions", len(all_tx))
    c4.metric("Today's Activity", len(tx_today))

    st.divider()
    tab_ops, tab_overview, tab_history, tab_alerts = st.tabs(
        ["🔄 Stock IN / OUT", "📋 Stock Overview", "📜 History", "⚠️ Alerts"]
    )

    with tab_ops:
        if not all_ch:
            st.info("No chemicals registered yet.")
        else:
            l2i = {f"{r['chemical_id']} — {r['chemical_name']}": r["chemical_id"] for r in all_ch}
            ch = st.selectbox("Select chemical", list(l2i.keys()), key="stock_select")
            sid = l2i[ch]
            cur = get_chemical_by_id(sid)
            ms = cur["min_stock"] if cur["min_stock"] is not None else 5.0
            s1, s2, s3, s4 = st.columns(4)
            s1.metric("Current Stock", f"{cur['quantity']} {cur['unit']}")
            s2.metric("Minimum Stock", f"{ms} {cur['unit']}")
            s3.metric("Condition", cur["condition"])
            if cur["quantity"] <= 0:
                status = "🔴 Out of Stock"
            elif cur["quantity"] <= ms:
                status = "🟡 Low Stock"
            else:
                status = "🟢 OK"
            s4.metric("Status", status)
            st.divider()
            cin, cout = st.columns(2)

            with cin:
                st.markdown("### ➕ Stock IN")
                with st.form("stock_in_form", clear_on_submit=True):
                    iq = st.number_input("Quantity to add", min_value=0.01, step=0.5, format="%.2f", key="in_qty")
                    ir = st.text_input("Reason", placeholder="e.g. New delivery", key="in_reason")
                    ib = st.text_input("Performed by", key="in_by")
                    ibt = st.form_submit_button("➕ Add to Stock", type="primary")
                if ibt:
                    ok, msg = add_stock_movement(sid, "IN", float(iq), ir or "Restock", ib or "Unknown")
                    if ok:
                        st.toast(msg)
                        st.rerun()
                    else:
                        st.error(msg)

            with cout:
                st.markdown("### ➖ Stock OUT")
                with st.form("stock_out_form", clear_on_submit=True):
                    oq = st.number_input("Quantity to remove", min_value=0.01, step=0.5, format="%.2f", key="out_qty")
                    orr = st.text_input("Reason", placeholder="e.g. Used in experiment", key="out_reason")
                    ob = st.text_input("Performed by", key="out_by")
                    obt = st.form_submit_button("➖ Remove from Stock")
                if obt:
                    ok, msg = add_stock_movement(sid, "OUT", float(oq), orr or "Usage", ob or "Unknown")
                    if ok:
                        st.toast(msg)
                        st.rerun()
                    else:
                        st.error(msg)

    with tab_overview:
        st.subheader("📋 All Chemicals — Current Stock Levels")
        if not all_ch:
            st.info("No chemicals registered yet.")
        else:
            kw = st.text_input("🔍 Filter", placeholder="name or ID", key="stock_overview_search")
            rows = all_ch
            if kw.strip():
                k = kw.strip().lower()
                rows = [r for r in all_ch if k in r["chemical_name"].lower() or k in r["chemical_id"].lower()]
            if rows:
                def sstatus(r):
                    q = float(r["quantity"])
                    ms = float(r["min_stock"]) if r["min_stock"] is not None else 5.0
                    if r["condition"] == "Expired":
                        return "🕒 Expired"
                    if q <= 0:
                        return "🔴 Out of Stock"
                    if q <= ms:
                        return "🟡 Low Stock"
                    return "🟢 OK"
                st.dataframe([{"Name": r["chemical_name"], "ID": r["chemical_id"], "Lab": r["laboratory"],
                               "Stock": f"{r['quantity']} {r['unit']}",
                               "Min": f"{(r['min_stock'] if r['min_stock'] is not None else 5.0)} {r['unit']}",
                               "Status": sstatus(r), "Hazard": r["hazard_level"]} for r in rows],
                             use_container_width=True, hide_index=True)

    with tab_history:
        st.subheader("📜 Stock Transaction History")
        if not all_tx:
            st.info("No transactions yet.")
        else:
            f1, f2 = st.columns([2, 1])
            with f1:
                cf = st.selectbox("Filter by chemical",
                                  ["All chemicals"] + [f"{r['chemical_id']} — {r['chemical_name']}" for r in all_ch],
                                  key="hist_chem_filter")
            with f2:
                tf = st.selectbox("Filter by type", ["All", "IN only", "OUT only"], key="hist_type_filter")
            filtered = all_tx
            if cf != "All chemicals":
                cid = cf.split(" — ")[0]
                filtered = [t for t in filtered if t["chemical_id"] == cid]
            if tf == "IN only":
                filtered = [t for t in filtered if t["transaction_type"] == "IN"]
            elif tf == "OUT only":
                filtered = [t for t in filtered if t["transaction_type"] == "OUT"]
            st.caption(f"Showing {len(filtered)} transaction(s)")
            if filtered:
                st.dataframe([{"Date": t["timestamp"], "Chemical": t["chemical_id"],
                               "Type": "IN ➕" if t["transaction_type"] == "IN" else "OUT ➖",
                               "Quantity": f"{t['quantity']} {t['unit']}",
                               "Reason": t["reason"] or "", "By": t["performed_by"] or ""} for t in filtered],
                             use_container_width=True, hide_index=True)

    with tab_alerts:
        st.subheader("⚠️ Chemical Stock Alerts")
        if not low_stock:
            st.toast("✅ All chemicals are above their minimum stock levels.")
            st.rerun()
        else:
            st.warning(f"**{len(low_stock)} chemical(s)** need attention:")
            for item in low_stock:
                ms = item["min_stock"] if item["min_stock"] is not None else 5.0
                if item["condition"] == "Expired":
                    st.error(f"🕒 **EXPIRED:** {item['chemical_name']} ({item['chemical_id']}) — {item['quantity']} {item['unit']}")
                else:
                    st.warning(f"🟡 **LOW:** {item['chemical_name']} ({item['chemical_id']}) — {item['quantity']} {item['unit']} (min: {ms} {item['unit']})")

# ============================================================
# CONSUMABLES MANAGEMENT
# ============================================================
elif menu == "Consumables Management":
    st.header("🧤 Consumables Management")
    st.caption("Track gloves, pipette tips, tubes, PPE, and other lab consumables.")
    tab_register, tab_edit, tab_delete, tab_inventory, tab_stock = st.tabs(
        ["📝 Register", "✏️ Edit", "🗑️ Delete", "📋 Inventory", "📦 Stock"]
    )

    with tab_register:
        st.subheader("Register New Consumable")
        with st.form("consumable_form", clear_on_submit=True):
            cn = st.text_input("Consumable Name", placeholder="e.g. Nitrile Gloves")
            ci = st.text_input("Consumable ID", placeholder="e.g. GLV-001")
            lab = st.selectbox("Laboratory", LABS, key="cn_lab")
            cat = st.selectbox("Category", CONSUMABLE_CATEGORIES)
            colq, colu = st.columns([2, 1])
            with colq:
                qty = st.number_input("Initial Quantity", min_value=0.0, step=1.0, format="%.2f")
            with colu:
                unit = st.selectbox("Unit", CONSUMABLE_UNITS)
            ms = st.number_input("Minimum Stock Threshold", min_value=0.0, step=1.0, format="%.2f", value=10.0)
            cond = st.selectbox("Condition", CONSUMABLE_CONDITIONS)
            sub = st.form_submit_button("Register Consumable")
        if sub:
            if cn.strip() and ci.strip():
                if add_consumable(cn.strip(), ci.strip(), lab, float(qty), unit, cat, cond, float(ms)):
                    st.toast(f"Consumable '{cn}' registered.")
                    st.rerun()
                else:
                    st.error(f"Consumable ID '{ci}' already exists.")
            else:
                st.error("Please enter consumable name and ID.")

    with tab_edit:
        st.subheader("Edit Existing Consumable")
        all_cn = get_all_consumables()
        if not all_cn:
            st.info("No consumables registered yet.")
        else:
            l2i = {f"{r['consumable_id']} — {r['consumable_name']}": r["consumable_id"] for r in all_cn}
            ch = st.selectbox("Select consumable to edit", list(l2i.keys()), key="cn_edit_select")
            sid = l2i[ch]
            cur = get_consumable_by_id(sid)
            with st.form("edit_cn_form"):
                nn = st.text_input("Consumable Name", value=cur["consumable_name"])
                ni = st.text_input("Consumable ID", value=cur["consumable_id"])
                li = LABS.index(cur["laboratory"]) if cur["laboratory"] in LABS else 0
                nl = st.selectbox("Laboratory", LABS, index=li, key="cn_edit_lab")
                cati = CONSUMABLE_CATEGORIES.index(cur["category"]) if cur["category"] in CONSUMABLE_CATEGORIES else 0
                ncat = st.selectbox("Category", CONSUMABLE_CATEGORIES, index=cati)
                colq, colu = st.columns([2, 1])
                with colq:
                    nq = st.number_input("Quantity", min_value=0.0, step=1.0, format="%.2f", value=float(cur["quantity"]))
                with colu:
                    ui = CONSUMABLE_UNITS.index(cur["unit"]) if cur["unit"] in CONSUMABLE_UNITS else 0
                    nu = st.selectbox("Unit", CONSUMABLE_UNITS, index=ui)
                cm = cur["min_stock"] if cur["min_stock"] is not None else 10.0
                nm = st.number_input("Minimum Stock Threshold", min_value=0.0, step=1.0, format="%.2f", value=float(cm))
                ci2 = CONSUMABLE_CONDITIONS.index(cur["condition"]) if cur["condition"] in CONSUMABLE_CONDITIONS else 0
                nc = st.selectbox("Condition", CONSUMABLE_CONDITIONS, index=ci2)
                upd = st.form_submit_button("💾 Update Consumable")
            if upd:
                if not nn.strip() or not ni.strip():
                    st.error("Name and ID are required.")
                elif update_consumable(sid, nn.strip(), ni.strip(), nl, float(nq), nu, ncat, nc, float(nm)):
                    st.toast(f"Consumable '{ni}' updated.")
                    st.rerun()
                else:
                    st.error(f"Could not update — ID '{ni}' is already used.")

    with tab_delete:
        st.subheader("Delete Consumable")
        all_cn = get_all_consumables()
        if not all_cn:
            st.info("No consumables registered yet.")
        else:
            l2i = {f"{r['consumable_id']} — {r['consumable_name']} ({r['laboratory']})": r["consumable_id"] for r in all_cn}
            ch = st.selectbox("Select consumable to delete", list(l2i.keys()), key="cn_del_select")
            sid = l2i[ch]
            st.warning(f"You are about to delete **{sid}**. This cannot be undone.")
            conf = st.checkbox("I confirm I want to delete this consumable", key="cn_del_confirm")
            if not can("consumable.delete"):
                st.info("🔒 Your role cannot delete records.")
            if st.button("🗑️ Delete Consumable", type="primary", disabled=(not conf) or (not can("consumable.delete")), key="cn_del_btn"):
                if delete_consumable(sid):
                    st.toast(f"Deleted '{sid}'.")
                    st.rerun()
                else:
                    st.error(f"Could not delete '{sid}'.")

    with tab_inventory:
        st.subheader("📋 Consumables Inventory")
        kw = st.text_input("🔍 Search by name, ID, or category", placeholder="e.g. Gloves or GLV-001", key="cn_search")
        if kw.strip():
            rows = search_consumables(kw.strip())
            st.caption(f"Showing {len(rows)} result(s) for '{kw}'" if rows else f"No consumable matched '{kw}'.")
        else:
            rows = get_all_consumables()
            st.caption(f"Showing all consumables ({len(rows)} item(s))")
        if rows:
            st.dataframe([{"ID": r["id"], "Name": r["consumable_name"], "Consumable ID": r["consumable_id"],
                           "Laboratory": r["laboratory"], "Category": r["category"],
                           "Quantity": f"{r['quantity']} {r['unit']}",
                           "Min Stock": f"{(r['min_stock'] if r['min_stock'] is not None else 10.0)} {r['unit']}",
                           "Condition": r["condition"]} for r in rows],
                         use_container_width=True, hide_index=True)
        else:
            st.info("No consumables registered yet.")

    with tab_stock:
        st.subheader("📦 Consumable Stock Movement")
        all_cn = get_all_consumables()
        if not all_cn:
            st.info("No consumables registered yet.")
        else:
            l2i = {f"{r['consumable_id']} — {r['consumable_name']}": r["consumable_id"] for r in all_cn}
            ch = st.selectbox("Select consumable", list(l2i.keys()), key="cn_stock_select")
            sid = l2i[ch]
            cur = get_consumable_by_id(sid)
            ms = cur["min_stock"] if cur["min_stock"] is not None else 10.0
            s1, s2, s3, s4 = st.columns(4)
            s1.metric("Current Stock", f"{cur['quantity']} {cur['unit']}")
            s2.metric("Minimum Stock", f"{ms} {cur['unit']}")
            s3.metric("Condition", cur["condition"])
            if cur["quantity"] <= 0:
                status = "🔴 Out of Stock"
            elif cur["quantity"] <= ms:
                status = "🟡 Low Stock"
            else:
                status = "🟢 OK"
            s4.metric("Status", status)
            st.divider()
            cin, cout = st.columns(2)
            with cin:
                st.markdown("### ➕ Stock IN")
                with st.form("cn_stock_in_form", clear_on_submit=True):
                    iq = st.number_input("Quantity to add", min_value=0.01, step=1.0, format="%.2f", key="cn_in_qty")
                    ir = st.text_input("Reason", placeholder="e.g. New delivery", key="cn_in_reason")
                    ib = st.text_input("Performed by", key="cn_in_by")
                    ibt = st.form_submit_button("➕ Add to Stock", type="primary")
                if ibt:
                    ok, msg = add_consumable_stock_movement(sid, "IN", float(iq), ir or "Restock", ib or "Unknown")
                    if ok:
                        st.toast(msg)
                        st.rerun()
                    else:
                        st.error(msg)
            with cout:
                st.markdown("### ➖ Stock OUT")
                with st.form("cn_stock_out_form", clear_on_submit=True):
                    oq = st.number_input("Quantity to remove", min_value=0.01, step=1.0, format="%.2f", key="cn_out_qty")
                    orr = st.text_input("Reason", placeholder="e.g. Used in experiment", key="cn_out_reason")
                    ob = st.text_input("Performed by", key="cn_out_by")
                    obt = st.form_submit_button("➖ Remove from Stock")
                if obt:
                    ok, msg = add_consumable_stock_movement(sid, "OUT", float(oq), orr or "Usage", ob or "Unknown")
                    if ok:
                        st.toast(msg)
                        st.rerun()
                    else:
                        st.error(msg)
            st.divider()
            st.markdown("### 📜 Transaction History")
            txs = get_consumable_stock_transactions(sid, limit=50)
            if txs:
                st.dataframe([{"Date": t["timestamp"],
                               "Type": "IN ➕" if t["transaction_type"] == "IN" else "OUT ➖",
                               "Quantity": f"{t['quantity']} {t['unit']}",
                               "Reason": t["reason"] or "", "By": t["performed_by"] or ""} for t in txs],
                             use_container_width=True, hide_index=True)
            else:
                st.info("No transactions yet for this consumable.")

# ============================================================
# LABORATORY ACTIVITIES
# ============================================================
elif menu == "Laboratory Activities":
    st.header("🧪 Laboratory Activities Management")
    st.caption("Log experiments, track researchers, and record usage.")
    _eq = [f"{r['equipment_id']} — {r['equipment_name']}" for r in get_all_equipment()]
    _ch = [f"{r['chemical_id']} — {r['chemical_name']}" for r in get_all_chemicals()]
    _cn = [f"{r['consumable_id']} — {r['consumable_name']}" for r in get_all_consumables()]
    tab_log, tab_list, tab_manage, tab_usage = st.tabs(
        ["📝 Log Activity", "📋 Activity List", "✏️ Manage", "📦 Record Usage"]
    )

    with tab_log:
        st.subheader("Log New Activity")
        with st.form("activity_form", clear_on_submit=True):
            at = st.text_input("Activity Title", placeholder="e.g. PCR Amplification")
            ac = st.text_input("Activity Code", placeholder="e.g. ACT-001")
            ad = st.date_input("Date", value=date.today())
            rn = st.text_input("Researcher", placeholder="e.g. Abebe K.")
            lab = st.selectbox("Laboratory", LABS, key="act_lab")
            desc = st.text_area("Description", placeholder="What was done?")
            chu = st.multiselect("Chemicals Used (optional)", _ch)
            cnu = st.multiselect("Consumables Used (optional)", _cn)
            equ = st.multiselect("Equipment Used (optional)", _eq)
            stat = st.selectbox("Status", ACTIVITY_STATUSES)
            sub = st.form_submit_button("💾 Log Activity")
        if sub:
            if at.strip() and ac.strip() and rn.strip():
                ok = add_activity(at.strip(), ac.strip(), ad.isoformat(), rn.strip(), lab,
                                  desc.strip(), ", ".join(chu), ", ".join(cnu),
                                  ", ".join(equ), stat)
                if ok:
                    st.toast(f"✅ Activity '{at}' logged.")
                    st.rerun()
                else:
                    st.error(f"Activity code '{ac}' already exists.")
            else:
                st.error("Title, code, and researcher are required.")

    with tab_list:
        st.subheader("📋 Activity History")
        kw = st.text_input("🔍 Search activities", placeholder="title, code, researcher, or laboratory", key="act_search")
        if kw.strip():
            rows = search_activities(kw.strip())
            st.caption(f"Showing {len(rows)} result(s) for '{kw}'" if rows else f"No activity matched '{kw}'.")
        else:
            rows = get_all_activities()
            st.caption(f"Showing all activities ({len(rows)} item(s))")
        if rows:
            st.dataframe([{"Date": r["activity_date"], "Code": r["activity_code"], "Title": r["activity_title"],
                           "Researcher": r["researcher"], "Lab": r["laboratory"], "Status": r["status"],
                           "Chemicals": r["chemicals_used"] or "", "Consumables": r["consumables_used"] or "",
                           "Equipment": r["equipment_used"] or ""} for r in rows],
                         use_container_width=True, hide_index=True)
        else:
            st.info("No activities logged yet.")

    with tab_manage:
        st.subheader("Edit or Delete Activities")
        all_acts = get_all_activities()
        if not all_acts:
            st.info("No activities logged yet.")
        else:
            l2c = {f"{r['activity_code']} — {r['activity_title']} ({r['activity_date']})": r["activity_code"] for r in all_acts}
            ch = st.selectbox("Select activity", list(l2c.keys()), key="act_manage_select")
            code = l2c[ch]
            cur = get_activity_by_code(code)
            st.markdown("### ✏️ Edit")
            with st.form("edit_activity_form"):
                nt = st.text_input("Title", value=cur["activity_title"])
                nc = st.text_input("Code", value=cur["activity_code"])
                try:
                    cd = date.fromisoformat(cur["activity_date"])
                except Exception:
                    cd = date.today()
                nd = st.date_input("Date", value=cd)
                nr = st.text_input("Researcher", value=cur["researcher"])
                li = LABS.index(cur["laboratory"]) if cur["laboratory"] in LABS else 0
                nl = st.selectbox("Laboratory", LABS, index=li, key="act_edit_lab")
                nd2 = st.text_area("Description", value=cur["description"] or "")
                cc = [c.strip() for c in (cur["chemicals_used"] or "").split(",") if c.strip()]
                cco = [c.strip() for c in (cur["consumables_used"] or "").split(",") if c.strip()]
                ce = [e.strip() for e in (cur["equipment_used"] or "").split(",") if e.strip()]
                nchu = st.multiselect("Chemicals Used", _ch, default=[c for c in cc if c in _ch])
                ncnu = st.multiselect("Consumables Used", _cn, default=[c for c in cco if c in _cn])
                nequ = st.multiselect("Equipment Used", _eq, default=[e for e in ce if e in _eq])
                si = ACTIVITY_STATUSES.index(cur["status"]) if cur["status"] in ACTIVITY_STATUSES else 0
                nstat = st.selectbox("Status", ACTIVITY_STATUSES, index=si)
                upd = st.form_submit_button("💾 Update Activity")
            if upd:
                if not nt.strip() or not nc.strip() or not nr.strip():
                    st.error("Title, code, and researcher are required.")
                else:
                    ok = update_activity(code, nt.strip(), nc.strip(), nd.isoformat(),
                                         nr.strip(), nl, nd2.strip(), ", ".join(nchu),
                                         ", ".join(ncnu), ", ".join(nequ), nstat)
                    if ok:
                        st.toast(f"Activity '{nc}' updated.")
                        st.rerun()
                    else:
                        st.error(f"Could not update — code '{nc}' may already be used.")
            st.divider()
            st.markdown("### 🗑️ Delete")
            st.warning(f"You are about to delete **{code}**. This cannot be undone.")
            conf = st.checkbox("I confirm I want to delete this activity", key="act_del_confirm")
            if not can("activity.delete"):
                st.info("🔒 Your role cannot delete records.")
            if st.button("🗑️ Delete Activity", type="primary", disabled=(not conf) or (not can("activity.delete")), key="act_del_btn"):
                if delete_activity(code):
                    st.toast(f"Deleted '{code}'.")
                    st.rerun()
                else:
                    st.error(f"Could not delete '{code}'.")

    with tab_usage:
        st.subheader("📦 Record Chemical / Consumable Usage")
        st.caption("Deducts stock and logs a Stock OUT with the activity code in the reason.")
        all_acts = get_all_activities()
        if not all_acts:
            st.info("Log an activity first, then come back to record usage.")
        else:
            al = {f"{r['activity_code']} — {r['activity_title']}": (r["activity_code"], r["researcher"]) for r in all_acts}
            ch = st.selectbox("Activity", list(al.keys()), key="usage_act_select")
            ac, ar = al[ch]
            st.info(f"Recording usage for **{ac}** (researcher: {ar})")
            ct, ci_, cq = st.columns([1, 2, 1])
            with ct:
                it = st.selectbox("Item type", ["Chemical", "Consumable"], key="usage_type")
            with ci_:
                if it == "Chemical":
                    im = {f"{r['chemical_id']} — {r['chemical_name']}": r["chemical_id"] for r in get_all_chemicals()}
                else:
                    im = {f"{r['consumable_id']} — {r['consumable_name']}": r["consumable_id"] for r in get_all_consumables()}
                if not im:
                    st.warning(f"No {it.lower()}s registered.")
                    iid = None
                else:
                    chi = st.selectbox("Item", list(im.keys()), key=f"usage_item_{it}")
                    iid = im[chi]
            with cq:
                qty = st.number_input("Quantity", min_value=0.01, step=0.5, format="%.2f", key="usage_qty")
            rd = f"Used in activity {ac}"
            rs = st.text_input("Reason (optional)", value=rd, key="usage_reason")
            if st.button("📦 Record Usage (Stock OUT)", type="primary", disabled=iid is None, key="usage_btn"):
                if it == "Chemical":
                    ok, msg = add_stock_movement(iid, "OUT", float(qty), rs or rd, ar or "Unknown")
                else:
                    ok, msg = add_consumable_stock_movement(iid, "OUT", float(qty), rs or rd, ar or "Unknown")
                if ok:
                    st.toast(msg)
                    st.rerun()
                else:
                    st.error(msg)

# ============================================================
# REPORTS
# ============================================================
elif menu == "User Management":
    password_reset_admin_panel()

    st.header("👥 User Management")
    st.caption("Create, manage, and remove WULMS user accounts.")

    tab_u_list, tab_u_add, tab_u_pw, tab_u_del, tab_u_perm = st.tabs(
        ["👥 Users", "➕ Add User", "🔑 Change Password", "🗑️ Delete User", "🔐 Permissions"]
    )

    with tab_u_list:
        _users = get_all_users()
        if _users:
            st.dataframe(
                [{"ID": u["id"], "Username": u["username"],
                  "Full Name": u["fullname"] or "", "Role": u["role"],
                  "Created": u["created_at"]} for u in _users],
                use_container_width=True, hide_index=True,
            )
        else:
            st.info("No users yet.")

    with tab_u_add:
        st.subheader("Add New User")
        with st.form("add_user_form", clear_on_submit=True):
            _nu = st.text_input("Username")
            _nf = st.text_input("Full Name")
            _npw = st.text_input("Password", type="password")
            _nr = st.selectbox("Role", get_roles())
            _sub = st.form_submit_button("Create User", type="primary")
        if _sub:
            if _nu.strip() and _npw.strip():
                if create_user(_nu.strip(), _npw, _nr, _nf.strip()):
                    st.toast(f"✅ User '{_nu}' created with role **{_nr}**.")
                    st.rerun()
                else:
                    st.error(f"Username '{_nu}' already exists.")
            else:
                st.error("Username and password are required.")

    with tab_u_pw:
        st.subheader("Change Password")
        _users2 = get_all_users()
        if not _users2:
            st.info("No users yet.")
        else:
            _opts = [u["username"] for u in _users2]
            _tu = st.selectbox("User", _opts, key="pw_user")
            _npw2 = st.text_input("New password", type="password", key="pw_new")
            if st.button("Update Password", key="pw_btn", type="primary"):
                if _npw2.strip():
                    if update_password(_tu, _npw2):
                        st.toast(f"✅ Password updated for '{_tu}'.")
                        st.rerun()
                    else:
                        st.error("Could not update password.")
                else:
                    st.error("Enter a new password.")

    with tab_u_del:
        st.subheader("Delete User")
        _users3 = get_all_users()
        _deletable = [u for u in _users3 if u["username"] != st.session_state.username]
        if not _deletable:
            st.info("No other users to delete.")
        else:
            _du = st.selectbox("User to delete",
                               [u["username"] for u in _deletable],
                               key="del_user")
            _target_role = next((u["role"] for u in _users3 if u["username"] == _du), None)
            _admin_count = sum(1 for u in _users3 if u["role"] == "Admin")
            if _target_role == "Admin" and _admin_count <= 1:
                st.error("⚠️ Cannot delete the last remaining Admin user.")
            else:
                st.warning(f"Delete user **{_du}**? This cannot be undone.")
                _conf = st.checkbox("I confirm", key="del_user_conf")
                if st.button("🗑️ Delete User", type="primary",
                             disabled=not _conf, key="del_user_btn"):
                    if delete_user(_du):
                        st.toast(f"Deleted user '{_du}'.")
                        st.rerun()
                    else:
                        st.error("Could not delete user.")


    with tab_u_perm:
        st.subheader("🔐 Role Permission Matrix")
        st.caption("✓ = allowed, ✗ = not allowed. Changes take effect on next login.")

        _roles = get_roles()
        _rows = []
        for _perm in ALL_PERMISSIONS:
            _row = {"Permission": _perm}
            for _r in _roles:
                _row[_r] = "✓" if has_permission(_r, _perm) else "✗"
            _rows.append(_row)
        st.dataframe(_rows, use_container_width=True, hide_index=True)


elif menu == "Samples Management":
    sample_management_page()

elif menu == "Test Management":
    test_management_page()

elif menu == "Booking Management":
    booking_management_page()

elif menu == "Reports":
    st.header("📊 Laboratory Reports")
    st.caption("Summaries, charts, and CSV exports from all modules.")
    tab_overview, tab_stock, tab_activities, tab_export = st.tabs(
        ["📊 Overview", "📋 Stock Report", "🧪 Activities", "📥 Export"]
    )

    with tab_overview:
        st.subheader("Summary")
        all_eq = get_all_equipment()
        all_ch = get_all_chemicals()
        all_cn = get_all_consumables()
        all_act = get_all_activities()
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Equipment Items", len(all_eq))
        c2.metric("Chemicals", len(all_ch))
        c3.metric("Consumables", len(all_cn))
        c4.metric("Activities", len(all_act))
        st.divider()
        st.subheader("🧪 Equipment by Laboratory")
        d = {}
        for r in all_eq:
            d[r["laboratory"]] = d.get(r["laboratory"], 0) + 1
        if d:
            st.bar_chart(d)
        st.subheader("⚗️ Chemicals by Laboratory")
        d = {}
        for r in all_ch:
            d[r["laboratory"]] = d.get(r["laboratory"], 0) + 1
        if d:
            st.bar_chart(d)
        st.subheader("☢️ Chemicals by Hazard Level")
        d = {}
        for r in all_ch:
            d[r["hazard_level"]] = d.get(r["hazard_level"], 0) + 1
        if d:
            st.bar_chart(d)
        st.subheader("🧤 Consumables by Category")
        d = {}
        for r in all_cn:
            d[r["category"]] = d.get(r["category"], 0) + 1
        if d:
            st.bar_chart(d)

    with tab_stock:
        st.subheader("📋 Chemical Stock Report")
        all_ch = get_all_chemicals()
        if all_ch:
            def chs(r):
                q = float(r["quantity"])
                ms = float(r["min_stock"]) if r["min_stock"] is not None else 5.0
                if r["condition"] == "Expired":
                    return "Expired"
                if q <= 0:
                    return "Out of Stock"
                if q <= ms:
                    return "Low Stock"
                return "OK"
            st.dataframe([{"Name": r["chemical_name"], "ID": r["chemical_id"], "Lab": r["laboratory"],
                           "Stock": f"{r['quantity']} {r['unit']}",
                           "Min": f"{(r['min_stock'] if r['min_stock'] is not None else 5.0)} {r['unit']}",
                           "Status": chs(r), "Hazard": r["hazard_level"]} for r in all_ch],
                         use_container_width=True, hide_index=True)
        else:
            st.info("No chemicals registered yet.")
        st.divider()
        st.subheader("🧤 Consumable Stock Report")
        all_cn = get_all_consumables()
        if all_cn:
            def cns(r):
                q = float(r["quantity"])
                ms = float(r["min_stock"]) if r["min_stock"] is not None else 10.0
                if q <= 0:
                    return "Out of Stock"
                if q <= ms:
                    return "Low Stock"
                return "OK"
            st.dataframe([{"Name": r["consumable_name"], "ID": r["consumable_id"], "Lab": r["laboratory"],
                           "Category": r["category"], "Stock": f"{r['quantity']} {r['unit']}",
                           "Min": f"{(r['min_stock'] if r['min_stock'] is not None else 10.0)} {r['unit']}",
                           "Status": cns(r)} for r in all_cn],
                         use_container_width=True, hide_index=True)
        else:
            st.info("No consumables registered yet.")

    with tab_activities:
        st.subheader("🧪 Activities Summary")
        all_act = get_all_activities()
        if all_act:
            st.markdown("**Activities by Status**")
            d = {}
            for r in all_act:
                d[r["status"]] = d.get(r["status"], 0) + 1
            st.bar_chart(d)
            st.markdown("**Activities by Researcher**")
            d = {}
            for r in all_act:
                d[r["researcher"]] = d.get(r["researcher"], 0) + 1
            st.bar_chart(d)
            st.markdown("**All Activities**")
            st.dataframe([{"Date": r["activity_date"], "Code": r["activity_code"], "Title": r["activity_title"],
                           "Researcher": r["researcher"], "Lab": r["laboratory"], "Status": r["status"]} for r in all_act],
                         use_container_width=True, hide_index=True)
        else:
            st.info("No activities logged yet.")

    with tab_export:
        st.subheader("📥 Export Data as CSV")
        def rows_to_csv(rows, columns):
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=columns, restval="", extrasaction="ignore")
            writer.writeheader()
            for row in rows:
                writer.writerow(row)
            return output.getvalue()
        all_eq = get_all_equipment()
        if all_eq:
            st.download_button("⬇️ Download Equipment CSV",
                data=rows_to_csv(all_eq, ["equipment_id", "equipment_name", "laboratory", "quantity", "condition"]),
                file_name="equipment.csv", mime="text/csv", key="dl_equipment")
        all_ch = get_all_chemicals()
        if all_ch:
            st.download_button("⬇️ Download Chemicals CSV",
                data=rows_to_csv(all_ch, ["chemical_id", "chemical_name", "laboratory", "quantity", "unit",
                                          "hazard_level", "condition", "min_stock"]),
                file_name="chemicals.csv", mime="text/csv", key="dl_chemicals")
        all_cn = get_all_consumables()
        if all_cn:
            st.download_button("⬇️ Download Consumables CSV",
                data=rows_to_csv(all_cn, ["consumable_id", "consumable_name", "laboratory", "quantity", "unit",
                                          "category", "condition", "min_stock"]),
                file_name="consumables.csv", mime="text/csv", key="dl_consumables")
        all_tx = get_stock_transactions(limit=10000)
        if all_tx:
            st.download_button("⬇️ Download Chemical Stock History CSV",
                data=rows_to_csv(all_tx, ["timestamp", "chemical_id", "transaction_type", "quantity",
                                          "unit", "reason", "performed_by"]),
                file_name="chemical_stock_history.csv", mime="text/csv", key="dl_chem_tx")
        all_cntx = get_consumable_stock_transactions(limit=10000)
        if all_cntx:
            st.download_button("⬇️ Download Consumable Stock History CSV",
                data=rows_to_csv(all_cntx, ["timestamp", "consumable_id", "transaction_type", "quantity",
                                            "unit", "reason", "performed_by"]),
                file_name="consumable_stock_history.csv", mime="text/csv", key="dl_cons_tx")
        all_act = get_all_activities()
        if all_act:
            st.download_button("⬇️ Download Activities CSV",
                data=rows_to_csv(all_act, ["activity_date", "activity_code", "activity_title", "researcher",
                                           "laboratory", "description", "chemicals_used", "consumables_used",
                                           "equipment_used", "status"]),
                file_name="activities.csv", mime="text/csv", key="dl_activities")

        # ---- PDF Reports ----
        st.divider()
        st.subheader("Download PDF Reports")

        try:
            from pdf_report import (
                generate_full_report,
                generate_stock_report,
                generate_activity_report,
            )
            _pdf_ok = True
        except ImportError as _e:
            _pdf_ok = False
            _pdf_err = str(_e)

        if not _pdf_ok:
            st.error("PDF module not available: " + _pdf_err)
            st.info("Run: pip install reportlab")
        else:
            pc1, pc2, pc3 = st.columns(3)
            with pc1:
                try:
                    _b = generate_full_report()
                    st.download_button(
                        "Full Inventory PDF",
                        data=_b,
                        file_name="wulms_full_inventory.pdf",
                        mime="application/pdf",
                        key="dl_pdf_full",
                        use_container_width=True,
                    )
                except Exception as _e:
                    st.error("Inventory PDF failed: " + str(_e))
            with pc2:
                try:
                    _b = generate_stock_report()
                    st.download_button(
                        "Stock Status PDF",
                        data=_b,
                        file_name="wulms_stock_status.pdf",
                        mime="application/pdf",
                        key="dl_pdf_stock",
                        use_container_width=True,
                    )
                except Exception as _e:
                    st.error("Stock PDF failed: " + str(_e))
            with pc3:
                try:
                    _b = generate_activity_report()
                    st.download_button(
                        "Activities PDF",
                        data=_b,
                        file_name="wulms_activities.pdf",
                        mime="application/pdf",
                        key="dl_pdf_activities",
                        use_container_width=True,
                    )
                except Exception as _e:
                    st.error("Activities PDF failed: " + str(_e))

        # ---- Database Backup ----
        st.divider()
        st.subheader("Database Backup")
        if can("user.manage"):
            st.caption("Download a ZIP containing laboratory.db and auth.db")
            try:
                _bbuf = io.BytesIO()
                with zipfile.ZipFile(_bbuf, "w", zipfile.ZIP_DEFLATED) as _zf:
                    if os.path.exists("data/laboratory.db"):
                        _zf.write("data/laboratory.db", arcname="laboratory.db")
                    if os.path.exists("data/auth.db"):
                        _zf.write("data/auth.db", arcname="auth.db")
                st.download_button(
                    "Download Backup (ZIP)",
                    data=_bbuf.getvalue(),
                    file_name=f"wulms_backup_{date.today().isoformat()}.zip",
                    mime="application/zip",
                    key="dl_backup",
                )
            except Exception as _e:
                st.error(f"Backup failed: {_e}")
        else:
            st.info("Only Admin can download database backups.")
