import uuid
import pytest
from fastapi import HTTPException
from sqlalchemy import select

from backend.app.core.config import settings
from backend.app.models.user import User, UserRole
from backend.app.models.academic import Department, Faculty, Subject, TimeSlot, DayOfWeek
from backend.app.models.student import Student, DegreeProgram
from backend.app.models.preference import StudentAvailability, StudentPreference, StudentLabExperience
from backend.app.models.system import AuditLog
from backend.app.schemas.integrations import GoogleSheetsPreviewRequest, GoogleSheetsSyncRequest
from backend.app.services.google_sheets_service import GoogleSheetsService
from backend.app.api.v1.integrations import (
    get_google_sheets_status,
    preview_google_sheets_sync,
    execute_google_sheets_sync
)


@pytest.fixture
def base_fixtures(db_session):
    admin = User(
        id=uuid.uuid4(),
        email="admin_integrations@univ.edu",
        role=UserRole.ADMIN,
        is_active=True,
    )
    db_session.add(admin)

    dept_cse = Department(id=uuid.uuid4(), code="CSE", name="Computer Science and Engineering")
    dept_ece = Department(id=uuid.uuid4(), code="ECE", name="Electronics and Communication Engineering")
    db_session.add(dept_cse)
    db_session.add(dept_ece)
    db_session.flush()

    fac = Faculty(
        id=uuid.uuid4(),
        employee_id="FAC-001",
        full_name="Dr. Alan Turing",
        email="turing@univ.edu",
        department_id=dept_cse.id
    )
    db_session.add(fac)

    # Subject
    subj_algo = Subject(
        id=uuid.uuid4(),
        code="CS201",
        name="Algorithms Lab",
        department_id=dept_cse.id,
        btech_year=2,
        is_c_programming=False
    )
    subj_ds = Subject(
        id=uuid.uuid4(),
        code="CS101",
        name="Data Structures Lab",
        department_id=dept_cse.id,
        btech_year=1,
        is_c_programming=True
    )
    db_session.add(subj_algo)
    db_session.add(subj_ds)

    # TimeSlots
    slot_mon1 = TimeSlot(
        id=uuid.uuid4(),
        day_of_week=DayOfWeek.MONDAY,
        slot_index=1,
        start_time=TimeSlot.slot_index.default or None,
    )
    from datetime import time
    slot_mon1.start_time = time(9, 0)
    slot_mon1.end_time = time(11, 0)
    db_session.add(slot_mon1)

    db_session.commit()

    return {
        "admin": admin,
        "dept_cse": dept_cse,
        "dept_ece": dept_ece,
        "fac": fac,
        "subj_algo": subj_algo,
        "subj_ds": subj_ds,
        "slot_mon1": slot_mon1,
    }


def test_google_sheets_status_unconfigured(monkeypatch):
    """When credentials or spreadsheet ID are not set, reports unconfigured."""
    GoogleSheetsService.set_mock_data_provider(None)
    monkeypatch.setattr(settings, "GOOGLE_SERVICE_ACCOUNT_FILE", None)
    monkeypatch.setattr(settings, "GOOGLE_SERVICE_ACCOUNT_INFO", None)
    monkeypatch.setattr(settings, "GOOGLE_SHEETS_SPREADSHEET_ID", None)

    status = GoogleSheetsService.get_config_status()
    assert status.configured is False
    assert "not configured" in status.message.lower()


def test_google_sheets_status_configured(monkeypatch):
    """When credentials and spreadsheet ID are present, reports configured."""
    monkeypatch.setattr(settings, "GOOGLE_SERVICE_ACCOUNT_FILE", "dummy_credentials.json")
    monkeypatch.setattr(settings, "GOOGLE_SHEETS_SPREADSHEET_ID", "1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms")

    status = GoogleSheetsService.get_config_status()
    assert status.configured is True
    assert status.spreadsheet_id == "1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms"


def test_header_normalization_and_variations():
    """Header variations in Google Forms are mapped to canonical field names."""
    variations = {
        "Roll Number": "registration_number",
        "Reg No.": "registration_number",
        "Full Name": "full_name",
        "Candidate Name": "full_name",
        "Email Address": "email",
        "Degree Program": "degree_program",
        "Department Code": "department_code",
        "Enrollment Year": "enrollment_year",
        "Faculty Guide": "guide_employee_id",
        "Research Area": "research_area",
        "Preferences": "preferences",
        "Prior Experience": "experience",
        "Unavailable Time Slots": "unavailable_slots",
    }
    for raw, expected in variations.items():
        assert GoogleSheetsService.normalize_header(raw) == expected, f"Failed for '{raw}'"


def test_degree_normalization():
    """Degree inputs like 'M.Tech', 'PHD' are normalized to DegreeProgram enum."""
    assert GoogleSheetsService.normalize_degree("M.Tech") == DegreeProgram.MTECH
    assert GoogleSheetsService.normalize_degree("mtech") == DegreeProgram.MTECH
    assert GoogleSheetsService.normalize_degree("Ph.D.") == DegreeProgram.PHD
    assert GoogleSheetsService.normalize_degree("phd") == DegreeProgram.PHD

    with pytest.raises(ValueError):
        GoogleSheetsService.normalize_degree("B.Tech")


def test_preferences_and_experience_parsing():
    """Preferences and experiences are parsed into structured tuples."""
    prefs = GoogleSheetsService.parse_preferences("CS101, CS201: 2, CS301")
    assert prefs == [("CS101", 1), ("CS201", 2), ("CS301", 3)]

    exp = GoogleSheetsService.parse_experience("CS101: 2, CS201: 1")
    assert exp == [("CS101", 2), ("CS201", 1)]


def test_unavailable_slots_parsing_exception_semantics():
    """Missing availability = available. Explicit unavailable slots are parsed."""
    assert GoogleSheetsService.parse_unavailable_slots("") == []
    assert GoogleSheetsService.parse_unavailable_slots(None) == []

    parsed = GoogleSheetsService.parse_unavailable_slots("Monday Slot 1, Wednesday 2")
    assert len(parsed) == 2
    assert (DayOfWeek.MONDAY, 1) in parsed
    assert (DayOfWeek.WEDNESDAY, 2) in parsed


def test_preview_dry_run_identifies_creates_and_updates(db_session, base_fixtures):
    """Preview detects new student to create and existing student to update."""
    f = base_fixtures

    # Seed existing student
    user_exist = User(id=uuid.uuid4(), email="exist@univ.edu", role=UserRole.STUDENT, is_active=True)
    db_session.add(user_exist)
    db_session.flush()
    stud_exist = Student(
        id=uuid.uuid4(),
        user_id=user_exist.id,
        department_id=f["dept_cse"].id,
        registration_number="PHD2024001",
        full_name="Old Name",
        degree_program=DegreeProgram.PHD,
        enrollment_year=2024,
        is_eligible=True,
    )
    db_session.add(stud_exist)
    db_session.commit()

    # Mock sheet data
    mock_values = [
        ["Roll Number", "Full Name", "Email Address", "Degree", "Department", "Enrollment Year", "Guide"],
        ["PHD2024001", "Updated Name", "exist@univ.edu", "PHD", "CSE", "2024", "FAC-001"],
        ["MT2024002", "New Student", "new@univ.edu", "MTECH", "CSE", "2024", ""],
    ]
    GoogleSheetsService.set_mock_data_provider(lambda sid, ws: mock_values)

    preview = GoogleSheetsService.preview_sync(db_session)
    assert preview.total_rows == 2
    assert preview.valid_count == 2
    assert preview.rows_to_update == 1
    assert preview.rows_to_create == 1
    assert len(preview.duplicate_registration_numbers) == 0
    assert len(preview.validation_errors) == 0


def test_duplicate_registration_number_flagged_and_rejected(db_session, base_fixtures):
    """Duplicate roll numbers in sheet are flagged in preview and halt sync."""
    f = base_fixtures

    mock_values = [
        ["Roll Number", "Full Name", "Email", "Degree", "Department", "Enrollment Year"],
        ["MT2024099", "Candidate One", "one@univ.edu", "MTECH", "CSE", "2024"],
        ["MT2024099", "Candidate Duplicate", "dup@univ.edu", "MTECH", "CSE", "2024"],
    ]
    GoogleSheetsService.set_mock_data_provider(lambda sid, ws: mock_values)

    preview = GoogleSheetsService.preview_sync(db_session)
    assert len(preview.duplicate_registration_numbers) == 1
    assert "MT2024099" in preview.duplicate_registration_numbers
    assert len(preview.warnings) > 0

    # Sync must fail
    res = GoogleSheetsService.sync_google_sheet(db_session, actor_id=f["admin"].id)
    assert res.success is False
    assert "duplicate" in res.message.lower()

    # Verify no student was inserted
    count = db_session.execute(select(Student).where(Student.registration_number == "MT2024099")).scalars().all()
    assert len(count) == 0


def test_validation_error_rollback(db_session, base_fixtures):
    """Malformed enrollment year or invalid fields trigger validation errors and abort sync."""
    f = base_fixtures

    mock_values = [
        ["Roll Number", "Full Name", "Email", "Degree", "Department", "Enrollment Year"],
        ["MT2024088", "Invalid Year", "bad@univ.edu", "MTECH", "CSE", "invalid_year_str"],
    ]
    GoogleSheetsService.set_mock_data_provider(lambda sid, ws: mock_values)

    preview = GoogleSheetsService.preview_sync(db_session)
    assert len(preview.validation_errors) == 1

    res = GoogleSheetsService.sync_google_sheet(db_session, actor_id=f["admin"].id)
    assert res.success is False
    assert "validation" in res.message.lower()


def test_successful_sync_creates_students_and_users_and_audit_log(db_session, base_fixtures):
    """Full sync creates students, user accounts, links guide, and records audit log."""
    f = base_fixtures

    mock_values = [
        ["Roll Number", "Full Name", "Email", "Degree", "Department", "Enrollment Year", "Guide", "Research Area"],
        ["MT2024050", "Deepak Sharma", "deepak@univ.edu", "MTECH", "CSE", "2024", "FAC-001", "Algorithms"],
        ["PHD2024051", "Fatima Khan", "fatima@univ.edu", "PHD", "ECE", "2024", "", "Wireless Communications"],
    ]
    GoogleSheetsService.set_mock_data_provider(lambda sid, ws: mock_values)

    res = GoogleSheetsService.sync_google_sheet(db_session, actor_id=f["admin"].id)
    assert res.success is True
    assert res.records_inserted == 2
    assert res.records_updated == 0

    # Verify Student Deepak
    s1 = db_session.execute(select(Student).where(Student.registration_number == "MT2024050")).scalar_one()
    assert s1.full_name == "Deepak Sharma"
    assert s1.degree_program == DegreeProgram.MTECH
    assert s1.guide_faculty_id == f["fac"].id
    assert s1.user.email == "deepak@univ.edu"
    assert s1.user.role == UserRole.STUDENT

    # Verify Student Fatima
    s2 = db_session.execute(select(Student).where(Student.registration_number == "PHD2024051")).scalar_one()
    assert s2.full_name == "Fatima Khan"
    assert s2.degree_program == DegreeProgram.PHD
    assert s2.department.code == "ECE"

    # Verify Audit Log
    logs = db_session.execute(select(AuditLog).where(AuditLog.action == "GOOGLE_SHEET_SYNC")).scalars().all()
    assert len(logs) == 1
    log = logs[0]
    assert log.actor_id == f["admin"].id
    assert log.changes["records_inserted"] == 2
    assert "secret" not in str(log.changes).lower()


def test_sync_with_preferences_and_experience_and_unavailability(db_session, base_fixtures):
    """Sync populates preferences, lab experience, and exception-based unavailability."""
    f = base_fixtures

    mock_values = [
        ["Roll Number", "Full Name", "Email", "Degree", "Department", "Enrollment Year", "Preferences", "Experience", "Unavailable Slots"],
        ["PHD2024090", "Grace Hopper", "grace@univ.edu", "PHD", "CSE", "2024", "CS201: 1, CS101: 2", "CS101: 2", "Monday Slot 1"],
    ]
    GoogleSheetsService.set_mock_data_provider(lambda sid, ws: mock_values)

    res = GoogleSheetsService.sync_google_sheet(db_session, actor_id=f["admin"].id)
    assert res.success is True

    student = db_session.execute(select(Student).where(Student.registration_number == "PHD2024090")).scalar_one()

    # Preferences
    prefs = db_session.execute(select(StudentPreference).where(StudentPreference.student_id == student.id)).scalars().all()
    assert len(prefs) == 2
    p_map = {p.subject_id: p.preference_rank for p in prefs}
    assert p_map[f["subj_algo"].id] == 1
    assert p_map[f["subj_ds"].id] == 2

    # Experience
    exps = db_session.execute(select(StudentLabExperience).where(StudentLabExperience.student_id == student.id)).scalars().all()
    assert len(exps) == 1
    assert exps[0].years_handled == 2

    # Unavailability
    unavails = db_session.execute(select(StudentAvailability).where(StudentAvailability.student_id == student.id)).scalars().all()
    assert len(unavails) == 1
    assert unavails[0].time_slot_id == f["slot_mon1"].id
    assert unavails[0].is_available is False


def test_api_endpoints_admin_auth_and_preview_and_sync(db_session, base_fixtures):
    """Router endpoints for status, preview, and sync operate as expected."""
    f = base_fixtures

    mock_values = [
        ["Roll Number", "Full Name", "Email", "Degree", "Department", "Enrollment Year"],
        ["MT2024077", "Ada Lovelace", "ada@univ.edu", "MTECH", "CSE", "2024"],
    ]
    GoogleSheetsService.set_mock_data_provider(lambda sid, ws: mock_values)

    # 1. Status
    status = get_google_sheets_status(current_user=f["admin"])
    assert status is not None

    # 2. Preview
    prev = preview_google_sheets_sync(payload=None, current_user=f["admin"], db=db_session)
    assert prev.total_rows == 1
    assert prev.valid_count == 1

    # 3. Sync
    synced = execute_google_sheets_sync(payload=None, current_user=f["admin"], db=db_session)
    assert synced.success is True
    assert synced.records_inserted == 1


def test_google_sheets_authorization_role_enforcement(db_session, base_fixtures):
    """Integrations endpoints require ADMIN role and reject STUDENT role with 403."""
    from backend.app.api.deps import require_admin

    student_user = User(
        id=uuid.uuid4(),
        email="student_auth@univ.edu",
        role=UserRole.STUDENT,
        is_active=True
    )
    with pytest.raises(HTTPException) as exc:
        require_admin(current_user=student_user)
    assert exc.value.status_code == 403


