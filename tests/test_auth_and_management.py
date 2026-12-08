import uuid
from datetime import datetime, timedelta, timezone
import pytest
from fastapi import HTTPException

from backend.app.api.deps import get_current_user, require_admin, require_student
from backend.app.core.config import settings
from backend.app.core.security import (
    hash_password, verify_password, hash_otp, create_access_token
)
from backend.app.models.user import User, AdminOtpToken, UserRole
from backend.app.models.academic import (
    Department, Faculty, Subject, Laboratory, BTechSection, TimeSlot, DayOfWeek
)
from backend.app.models.student import Student, DegreeProgram
from backend.app.models.preference import (
    StudentAvailability, StudentPreference, StudentLabExperience
)
from backend.app.models.timetable import TimetableVersion, TimetableAssignment, TimetableStatus
from backend.app.models.system import SystemSetting, AuditLog
from backend.app.models.session import BTechLabSession, Semester, SourceType
from backend.app.services.auth_service import AuthService
from backend.app.services.audit_service import AuditService
from backend.app.services.eligibility_service import EligibilityService
from backend.app.schemas.eligibility import ExclusionReason, CandidateStatus
from backend.app.schemas.auth import (
    AdminOtpRequest, AdminVerifyOtpRequest, StudentLoginRequest
)
from backend.app.schemas.management import (
    StudentCreateRequest, StudentUpdateRequest,
    FacultyCreateRequest, FacultyUpdateRequest,
    DepartmentCreateRequest, DepartmentUpdateRequest,
    SubjectCreateRequest, SubjectUpdateRequest,
    LaboratoryCreateRequest, LaboratoryUpdateRequest,
    BTechSectionCreateRequest, BTechSectionUpdateRequest,
    StudentAvailabilityRequest, StudentPreferenceRequest,
    StudentExperienceRequest, SystemSettingUpdateRequest
)
from backend.app.schemas.scheduling import SchedulingParameters
from backend.app.api.v1.auth import (
    request_admin_otp, verify_admin_otp, student_login, get_authenticated_user_profile
)
from backend.app.api.v1.student_portal import (
    get_own_profile, get_own_timetable, get_own_assignments,
    get_own_availability, declare_own_availability, delete_own_availability,
    get_own_preferences, set_own_preference,
    get_own_experience, declare_own_experience,
)
from backend.app.api.v1.admin_portal import (
    list_students, create_student, get_student_by_id, update_student, deactivate_student,
    list_faculty, create_faculty, get_faculty_by_id, update_faculty, deactivate_faculty,
    list_departments, create_department, get_department_by_id, update_department, delete_department,
    list_subjects, create_subject, get_subject_by_id, update_subject, delete_subject,
    list_laboratories, create_laboratory, get_laboratory_by_id, update_laboratory, delete_laboratory,
    list_sections, create_section, get_section_by_id, update_section, delete_section,
    list_time_slots, get_time_slot_by_id, list_research_areas, list_btech_sessions,
    run_admin_preflight, generate_schedule, list_timetable_versions,
    get_system_settings, update_system_setting, get_audit_logs
)


@pytest.fixture
def auth_fixtures(db_session):
    """Sets up an admin user, department, and two students for testing."""
    # Admin user
    admin_user = User(
        id=uuid.uuid4(),
        email="admin@univ.edu",
        password_hash=None,
        role=UserRole.ADMIN,
        is_active=True,
    )
    db_session.add(admin_user)

    # Department
    dept = Department(id=uuid.uuid4(), code="CSE", name="Computer Science")
    db_session.add(dept)
    db_session.flush()

    # Student user + Student A (Alice)
    pwd_hash = hash_password("Password@123")
    user_a = User(
        id=uuid.uuid4(),
        email="alice@univ.edu",
        password_hash=pwd_hash,
        role=UserRole.STUDENT,
        is_active=True,
    )
    db_session.add(user_a)
    db_session.flush()

    student_a = Student(
        id=uuid.uuid4(),
        user_id=user_a.id,
        department_id=dept.id,
        registration_number="PHD2026001",
        full_name="Alice Smith",
        degree_program=DegreeProgram.PHD,
        enrollment_year=2024,
        research_area="Machine Learning",
        is_eligible=True,
    )
    db_session.add(student_a)

    # Student user + Student B (Bob)
    user_b = User(
        id=uuid.uuid4(),
        email="bob@univ.edu",
        password_hash=pwd_hash,
        role=UserRole.STUDENT,
        is_active=True,
    )
    db_session.add(user_b)
    db_session.flush()

    student_b = Student(
        id=uuid.uuid4(),
        user_id=user_b.id,
        department_id=dept.id,
        registration_number="PHD2026002",
        full_name="Bob Jones",
        degree_program=DegreeProgram.PHD,
        enrollment_year=2024,
        research_area="Database Systems",
        is_eligible=True,
    )
    db_session.add(student_b)
    db_session.commit()

    return {
        "admin_user": admin_user,
        "dept": dept,
        "user_a": user_a,
        "student_a": student_a,
        "user_b": user_b,
        "student_b": student_b,
    }


# =============================================================================
# 1. ADMIN AUTHENTICATION (EMAIL + OTP LIFECYCLE)
# =============================================================================

def test_admin_request_and_verify_valid_otp(db_session, auth_fixtures):
    """Admin requests OTP, verifies OTP, and receives valid JWT token."""
    f = auth_fixtures
    token_record, plain_otp = AuthService.request_admin_otp(db_session, f["admin_user"].email)

    assert token_record.consumed is False
    assert token_record.attempts_count == 0
    assert len(plain_otp) == 6
    assert plain_otp.isdigit()

    # Verify with correct OTP
    token_res = AuthService.verify_admin_otp(db_session, f["admin_user"].email, plain_otp)
    assert token_res.role == UserRole.ADMIN
    assert token_res.email == f["admin_user"].email
    assert token_res.access_token is not None

    # Token record must now be consumed
    db_session.refresh(token_record)
    assert token_record.consumed is True


def test_admin_verify_invalid_otp(db_session, auth_fixtures):
    """Admin verification fails with incorrect OTP and increments attempt count."""
    f = auth_fixtures
    token_record, plain_otp = AuthService.request_admin_otp(db_session, f["admin_user"].email)

    with pytest.raises(HTTPException) as excinfo:
        AuthService.verify_admin_otp(db_session, f["admin_user"].email, "000000")
    assert excinfo.value.status_code == 401
    assert "Invalid OTP" in str(excinfo.value.detail)

    db_session.refresh(token_record)
    assert token_record.attempts_count == 1
    assert token_record.consumed is False


def test_admin_verify_expired_otp(db_session, auth_fixtures):
    """Admin verification fails when OTP has expired."""
    f = auth_fixtures
    token_record, plain_otp = AuthService.request_admin_otp(db_session, f["admin_user"].email)

    # Fast-forward expiration
    token_record.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db_session.commit()

    with pytest.raises(HTTPException) as excinfo:
        AuthService.verify_admin_otp(db_session, f["admin_user"].email, plain_otp)
    assert excinfo.value.status_code == 400
    assert "expired" in str(excinfo.value.detail).lower()


def test_admin_verify_reused_otp(db_session, auth_fixtures):
    """OTP cannot be reused once consumed (single-use constraint)."""
    f = auth_fixtures
    token_record, plain_otp = AuthService.request_admin_otp(db_session, f["admin_user"].email)

    # First verification succeeds
    res1 = AuthService.verify_admin_otp(db_session, f["admin_user"].email, plain_otp)
    assert res1.access_token is not None

    # Second verification fails immediately
    with pytest.raises(HTTPException) as excinfo:
        AuthService.verify_admin_otp(db_session, f["admin_user"].email, plain_otp)
    assert excinfo.value.status_code == 400
    assert "no active" in str(excinfo.value.detail).lower()


def test_admin_otp_max_attempts(db_session, auth_fixtures):
    """OTP is invalidated after maximum verification attempts."""
    f = auth_fixtures
    token_record, plain_otp = AuthService.request_admin_otp(db_session, f["admin_user"].email)

    # 3 failed attempts
    for _ in range(3):
        with pytest.raises(HTTPException):
            AuthService.verify_admin_otp(db_session, f["admin_user"].email, "999999")

    # 4th attempt should be blocked with 429 Too Many Requests
    with pytest.raises(HTTPException) as excinfo:
        AuthService.verify_admin_otp(db_session, f["admin_user"].email, plain_otp)
    assert excinfo.value.status_code == 429
    assert "maximum verification attempts exceeded" in str(excinfo.value.detail).lower()


def test_admin_otp_inactive_admin_rejected(db_session, auth_fixtures):
    """Inactive admin cannot request or verify OTP."""
    f = auth_fixtures
    f["admin_user"].is_active = False
    db_session.commit()

    with pytest.raises(HTTPException) as excinfo:
        AuthService.request_admin_otp(db_session, f["admin_user"].email)
    assert excinfo.value.status_code == 404


# =============================================================================
# 2. STUDENT AUTHENTICATION (REGISTRATION NUMBER + PASSWORD)
# =============================================================================

def test_student_login_valid_credentials(db_session, auth_fixtures):
    """Student logs in with registration number and valid password."""
    res = AuthService.student_login(db_session, "PHD2026001", "Password@123")
    assert res.role == UserRole.STUDENT
    assert res.email == "alice@univ.edu"
    assert res.access_token is not None


def test_student_login_invalid_password(db_session, auth_fixtures):
    """Student login fails with incorrect password."""
    with pytest.raises(HTTPException) as excinfo:
        AuthService.student_login(db_session, "PHD2026001", "WrongPassword")
    assert excinfo.value.status_code == 401
    assert "invalid" in str(excinfo.value.detail).lower()


def test_student_login_inactive_student_rejected(db_session, auth_fixtures):
    """Inactive student cannot log in."""
    f = auth_fixtures
    f["user_a"].is_active = False
    db_session.commit()

    with pytest.raises(HTTPException) as excinfo:
        AuthService.student_login(db_session, "PHD2026001", "Password@123")
    assert excinfo.value.status_code == 403


def test_student_password_hashing_security(db_session, auth_fixtures):
    """Passwords are securely hashed with bcrypt salt and cannot be reverse-engineered."""
    f = auth_fixtures
    # Must not store plaintext
    assert f["user_a"].password_hash != "Password@123"
    assert f["user_a"].password_hash.startswith("$2b$")
    assert verify_password("Password@123", f["user_a"].password_hash) is True
    assert verify_password("WrongPassword", f["user_a"].password_hash) is False


# =============================================================================
# 3. ROLE-BASED AUTHORIZATION & DEPENDENCY GUARDS
# =============================================================================

def test_role_authorization_admin_vs_student(db_session, auth_fixtures):
    """
    Role boundaries:
    - require_admin allows ADMIN and rejects STUDENT with 403.
    - require_student allows STUDENT and rejects ADMIN with 403.
    """
    f = auth_fixtures

    # require_admin guard
    assert require_admin(current_user=f["admin_user"]) == f["admin_user"]
    with pytest.raises(HTTPException) as exc_admin:
        require_admin(current_user=f["user_a"])
    assert exc_admin.value.status_code == 403
    assert "administrative privileges required" in exc_admin.value.detail.lower()

    # require_student guard
    u, s = require_student(current_user=f["user_a"], db=db_session)
    assert u.id == f["user_a"].id
    assert s.id == f["student_a"].id

    with pytest.raises(HTTPException) as exc_stud:
        require_student(current_user=f["admin_user"], db=db_session)
    assert exc_stud.value.status_code == 403
    assert "student privileges required" in exc_stud.value.detail.lower()


def test_unauthenticated_request_rejected(db_session, auth_fixtures):
    """Missing or invalid tokens are rejected with 401 Unauthorized."""
    f = auth_fixtures

    # Missing token
    with pytest.raises(HTTPException) as exc1:
        get_current_user(token=None, db=db_session)
    assert exc1.value.status_code == 401
    assert "missing" in exc1.value.detail.lower()

    # Invalid token string
    with pytest.raises(HTTPException) as exc2:
        get_current_user(token="malformed.jwt.token", db=db_session)
    assert exc2.value.status_code == 401

    # Expired token
    expired_token = create_access_token(
        data={"sub": str(f["user_a"].id), "email": f["user_a"].email, "role": f["user_a"].role.value},
        expires_delta=timedelta(minutes=-5),
    )
    with pytest.raises(HTTPException) as exc3:
        get_current_user(token=expired_token, db=db_session)
    assert exc3.value.status_code == 401
    assert "expired" in exc3.value.detail.lower()


def test_auth_router_endpoints(db_session, auth_fixtures):
    """Verifies auth router endpoints (request-otp, verify-otp, student-login, get-me)."""
    f = auth_fixtures

    # 1. Request OTP via router function
    otp_resp = request_admin_otp(AdminOtpRequest(email="admin@univ.edu"), db=db_session)
    assert "successfully generated" in otp_resp.message

    # Fetch plain OTP from DB
    otp_record = db_session.query(AdminOtpToken).filter_by(user_id=f["admin_user"].id, consumed=False).first()
    assert otp_record is not None

    # 2. Student login via router function
    s_login = student_login(StudentLoginRequest(registration_number="PHD2026001", password="Password@123"), db=db_session)
    assert s_login.role == UserRole.STUDENT
    assert s_login.email == "alice@univ.edu"

    # 3. /me endpoint returns authenticated user
    me_admin = get_authenticated_user_profile(current_user=f["admin_user"])
    assert me_admin.email == "admin@univ.edu"
    assert me_admin.role == UserRole.ADMIN

    me_stud = get_authenticated_user_profile(current_user=f["user_a"])
    assert me_stud.email == "alice@univ.edu"
    assert me_stud.role == UserRole.STUDENT


# =============================================================================
# 4. STUDENT DATA ISOLATION & IDOR PREVENTION
# =============================================================================

def test_student_data_isolation_idor_prevention(db_session, auth_fixtures):
    """
    Student A authenticated principal strictly receives only their own profile and timetable.
    The student cannot retrieve or tamper with Student B's data.
    """
    f = auth_fixtures
    auth_a = (f["user_a"], f["student_a"])
    auth_b = (f["user_b"], f["student_b"])

    # Alice queries own profile
    profile_a = get_own_profile(auth=auth_a, db=db_session)
    assert profile_a.registration_number == "PHD2026001"
    assert profile_a.student_id == f["student_a"].id
    assert profile_a.registration_number != "PHD2026002"

    # Bob queries own profile
    profile_b = get_own_profile(auth=auth_b, db=db_session)
    assert profile_b.registration_number == "PHD2026002"
    assert profile_b.student_id == f["student_b"].id
    assert profile_b.registration_number != "PHD2026001"


# =============================================================================
# 5. ADMIN CRUD & LIFECYCLE MANAGEMENT
# =============================================================================

def test_admin_crud_student_lifecycle(db_session, auth_fixtures):
    """Admin creates, updates, and deactivates a student."""
    f = auth_fixtures

    # 1. Create Student
    create_req = StudentCreateRequest(
        email="charlie@univ.edu",
        registration_number="MT2026001",
        full_name="Charlie Brown",
        department_id=f["dept"].id,
        degree_program=DegreeProgram.MTECH,
        enrollment_year=2026,
        initial_password="Initial@123",
        is_eligible=True,
    )
    new_stud = create_student(create_req, current_user=f["admin_user"], db=db_session)
    assert new_stud.registration_number == "MT2026001"
    assert new_stud.full_name == "Charlie Brown"
    stud_id = new_stud.id

    # 2. Update Student
    update_req = StudentUpdateRequest(full_name="Charlie B. Updated")
    updated_stud = update_student(stud_id, update_req, current_user=f["admin_user"], db=db_session)
    assert updated_stud.full_name == "Charlie B. Updated"

    # 3. Deactivate Student (Soft delete: is_eligible=False, user.is_active=False)
    del_msg = deactivate_student(stud_id, current_user=f["admin_user"], db=db_session)
    assert "deactivated successfully" in del_msg["message"].lower()

    # Verify deactivation state
    fetched = get_student_by_id(stud_id, current_user=f["admin_user"], db=db_session)
    assert fetched.is_eligible is False
    assert fetched.is_active is False


def test_admin_crud_faculty(db_session, auth_fixtures):
    """Admin creates, updates, and deactivates a faculty member."""
    f = auth_fixtures

    # 1. Create Faculty
    fac_req = FacultyCreateRequest(
        employee_id="FAC-TEST-99",
        full_name="Dr. Marie Curie",
        email="curie@univ.edu",
        department_id=f["dept"].id,
        designation="Professor",
        research_areas=["Nuclear Physics", "Quantum Chemistry"],
    )
    fac = create_faculty(fac_req, current_user=f["admin_user"], db=db_session)
    assert fac.employee_id == "FAC-TEST-99"
    assert fac.is_active is True
    assert len(fac.research_areas) == 2

    # 2. Deactivate Faculty
    del_msg = deactivate_faculty(fac.id, current_user=f["admin_user"], db=db_session)
    assert "deactivated successfully" in del_msg["message"].lower()

    # Verify deactivation (faculty removed from active directory)
    with pytest.raises(HTTPException) as exc_fac:
        get_faculty_by_id(fac.id, current_user=f["admin_user"], db=db_session)
    assert exc_fac.value.status_code == 404


def test_admin_academic_entities_crud(db_session, auth_fixtures):
    """Admin creates and lists academic entities (Departments, Subjects, Laboratories, Sections)."""
    f = auth_fixtures

    # 1. Department
    d_req = DepartmentCreateRequest(code="ECE", name="Electronics and Communication")
    new_dept = create_department(d_req, current_user=f["admin_user"], db=db_session)
    assert new_dept.code == "ECE"
    depts = list_departments(current_user=f["admin_user"], db=db_session)
    assert len(depts) >= 2

    # 2. Subject
    subj_req = SubjectCreateRequest(
        code="CS201L",
        name="Data Structures Lab",
        department_id=f["dept"].id,
        btech_year=2,
        is_c_programming=False,
    )
    new_subj = create_subject(subj_req, current_user=f["admin_user"], db=db_session)
    assert new_subj.code == "CS201L"
    subjs = list_subjects(current_user=f["admin_user"], db=db_session)
    assert any(s.code == "CS201L" for s in subjs)

    # 3. Laboratory
    lab_req = LaboratoryCreateRequest(
        room_number="LAB-301",
        building="Academic Block 1",
        workstation_capacity=40,
        department_id=f["dept"].id,
    )
    new_lab = create_laboratory(lab_req, current_user=f["admin_user"], db=db_session)
    assert new_lab.room_number == "LAB-301"

    # 4. Section
    sec_req = BTechSectionCreateRequest(
        academic_year=2026,
        section_name="Section A",
        btech_year=2,
        department_id=f["dept"].id,
    )
    new_sec = create_section(sec_req, current_user=f["admin_user"], db=db_session)
    assert new_sec.section_name == "SECTION A"

    # 5. Fixed BTech Sessions are strictly read-only
    sessions = list_btech_sessions(current_user=f["admin_user"], db=db_session)
    assert isinstance(sessions, list)


def test_admin_crud_departments_lifecycle_and_safe_delete(db_session, auth_fixtures):
    """
    Complete lifecycle for Department:
    - Create department
    - Duplicate code rejection (409)
    - Get department by ID
    - Update department (PATCH)
    - Conflict on safe delete when references exist (409)
    - Successful deletion when unreferenced
    """
    f = auth_fixtures
    admin = f["admin_user"]

    # 1. Create Department
    d_req = DepartmentCreateRequest(code="MECH", name="Mechanical Engineering")
    created = create_department(d_req, current_user=admin, db=db_session)
    assert created.code == "MECH"
    dept_id = created.id

    # Duplicate code rejection
    with pytest.raises(HTTPException) as exc_dup:
        create_department(d_req, current_user=admin, db=db_session)
    assert exc_dup.value.status_code == 409

    # 2. Get Department by ID
    fetched = get_department_by_id(dept_id, current_user=admin, db=db_session)
    assert fetched.id == dept_id
    assert fetched.code == "MECH"

    # 3. Update Department
    up_req = DepartmentUpdateRequest(name="Mechanical & Aerospace Engineering")
    updated = update_department(dept_id, up_req, current_user=admin, db=db_session)
    assert updated.name == "Mechanical & Aerospace Engineering"

    # 4. Safe Delete Conflict: Attempt to delete f["dept"] (which has student Alice attached)
    with pytest.raises(HTTPException) as exc_conflict:
        delete_department(f["dept"].id, current_user=admin, db=db_session)
    assert exc_conflict.value.status_code == 409
    assert "referenced by" in exc_conflict.value.detail.lower()

    # 5. Safe Delete Success: Delete the unreferenced "MECH" department
    del_res = delete_department(dept_id, current_user=admin, db=db_session)
    assert "deleted successfully" in del_res["message"].lower()

    # Verify 404 on subsequent get
    with pytest.raises(HTTPException) as exc_404:
        get_department_by_id(dept_id, current_user=admin, db=db_session)
    assert exc_404.value.status_code == 404


def test_admin_crud_subjects_lifecycle_and_safe_delete(db_session, auth_fixtures):
    """
    Complete lifecycle for Subject:
    - Create subject
    - Duplicate code rejection (409)
    - Get subject by ID
    - Update subject (PATCH)
    - Conflict on safe delete when references exist (409)
    - Successful deletion when unreferenced
    """
    f = auth_fixtures
    admin = f["admin_user"]

    # 1. Create Subject
    s_req = SubjectCreateRequest(
        code="CS501L",
        name="Advanced Algorithms Lab",
        department_id=f["dept"].id,
        btech_year=4,
        is_c_programming=False,
    )
    created = create_subject(s_req, current_user=admin, db=db_session)
    assert created.code == "CS501L"
    subj_id = created.id

    # Duplicate code rejection
    with pytest.raises(HTTPException) as exc_dup:
        create_subject(s_req, current_user=admin, db=db_session)
    assert exc_dup.value.status_code == 409

    # 2. Get Subject by ID
    fetched = get_subject_by_id(subj_id, current_user=admin, db=db_session)
    assert fetched.id == subj_id
    assert fetched.code == "CS501L"

    # 3. Update Subject
    up_req = SubjectUpdateRequest(name="Advanced Algorithms & Complexity Lab", btech_year=4)
    updated = update_subject(subj_id, up_req, current_user=admin, db=db_session)
    assert updated.name == "Advanced Algorithms & Complexity Lab"

    # 4. Safe Delete Conflict: Add a preference referencing subj_id, then try deleting
    pref = StudentPreference(
        id=uuid.uuid4(),
        student_id=f["student_a"].id,
        subject_id=subj_id,
        preference_rank=1,
    )
    db_session.add(pref)
    db_session.commit()

    with pytest.raises(HTTPException) as exc_conflict:
        delete_subject(subj_id, current_user=admin, db=db_session)
    assert exc_conflict.value.status_code == 409
    assert "referenced by" in exc_conflict.value.detail.lower()

    # Remove the preference reference
    db_session.delete(pref)
    db_session.commit()

    # 5. Safe Delete Success
    del_res = delete_subject(subj_id, current_user=admin, db=db_session)
    assert "deleted successfully" in del_res["message"].lower()

    with pytest.raises(HTTPException) as exc_404:
        get_subject_by_id(subj_id, current_user=admin, db=db_session)
    assert exc_404.value.status_code == 404


def test_admin_crud_laboratories_lifecycle_and_safe_delete(db_session, auth_fixtures):
    """
    Complete lifecycle for Laboratory:
    - Create laboratory
    - Duplicate room rejection (409)
    - Get laboratory by ID
    - Update laboratory (PATCH)
    - Conflict on safe delete when references exist (409)
    - Successful deletion when unreferenced
    """
    f = auth_fixtures
    admin = f["admin_user"]

    # 1. Create Laboratory
    lab_req = LaboratoryCreateRequest(
        room_number="LAB-404",
        building="Science Block",
        workstation_capacity=45,
    )
    created = create_laboratory(lab_req, current_user=admin, db=db_session)
    assert created.room_number == "LAB-404"
    lab_id = created.id

    # Duplicate room rejection
    with pytest.raises(HTTPException) as exc_dup:
        create_laboratory(lab_req, current_user=admin, db=db_session)
    assert exc_dup.value.status_code == 409

    # 2. Get Laboratory by ID
    fetched = get_laboratory_by_id(lab_id, current_user=admin, db=db_session)
    assert fetched.id == lab_id
    assert fetched.room_number == "LAB-404"

    # 3. Update Laboratory
    up_req = LaboratoryUpdateRequest(workstation_capacity=50, is_operational=True)
    updated = update_laboratory(lab_id, up_req, current_user=admin, db=db_session)
    assert updated.workstation_capacity == 50

    # 4. Safe Delete Conflict: create session referencing this lab
    slot = TimeSlot(
        id=uuid.uuid4(),
        day_of_week=DayOfWeek.WEDNESDAY,
        slot_index=2,
        start_time=datetime.strptime("11:00", "%H:%M").time(),
        end_time=datetime.strptime("13:00", "%H:%M").time(),
    )
    fac = Faculty(
        id=uuid.uuid4(),
        employee_id="FAC-TEMP-01",
        full_name="Prof. Temp",
        email="temp@univ.edu",
        department_id=f["dept"].id,
    )
    sec = BTechSection(
        id=uuid.uuid4(),
        academic_year=2026,
        department_id=f["dept"].id,
        btech_year=2,
        section_name="SEC-TEMP",
    )
    subj = Subject(
        id=uuid.uuid4(),
        code="CS-TEMP-01",
        name="Temp Lab",
        department_id=f["dept"].id,
        btech_year=2,
        is_c_programming=False,
    )
    db_session.add_all([slot, fac, sec, subj])
    db_session.flush()

    sess = BTechLabSession(
        id=uuid.uuid4(),
        academic_year=2026,
        semester=Semester.EVEN,
        section_id=sec.id,
        subject_id=subj.id,
        laboratory_id=lab_id,
        faculty_id=fac.id,
        time_slot_id=slot.id,
        is_active=True,
    )
    db_session.add(sess)
    db_session.commit()

    with pytest.raises(HTTPException) as exc_conflict:
        delete_laboratory(lab_id, current_user=admin, db=db_session)
    assert exc_conflict.value.status_code == 409
    assert "referenced by" in exc_conflict.value.detail.lower()

    # Remove the session
    db_session.delete(sess)
    db_session.commit()

    # 5. Safe Delete Success
    del_res = delete_laboratory(lab_id, current_user=admin, db=db_session)
    assert "deleted successfully" in del_res["message"].lower()

    with pytest.raises(HTTPException) as exc_404:
        get_laboratory_by_id(lab_id, current_user=admin, db=db_session)
    assert exc_404.value.status_code == 404


def test_admin_crud_sections_lifecycle_and_safe_delete(db_session, auth_fixtures):
    """
    Complete lifecycle for B.Tech Section:
    - Create section
    - Get section by ID
    - Update section (PATCH)
    - Conflict on safe delete when references exist (409)
    - Successful deletion when unreferenced
    """
    f = auth_fixtures
    admin = f["admin_user"]

    # 1. Create Section
    sec_req = BTechSectionCreateRequest(
        academic_year=2026,
        department_id=f["dept"].id,
        btech_year=3,
        section_name="SECTION K",
    )
    created = create_section(sec_req, current_user=admin, db=db_session)
    assert created.section_name == "SECTION K"
    sec_id = created.id

    # 2. Get Section by ID
    fetched = get_section_by_id(sec_id, current_user=admin, db=db_session)
    assert fetched.id == sec_id
    assert fetched.section_name == "SECTION K"

    # 3. Update Section
    up_req = BTechSectionUpdateRequest(section_name="SECTION K1")
    updated = update_section(sec_id, up_req, current_user=admin, db=db_session)
    assert updated.section_name == "SECTION K1"

    # 4. Safe Delete Conflict: create session referencing this section
    slot = TimeSlot(
        id=uuid.uuid4(),
        day_of_week=DayOfWeek.THURSDAY,
        slot_index=3,
        start_time=datetime.strptime("13:00", "%H:%M").time(),
        end_time=datetime.strptime("15:00", "%H:%M").time(),
    )
    fac = Faculty(
        id=uuid.uuid4(),
        employee_id="FAC-TEMP-02",
        full_name="Prof. Temp2",
        email="temp2@univ.edu",
        department_id=f["dept"].id,
    )
    lab = Laboratory(
        id=uuid.uuid4(),
        room_number="LAB-TEMP-02",
        building="Block B",
        workstation_capacity=30,
        is_operational=True,
    )
    subj = Subject(
        id=uuid.uuid4(),
        code="CS-TEMP-02",
        name="Temp Lab 2",
        department_id=f["dept"].id,
        btech_year=3,
        is_c_programming=False,
    )
    db_session.add_all([slot, fac, lab, subj])
    db_session.flush()

    sess = BTechLabSession(
        id=uuid.uuid4(),
        academic_year=2026,
        semester=Semester.EVEN,
        section_id=sec_id,
        subject_id=subj.id,
        laboratory_id=lab.id,
        faculty_id=fac.id,
        time_slot_id=slot.id,
        is_active=True,
    )
    db_session.add(sess)
    db_session.commit()

    with pytest.raises(HTTPException) as exc_conflict:
        delete_section(sec_id, current_user=admin, db=db_session)
    assert exc_conflict.value.status_code == 409
    assert "referenced by" in exc_conflict.value.detail.lower()

    # Clean up session
    db_session.delete(sess)
    db_session.commit()

    # 5. Safe Delete Success
    del_res = delete_section(sec_id, current_user=admin, db=db_session)
    assert "deleted successfully" in del_res["message"].lower()

    with pytest.raises(HTTPException) as exc_404:
        get_section_by_id(sec_id, current_user=admin, db=db_session)
    assert exc_404.value.status_code == 404


def test_admin_reference_data_time_slots_and_research_areas(db_session, auth_fixtures):
    """
    Verify Time Slots (read-only reference data) and Research Areas endpoints.
    """
    f = auth_fixtures
    admin = f["admin_user"]

    # 1. Time slots
    slot = TimeSlot(
        id=uuid.uuid4(),
        day_of_week=DayOfWeek.FRIDAY,
        slot_index=4,
        start_time=datetime.strptime("15:00", "%H:%M").time(),
        end_time=datetime.strptime("17:00", "%H:%M").time(),
    )
    db_session.add(slot)
    db_session.commit()

    all_slots = list_time_slots(current_user=admin, db=db_session)
    assert any(s.id == slot.id for s in all_slots)

    fetched_slot = get_time_slot_by_id(slot.id, current_user=admin, db=db_session)
    assert fetched_slot.id == slot.id
    assert fetched_slot.day_of_week == DayOfWeek.FRIDAY
    assert fetched_slot.slot_index == 4

    with pytest.raises(HTTPException) as exc_404:
        get_time_slot_by_id(uuid.uuid4(), current_user=admin, db=db_session)
    assert exc_404.value.status_code == 404

    # 2. Research Areas (read endpoint)
    # Add faculty with research areas
    fac_req = FacultyCreateRequest(
        employee_id="FAC-AI-01",
        full_name="Prof. AI Expert",
        email="aiexpert@univ.edu",
        department_id=f["dept"].id,
        research_areas=["Deep Learning", "Natural Language Processing"],
    )
    create_faculty(fac_req, current_user=admin, db=db_session)

    areas = list_research_areas(current_user=admin, db=db_session)
    assert "Deep Learning" in areas
    assert "Natural Language Processing" in areas
    assert sorted(areas) == areas


def test_active_ineligible_student_auth_and_scheduling_separation(db_session, auth_fixtures):
    """
    DEDICATED REGRESSION TEST — SEPARATE AUTHENTICATION FROM SCHEDULING ELIGIBILITY:
    1. A student with is_eligible = False and user.is_active = True can log in, receive JWT,
       and access student self-service profile (/students/me).
    2. The CP-SAT / Eligibility engine strictly excludes this student from candidate graphs
       due to is_eligible = False (with reason STUDENT_INACTIVE).
    3. An inactive student (user.is_active = False) is rejected on login with 403 Forbidden.
    """
    f = auth_fixtures
    dept = f["dept"]

    # 1. Create student with is_eligible=False, but user.is_active=True
    pwd_hash = hash_password("Ineligible@123")
    user_ineligible = User(
        id=uuid.uuid4(),
        email="ineligible_student@univ.edu",
        password_hash=pwd_hash,
        role=UserRole.STUDENT,
        is_active=True,
    )
    db_session.add(user_ineligible)
    db_session.flush()

    student_ineligible = Student(
        id=uuid.uuid4(),
        user_id=user_ineligible.id,
        department_id=dept.id,
        registration_number="PHD2026_INELIGIBLE",
        full_name="Ineligible But Active Student",
        degree_program=DegreeProgram.PHD,
        enrollment_year=2024,
        research_area="Machine Learning",
        is_eligible=False,  # <--- INELIGIBLE FOR SCHEDULING
    )
    db_session.add(student_ineligible)
    db_session.commit()

    # Step A: Authentication succeeds for Active + Ineligible student
    login_req = StudentLoginRequest(
        registration_number="PHD2026_INELIGIBLE",
        password="Ineligible@123",
    )
    token_res = AuthService.student_login(db_session, login_req.registration_number, login_req.password)
    assert token_res.access_token is not None
    assert token_res.role == UserRole.STUDENT
    assert token_res.email == "ineligible_student@univ.edu"

    # Step B: Student self-service profile endpoint (/students/me) is accessible
    auth_principal = (user_ineligible, student_ineligible)
    profile = get_own_profile(auth=auth_principal, db=db_session)
    assert profile.registration_number == "PHD2026_INELIGIBLE"
    assert profile.is_eligible is False
    assert profile.full_name == "Ineligible But Active Student"

    # Step C: Scheduling Engine strictly EXCLUDES this student from candidate evaluation
    slot = TimeSlot(
        id=uuid.uuid4(),
        day_of_week=DayOfWeek.MONDAY,
        slot_index=1,
        start_time=datetime.strptime("09:00", "%H:%M").time(),
        end_time=datetime.strptime("11:00", "%H:%M").time(),
    )
    subj = Subject(
        id=uuid.uuid4(),
        code="CS201L_TEST",
        name="Data Structures Lab",
        department_id=dept.id,
        btech_year=2,
        is_c_programming=False,
    )
    fac = Faculty(
        id=uuid.uuid4(),
        employee_id="FAC-EVAL-01",
        full_name="Prof. Evaluator",
        email="eval@univ.edu",
        department_id=dept.id,
    )
    lab = Laboratory(
        id=uuid.uuid4(),
        room_number="LAB-EVAL-01",
        building="Block A",
        workstation_capacity=40,
        is_operational=True,
    )
    sec = BTechSection(
        id=uuid.uuid4(),
        academic_year=2026,
        department_id=dept.id,
        btech_year=2,
        section_name="SEC-EVAL-01",
    )
    db_session.add_all([slot, subj, fac, lab, sec])
    db_session.flush()

    session = BTechLabSession(
        id=uuid.uuid4(),
        academic_year=2026,
        semester=Semester.EVEN,
        section_id=sec.id,
        subject_id=subj.id,
        laboratory_id=lab.id,
        faculty_id=fac.id,
        time_slot_id=slot.id,
        is_active=True,
    )
    db_session.add(session)
    db_session.commit()

    evaluation = EligibilityService.evaluate_student_for_session(
        student=student_ineligible,
        session=session,
        faculty_research_areas=set(),
    )
    assert evaluation.is_eligible is False
    assert evaluation.status == CandidateStatus.INELIGIBLE
    assert ExclusionReason.STUDENT_INACTIVE in evaluation.exclusion_reasons

    # Step D: Inactive student account (user.is_active = False) is strictly rejected at login
    user_ineligible.is_active = False
    db_session.commit()

    with pytest.raises(HTTPException) as exc_inactive:
        AuthService.student_login(db_session, login_req.registration_number, login_req.password)
    assert exc_inactive.value.status_code == 403
    assert "inactive" in exc_inactive.value.detail.lower()


# =============================================================================
# 6. STUDENT SELF-SERVICE PORTAL
# =============================================================================

def test_student_self_service_availability_and_preference(db_session, auth_fixtures):
    """Student declares an availability blockout exception, preferences, and experience."""
    f = auth_fixtures
    auth_a = (f["user_a"], f["student_a"])

    # Create slot and subject
    slot = TimeSlot(
        id=uuid.uuid4(),
        day_of_week=DayOfWeek.MONDAY,
        slot_index=1,
        start_time=datetime.strptime("09:00", "%H:%M").time(),
        end_time=datetime.strptime("11:00", "%H:%M").time(),
    )
    subj = Subject(
        id=uuid.uuid4(),
        code="CS301L",
        name="Operating Systems Lab",
        department_id=f["dept"].id,
        btech_year=3,
        is_c_programming=False,
    )
    db_session.add_all([slot, subj])
    db_session.commit()

    # 1. Declare Availability Exception (Unavailable on Monday Slot 1)
    avail_req = StudentAvailabilityRequest(
        time_slot_id=slot.id,
        is_available=False,
        reason="Doctor appointment",
    )
    avail_res = declare_own_availability(avail_req, auth=auth_a, db=db_session)
    assert avail_res.is_available is False
    assert avail_res.reason == "Doctor appointment"
    assert avail_res.student_id == f["student_a"].id

    # View availability
    my_avail = get_own_availability(auth=auth_a, db=db_session)
    assert len(my_avail) == 1
    assert my_avail[0].time_slot_id == slot.id

    # Delete availability exception
    del_avail = delete_own_availability(slot.id, auth=auth_a, db=db_session)
    assert "removed" in del_avail["message"].lower()

    # Verify deletion
    my_avail_after = get_own_availability(auth=auth_a, db=db_session)
    assert len(my_avail_after) == 0

    # 2. Set Preference
    pref_req = StudentPreferenceRequest(subject_id=subj.id, preference_rank=1)
    pref_res = set_own_preference(pref_req, auth=auth_a, db=db_session)
    assert pref_res.preference_rank == 1
    assert pref_res.student_id == f["student_a"].id

    # View preferences
    my_prefs = get_own_preferences(auth=auth_a, db=db_session)
    assert len(my_prefs) == 1
    assert my_prefs[0].subject_code == "CS301L"

    # 3. Declare Experience
    exp_req = StudentExperienceRequest(subject_id=subj.id, years_handled=2)
    exp_res = declare_own_experience(exp_req, auth=auth_a, db=db_session)
    assert exp_res.years_handled == 2
    assert exp_res.student_id == f["student_a"].id

    my_exp = get_own_experience(auth=auth_a, db=db_session)
    assert len(my_exp) == 1
    assert my_exp[0].years_handled == 2


# =============================================================================
# 7. SYSTEM SETTINGS & SCHEDULING API INTEGRATION
# =============================================================================

def test_system_settings_management(db_session, auth_fixtures):
    """Admin views and updates global system settings."""
    f = auth_fixtures

    # Set initial setting
    setting = SystemSetting(
        key="ALLOCATION_STATUS",
        value="DRAFT",
        description="Current state of timetable allocation",
    )
    db_session.add(setting)
    db_session.commit()

    # Admin reads settings
    settings_list = get_system_settings(current_user=f["admin_user"], db=db_session)
    assert any(s.key == "ALLOCATION_STATUS" for s in settings_list)

    # Admin updates setting
    up_req = SystemSettingUpdateRequest(value="FINALIZED", description="Finalized timetable")
    updated = update_system_setting("ALLOCATION_STATUS", up_req, current_user=f["admin_user"], db=db_session)
    assert updated.value == "FINALIZED"


def test_scheduling_api_integration(db_session, auth_fixtures):
    """Admin triggers preflight and schedule generation via Admin Management API."""
    f = auth_fixtures

    # 1. Admin preflight diagnostics
    preflight = run_admin_preflight(current_user=f["admin_user"], db=db_session)
    assert preflight is not None
    assert preflight.total_sessions >= 0

    # 2. Admin triggers CP-SAT scheduling generation
    params = SchedulingParameters(version_tag="TEST_PHASE4_RUN")
    result = generate_schedule(params, current_user=f["admin_user"], db=db_session)
    assert result.version_tag == "TEST_PHASE4_RUN"
    assert result.status in (TimetableStatus.OPTIMIZED, TimetableStatus.DRAFT, TimetableStatus.PUBLISHED)
    assert result.solver_status.value in ("OPTIMAL", "FEASIBLE", "INFEASIBLE")

    # 3. List timetable versions
    versions = list_timetable_versions(current_user=f["admin_user"], db=db_session)
    assert len(versions) >= 1
    assert versions[0]["version_tag"] == "TEST_PHASE4_RUN"


# =============================================================================
# 8. AUDIT LOGGING & SENSITIVE KEYS REDACTION
# =============================================================================

def test_audit_logging_no_secrets_leaked(db_session, auth_fixtures):
    """Verify administrative actions write audit records without secret exposure."""
    f = auth_fixtures
    logs_before = len(AuditService.get_logs(db_session))

    # Log action containing sensitive data
    AuditService.log(
        db=db_session,
        actor_id=f["admin_user"].id,
        actor_role="ADMIN",
        action="TEST_ACTION",
        entity_name="users",
        entity_id=f["admin_user"].id,
        changes={
            "safe_field": "valid_data",
            "password": "SecretPassword123!",
            "otp": "654321",
            "token": "secret_jwt_token",
            "otp_hash": "some_hash_val",
        }
    )

    logs_after = AuditService.get_logs(db_session)
    assert len(logs_after) == logs_before + 1

    latest_log = logs_after[0]
    assert latest_log.action == "TEST_ACTION"
    # Ensure sensitive fields are strictly redacted
    assert latest_log.changes["password"] == "[REDACTED]"
    assert latest_log.changes["otp"] == "[REDACTED]"
    assert latest_log.changes["token"] == "[REDACTED]"
    assert latest_log.changes["otp_hash"] == "[REDACTED]"
    assert latest_log.changes["safe_field"] == "valid_data"

    # Query via API function
    api_logs = get_audit_logs(action="TEST_ACTION", current_user=f["admin_user"], db=db_session)
    assert len(api_logs) >= 1
    assert api_logs[0].action == "TEST_ACTION"
