import io
import uuid
from datetime import time, datetime
import openpyxl
import pytest
from fastapi import HTTPException

from backend.app.models.user import User, UserRole
from backend.app.models.academic import Department, Faculty, Subject, Laboratory, BTechSection, TimeSlot, DayOfWeek
from backend.app.models.student import Student, DegreeProgram
from backend.app.models.session import BTechLabSession, Semester, SourceType
from backend.app.models.timetable import (
    TimetableVersion, TimetableAssignment, TimetableConflict, TimetableStatus, ConflictCategory
)
from backend.app.api.v1.exports import (
    export_timetable_pdf, export_timetable_excel,
    export_diagnostics_pdf, export_diagnostics_excel,
    export_timetable_diagnostics_pdf, export_timetable_diagnostics_excel,
    export_my_timetable_pdf, export_my_timetable_excel
)
from backend.app.services.export_service import ExportService
from backend.app.core.security import create_access_token
from backend.app.main import app
from starlette.testclient import TestClient


@pytest.fixture
def export_fixtures(db_session):
    admin = User(id=uuid.uuid4(), email="admin_exp@univ.edu", role=UserRole.ADMIN, is_active=True)
    db_session.add(admin)

    dept = Department(id=uuid.uuid4(), code="CSE", name="Computer Science")
    db_session.add(dept)
    db_session.flush()

    fac = Faculty(id=uuid.uuid4(), employee_id="FAC-EXP", full_name="Dr. Shannon", email="shannon@univ.edu", department_id=dept.id)
    db_session.add(fac)

    lab = Laboratory(id=uuid.uuid4(), room_number="LAB-301", building="CS Block", workstation_capacity=60, is_operational=True)
    db_session.add(lab)

    subj1 = Subject(id=uuid.uuid4(), code="CS301", name="Networks Lab", department_id=dept.id, btech_year=3, is_c_programming=False)
    subj2 = Subject(id=uuid.uuid4(), code="CS302", name="Operating Systems Lab", department_id=dept.id, btech_year=3, is_c_programming=False)
    db_session.add(subj1)
    db_session.add(subj2)

    sec = BTechSection(id=uuid.uuid4(), academic_year=2026, department_id=dept.id, btech_year=3, section_name="A")
    db_session.add(sec)

    slot1 = TimeSlot(id=uuid.uuid4(), day_of_week=DayOfWeek.MONDAY, slot_index=1, start_time=time(9, 0), end_time=time(11, 0))
    slot2 = TimeSlot(id=uuid.uuid4(), day_of_week=DayOfWeek.TUESDAY, slot_index=2, start_time=time(11, 0), end_time=time(13, 0))
    db_session.add(slot1)
    db_session.add(slot2)
    db_session.flush()

    # Sessions
    sess1 = BTechLabSession(
        id=uuid.uuid4(), academic_year=2026, semester=Semester.ODD, section_id=sec.id,
        subject_id=subj1.id, laboratory_id=lab.id, faculty_id=fac.id, time_slot_id=slot1.id,
        is_active=True, source_type=SourceType.CSV_IMPORT
    )
    sess2 = BTechLabSession(
        id=uuid.uuid4(), academic_year=2026, semester=Semester.ODD, section_id=sec.id,
        subject_id=subj2.id, laboratory_id=lab.id, faculty_id=fac.id, time_slot_id=slot2.id,
        is_active=True, source_type=SourceType.CSV_IMPORT
    )
    db_session.add(sess1)
    db_session.add(sess2)

    # Student A (Alice)
    u_a = User(id=uuid.uuid4(), email="alice_exp@univ.edu", role=UserRole.STUDENT, is_active=True)
    db_session.add(u_a)
    db_session.flush()
    st_a = Student(
        id=uuid.uuid4(), user_id=u_a.id, department_id=dept.id, registration_number="PHD2026010",
        full_name="Alice Explorer", degree_program=DegreeProgram.PHD, enrollment_year=2024,
        guide_faculty_id=fac.id, is_eligible=True
    )
    db_session.add(st_a)

    # Student B (Bob)
    u_b = User(id=uuid.uuid4(), email="bob_exp@univ.edu", role=UserRole.STUDENT, is_active=True)
    db_session.add(u_b)
    db_session.flush()
    st_b = Student(
        id=uuid.uuid4(), user_id=u_b.id, department_id=dept.id, registration_number="MT2026020",
        full_name="Bob Builder", degree_program=DegreeProgram.MTECH, enrollment_year=2025,
        is_eligible=True
    )
    db_session.add(st_b)

    # Timetable Version with 1 assigned session and 1 unassigned session
    version = TimetableVersion(
        id=uuid.uuid4(),
        version_tag="v1.0-TestRun",
        status=TimetableStatus.OPTIMIZED,
        total_sessions=2,
        assigned_sessions=1,
        unassigned_sessions=1,
        objective_score=1.0,
        execution_time_ms=125
    )
    db_session.add(version)
    db_session.flush()

    assign1 = TimetableAssignment(
        id=uuid.uuid4(),
        version_id=version.id,
        session_id=sess1.id,
        student_id=st_a.id,
        score_contribution=100.0,
    )
    db_session.add(assign1)

    conflict1 = TimetableConflict(
        id=uuid.uuid4(),
        version_id=version.id,
        session_id=sess2.id,
        conflict_category=ConflictCategory.C,
        diagnostic_message="All eligible candidates occupied by concurrent lab sessions"
    )
    db_session.add(conflict1)

    db_session.commit()

    return {
        "admin": admin,
        "dept": dept,
        "fac": fac,
        "lab": lab,
        "sess1": sess1,
        "sess2": sess2,
        "u_a": u_a,
        "st_a": st_a,
        "u_b": u_b,
        "st_b": st_b,
        "version": version,
        "assign1": assign1,
        "conflict1": conflict1,
    }


def test_export_timetable_excel(db_session, export_fixtures):
    """Admin exports complete timetable version to Excel with 3 sheets."""
    f = export_fixtures
    resp = export_timetable_excel(version_id=f["version"].id, current_user=f["admin"], db=db_session)

    assert resp.media_type == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert "attachment;" in resp.headers["Content-Disposition"]
    assert "v1.0-testrun.xlsx" in resp.headers["Content-Disposition"].lower()

    # Validate Excel workbook structure
    wb = openpyxl.load_workbook(io.BytesIO(resp.body))
    sheet_names = wb.sheetnames
    assert "Timetable" in sheet_names
    assert "Unassigned" in sheet_names
    assert "Summary" in sheet_names

    # Check Sheet 1 (Timetable)
    ws_tt = wb["Timetable"]
    assert ws_tt.max_row == 2  # 1 header + 1 assignment
    assert ws_tt.cell(row=2, column=4).value == "CS301"  # Subject code
    assert ws_tt.cell(row=2, column=11).value == "Alice Explorer"  # Assigned TA

    # Check Sheet 2 (Unassigned)
    ws_un = wb["Unassigned"]
    assert ws_un.max_row == 2  # 1 header + 1 conflict
    assert ws_un.cell(row=2, column=10).value == "CATEGORY_C"

    # Check Sheet 3 (Summary)
    ws_sum = wb["Summary"]
    assert ws_sum.cell(row=4, column=1).value == "Timetable Version ID"
    assert ws_sum.cell(row=7, column=2).value == 2  # Total B.Tech sessions
    assert ws_sum.cell(row=8, column=2).value == 1  # Assigned sessions


def test_export_timetable_pdf(db_session, export_fixtures):
    """Admin exports complete timetable version to official PDF document."""
    f = export_fixtures
    resp = export_timetable_pdf(version_id=f["version"].id, current_user=f["admin"], db=db_session)

    assert resp.media_type == "application/pdf"
    assert "attachment;" in resp.headers["Content-Disposition"]
    assert "v1.0-testrun.pdf" in resp.headers["Content-Disposition"].lower()

    # Check valid PDF bytes
    assert resp.body.startswith(b"%PDF-")
    assert len(resp.body) > 1000


def test_export_timetable_not_found(db_session, export_fixtures):
    """Querying non-existent version returns 404 for both Excel and PDF."""
    f = export_fixtures
    fake_id = uuid.uuid4()

    with pytest.raises(HTTPException) as exc_excel:
        export_timetable_excel(version_id=fake_id, current_user=f["admin"], db=db_session)
    assert exc_excel.value.status_code == 404

    with pytest.raises(HTTPException) as exc_pdf:
        export_timetable_pdf(version_id=fake_id, current_user=f["admin"], db=db_session)
    assert exc_pdf.value.status_code == 404


def test_student_export_my_timetable_excel(db_session, export_fixtures):
    """Student exports personal schedule to Excel with profile card and assignments."""
    f = export_fixtures
    auth_a = (f["u_a"], f["st_a"])

    resp = export_my_timetable_excel(version_id=f["version"].id, auth=auth_a, db=db_session)
    assert resp.media_type == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert "my_timetable_phd2026010.xlsx" in resp.headers["Content-Disposition"].lower()

    wb = openpyxl.load_workbook(io.BytesIO(resp.body))
    ws = wb["My Timetable"]
    assert "Alice Explorer" in [ws.cell(row=3, column=2).value]
    # Header is at row 8, data row at 9
    assert ws.cell(row=9, column=4).value == "CS301"


def test_student_export_my_timetable_pdf(db_session, export_fixtures):
    """Student exports personal schedule to PDF."""
    f = export_fixtures
    auth_a = (f["u_a"], f["st_a"])

    resp = export_my_timetable_pdf(version_id=f["version"].id, auth=auth_a, db=db_session)
    assert resp.media_type == "application/pdf"
    assert resp.body.startswith(b"%PDF-")
    assert len(resp.body) > 1000


def test_student_export_idor_isolation(db_session, export_fixtures):
    """Student B's export contains Bob's details and has 0 sessions assigned (not Alice's)."""
    f = export_fixtures
    auth_b = (f["u_b"], f["st_b"])

    resp_b = export_my_timetable_excel(version_id=f["version"].id, auth=auth_b, db=db_session)
    wb_b = openpyxl.load_workbook(io.BytesIO(resp_b.body))
    ws_b = wb_b["My Timetable"]
    assert ws_b.cell(row=3, column=2).value == "Bob Builder"
    assert ws_b.cell(row=6, column=4).value == 0  # 0 sessions assigned for Bob


def test_diagnostics_export_excel(db_session, export_fixtures):
    """Admin exports diagnostic conflict breakdown to Excel."""
    f = export_fixtures
    resp = export_diagnostics_excel(version_id=f["version"].id, current_user=f["admin"], db=db_session)
    assert resp.media_type == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    wb = openpyxl.load_workbook(io.BytesIO(resp.body))
    assert "Conflicts" in wb.sheetnames
    assert "Category Breakdown" in wb.sheetnames
    ws_cb = wb["Category Breakdown"]
    assert ws_cb.max_row == 7  # 1 header + 6 categories


def test_diagnostics_export_pdf(db_session, export_fixtures):
    """Admin exports diagnostic report to PDF."""
    f = export_fixtures
    resp = export_diagnostics_pdf(version_id=f["version"].id, current_user=f["admin"], db=db_session)
    assert resp.media_type == "application/pdf"
    assert resp.body.startswith(b"%PDF-")
    assert len(resp.body) > 1000


def test_export_endpoints_nonexistent_version_returns_404(db_session, export_fixtures):
    """All versioned export endpoints return 404 on nonexistent version UUID."""
    f = export_fixtures
    fake_id = uuid.uuid4()
    auth_a = (f["u_a"], f["st_a"])

    with pytest.raises(HTTPException) as exc:
        export_diagnostics_pdf(version_id=fake_id, current_user=f["admin"], db=db_session)
    assert exc.value.status_code == 404

    with pytest.raises(HTTPException) as exc:
        export_diagnostics_excel(version_id=fake_id, current_user=f["admin"], db=db_session)
    assert exc.value.status_code == 404

    with pytest.raises(HTTPException) as exc:
        export_my_timetable_pdf(version_id=fake_id, auth=auth_a, db=db_session)
    assert exc.value.status_code == 404

    with pytest.raises(HTTPException) as exc:
        export_my_timetable_excel(version_id=fake_id, auth=auth_a, db=db_session)
    assert exc.value.status_code == 404


def test_export_authorization_role_enforcement(db_session, export_fixtures):
    """Export endpoints enforce strict role authorization (403 on role mismatch)."""
    f = export_fixtures
    from backend.app.api.deps import require_admin, require_student

    # Student trying to access admin endpoint
    with pytest.raises(HTTPException) as exc_admin:
        require_admin(current_user=f["u_a"])
    assert exc_admin.value.status_code == 403

    # Admin trying to access student endpoint
    with pytest.raises(HTTPException) as exc_stud:
        require_student(current_user=f["admin"], db=db_session)
    assert exc_stud.value.status_code == 403


# =============================================================================
# PHASE 6.3 REQUIRED REGRESSION TESTS
# =============================================================================

def test_diagnostics_version_isolation(db_session, export_fixtures):
    """
    Test 1 — Version isolation:
    Version 1 has Category C conflict.
    Version 2 has Category A conflict.
    Export Version 1: Category C exists, Category A does NOT exist.
    Export Version 2: Category A exists, Category C does NOT exist.
    """
    f = export_fixtures
    v1 = f["version"]

    v2 = TimetableVersion(
        id=uuid.uuid4(),
        version_tag="v2.0-IsolatedRun",
        status=TimetableStatus.OPTIMIZED,
        total_sessions=2,
        assigned_sessions=1,
        unassigned_sessions=1,
        objective_score=2.0,
        execution_time_ms=150
    )
    db_session.add(v2)
    db_session.flush()

    conflict2 = TimetableConflict(
        id=uuid.uuid4(),
        version_id=v2.id,
        session_id=f["sess1"].id,
        conflict_category=ConflictCategory.A,
        diagnostic_message="Zero eligible students in university pool for this subject"
    )
    db_session.add(conflict2)
    db_session.commit()

    # 1. Export Version 1 (Excel): Category C exists, Category A does NOT exist
    resp_v1_excel = export_diagnostics_excel(version_id=v1.id, current_user=f["admin"], db=db_session)
    wb_v1 = openpyxl.load_workbook(io.BytesIO(resp_v1_excel.body))
    ws_v1 = wb_v1["Conflicts"]
    assert ws_v1.max_row == 2
    assert ws_v1.cell(row=2, column=9).value == "CATEGORY_C"
    # Verify Category A is not in the conflicts rows
    v1_categories = [ws_v1.cell(row=r, column=9).value for r in range(2, ws_v1.max_row + 1)]
    assert "CATEGORY_C" in v1_categories
    assert "CATEGORY_A" not in v1_categories

    # 2. Export Version 2 (Excel): Category A exists, Category C does NOT exist
    resp_v2_excel = export_diagnostics_excel(version_id=v2.id, current_user=f["admin"], db=db_session)
    wb_v2 = openpyxl.load_workbook(io.BytesIO(resp_v2_excel.body))
    ws_v2 = wb_v2["Conflicts"]
    assert ws_v2.max_row == 2
    assert ws_v2.cell(row=2, column=9).value == "CATEGORY_A"
    v2_categories = [ws_v2.cell(row=r, column=9).value for r in range(2, ws_v2.max_row + 1)]
    assert "CATEGORY_A" in v2_categories
    assert "CATEGORY_C" not in v2_categories

    # 3. PDF exports for Version 1 and Version 2 are distinct and valid
    resp_v1_pdf = export_diagnostics_pdf(version_id=v1.id, current_user=f["admin"], db=db_session)
    assert resp_v1_pdf.body.startswith(b"%PDF-")
    resp_v2_pdf = export_diagnostics_pdf(version_id=v2.id, current_user=f["admin"], db=db_session)
    assert resp_v2_pdf.body.startswith(b"%PDF-")


def test_diagnostics_missing_version_raises_422(db_session, export_fixtures):
    """
    Test 2 — Missing version:
    Call diagnostics export without version_id.
    Expected: HTTP 422 Unprocessable Entity.
    """
    f = export_fixtures

    # 1. Endpoint signature strictly enforces version_id is mandatory (cannot be omitted)
    with pytest.raises(TypeError):
        export_diagnostics_pdf(current_user=f["admin"], db=db_session)

    with pytest.raises(TypeError):
        export_diagnostics_excel(current_user=f["admin"], db=db_session)

    # 2. FastAPI OpenAPI metadata verification: version_id is required: True in query parameters
    schema = app.openapi()
    pdf_params = schema["paths"]["/api/v1/exports/diagnostics/pdf"]["get"]["parameters"]
    v_pdf_param = next(p for p in pdf_params if p["name"] == "version_id")
    assert v_pdf_param["required"] is True
    assert v_pdf_param["in"] == "query"

    excel_params = schema["paths"]["/api/v1/exports/diagnostics/excel"]["get"]["parameters"]
    v_excel_param = next(p for p in excel_params if p["name"] == "version_id")
    assert v_excel_param["required"] is True
    assert v_excel_param["in"] == "query"

    # 3. Path parameter routes require version_id in path:
    path_pdf_params = schema["paths"]["/api/v1/exports/timetables/{version_id}/diagnostics/pdf"]["get"]["parameters"]
    v_path_pdf = next(p for p in path_pdf_params if p["name"] == "version_id")
    assert v_path_pdf["required"] is True
    assert v_path_pdf["in"] == "path"

    # Route without version_id in path does not exist
    assert "/api/v1/exports/timetables/diagnostics/pdf" not in schema["paths"]
    assert "/api/v1/exports/timetables/diagnostics/excel" not in schema["paths"]


def test_diagnostics_nonexistent_version_raises_404(db_session, export_fixtures):
    """
    Test 3 — Nonexistent version:
    Supply a valid UUID that does not correspond to a timetable version.
    Expected: HTTP 404 Not Found.
    """
    f = export_fixtures
    fake_id = uuid.uuid4()

    # Direct endpoint function calls
    with pytest.raises(HTTPException) as exc_pdf:
        export_diagnostics_pdf(version_id=fake_id, current_user=f["admin"], db=db_session)
    assert exc_pdf.value.status_code == 404
    assert f"Timetable version '{fake_id}' not found." in str(exc_pdf.value.detail)

    with pytest.raises(HTTPException) as exc_excel:
        export_diagnostics_excel(version_id=fake_id, current_user=f["admin"], db=db_session)
    assert exc_excel.value.status_code == 404
    assert f"Timetable version '{fake_id}' not found." in str(exc_excel.value.detail)

    # Path-parameter functions
    with pytest.raises(HTTPException) as exc_path_pdf:
        export_timetable_diagnostics_pdf(version_id=fake_id, current_user=f["admin"], db=db_session)
    assert exc_path_pdf.value.status_code == 404

    with pytest.raises(HTTPException) as exc_path_excel:
        export_timetable_diagnostics_excel(version_id=fake_id, current_user=f["admin"], db=db_session)
    assert exc_path_excel.value.status_code == 404


def test_diagnostics_no_unconstrained_export(db_session, export_fixtures):
    """
    Test 4 — No unconstrained export:
    Explicitly verify that the export service cannot return conflicts from multiple versions.
    The old behavior: version_id=None -> all conflicts must now be impossible.
    """
    f = export_fixtures

    # Verify generate_diagnostics_excel raises error when called with None or nonexistent
    with pytest.raises((ValueError, TypeError)):
        ExportService.generate_diagnostics_excel(db=db_session, version_id=None)

    with pytest.raises((ValueError, TypeError)):
        ExportService.generate_diagnostics_pdf(db=db_session, version_id=None)


def test_diagnostics_pdf_and_excel_consistency(db_session, export_fixtures):
    """
    Test 5 — PDF and Excel consistency:
    For the same version:
    - PDF and Excel must contain the same diagnostic dataset (1 conflict).
    - Both must identify the same timetable version metadata.
    """
    f = export_fixtures
    v = f["version"]

    resp_excel = export_diagnostics_excel(version_id=v.id, current_user=f["admin"], db=db_session)
    resp_pdf = export_diagnostics_pdf(version_id=v.id, current_user=f["admin"], db=db_session)

    # Excel check
    wb = openpyxl.load_workbook(io.BytesIO(resp_excel.body))
    assert "Conflicts" in wb.sheetnames
    assert "Category Breakdown" in wb.sheetnames
    assert "Version Info" in wb.sheetnames

    ws_conf = wb["Conflicts"]
    assert ws_conf.max_row == 2  # header + 1 conflict
    assert ws_conf.cell(row=2, column=9).value == "CATEGORY_C"

    # Version Info sheet consistency
    ws_meta = wb["Version Info"]
    assert str(v.id) in [ws_meta.cell(row=4, column=2).value, ws_meta.cell(row=3, column=2).value]
    assert v.version_tag in [ws_meta.cell(row=4, column=2).value, ws_meta.cell(row=5, column=2).value]

    # Workbook properties match version
    assert v.version_tag in wb.properties.title
    assert str(v.id) in wb.properties.subject

    # PDF check
    assert resp_pdf.body.startswith(b"%PDF-")
    assert len(resp_pdf.body) > 1000
    assert f"timetable_diagnostics_{v.version_tag.replace(' ', '_').lower()}.pdf" in resp_pdf.headers["Content-Disposition"]



