import uuid
from datetime import time, datetime, timezone
import pytest
from fastapi import HTTPException
from sqlalchemy import select

from backend.app.db.base import Base
from backend.app.models.user import User, UserRole
from backend.app.models.academic import (
    Department, Faculty, FacultyResearchArea, Subject, Laboratory,
    BTechSection, TimeSlot, DayOfWeek
)
from backend.app.models.student import Student, DegreeProgram
from backend.app.models.preference import StudentAvailability
from backend.app.models.session import BTechLabSession, Semester, SourceType
from backend.app.models.timetable import (
    TimetableVersion, TimetableAssignment, TimetableConflict,
    TimetableStatus, ConflictCategory
)
from backend.app.models.system import AuditLog
from backend.app.services.manual_override_service import ManualOverrideService
from backend.app.services.export_service import ExportService
from backend.app.schemas.manual_override import (
    OverrideValidationRequest,
    ApplyOverrideRequest,
    RemoveAssignmentRequest,
)
from backend.app.api.v1.manual_override import (
    validate_timetable_override,
    apply_timetable_override,
    remove_timetable_assignment,
    list_session_candidates_for_override,
)
from backend.app.api.v1.student_portal import get_own_timetable


@pytest.fixture
def override_fixtures(db_session):
    admin_user = User(
        id=uuid.uuid4(),
        email="admin_override@univ.edu",
        role=UserRole.ADMIN,
        is_active=True,
    )
    student_user = User(
        id=uuid.uuid4(),
        email="student_override@univ.edu",
        role=UserRole.STUDENT,
        is_active=True,
    )
    db_session.add(admin_user)
    db_session.add(student_user)

    dept = Department(id=uuid.uuid4(), code="CSE", name="Computer Science and Engineering")
    db_session.add(dept)
    db_session.flush()

    fac1 = Faculty(
        id=uuid.uuid4(),
        employee_id="FAC01",
        full_name="Dr. Alan Turing",
        email="turing@univ.edu",
        department_id=dept.id,
    )
    fac2 = Faculty(
        id=uuid.uuid4(),
        employee_id="FAC02",
        full_name="Dr. Ada Lovelace",
        email="ada@univ.edu",
        department_id=dept.id,
    )
    fac3 = Faculty(
        id=uuid.uuid4(),
        employee_id="FAC03",
        full_name="Dr. Grace Hopper",
        email="hopper@univ.edu",
        department_id=dept.id,
    )
    db_session.add(fac1)
    db_session.add(fac2)
    db_session.add(fac3)

    # Faculty research areas
    db_session.add(FacultyResearchArea(id=uuid.uuid4(), faculty_id=fac1.id, research_area="Computer Systems"))
    db_session.add(FacultyResearchArea(id=uuid.uuid4(), faculty_id=fac2.id, research_area="Algorithms"))
    db_session.add(FacultyResearchArea(id=uuid.uuid4(), faculty_id=fac3.id, research_area="Compilers"))

    lab1 = Laboratory(id=uuid.uuid4(), room_number="LAB-101", building="CS Block", workstation_capacity=40, is_operational=True)
    lab2 = Laboratory(id=uuid.uuid4(), room_number="LAB-102", building="CS Block", workstation_capacity=40, is_operational=True)
    lab3 = Laboratory(id=uuid.uuid4(), room_number="LAB-103", building="CS Block", workstation_capacity=40, is_operational=True)
    db_session.add(lab1)
    db_session.add(lab2)
    db_session.add(lab3)

    # Subjects
    subj_yr1_c = Subject(id=uuid.uuid4(), code="CS101", name="C Programming Lab", department_id=dept.id, btech_year=1, is_c_programming=True)
    subj_yr1_non_c = Subject(id=uuid.uuid4(), code="CS102", name="Python Programming Lab", department_id=dept.id, btech_year=1, is_c_programming=False)
    subj_yr3 = Subject(id=uuid.uuid4(), code="CS301", name="Operating Systems Lab", department_id=dept.id, btech_year=3, is_c_programming=False)
    db_session.add(subj_yr1_c)
    db_session.add(subj_yr1_non_c)
    db_session.add(subj_yr3)

    # Section
    sec1 = BTechSection(id=uuid.uuid4(), academic_year=2026, department_id=dept.id, btech_year=1, section_name="A")
    sec2 = BTechSection(id=uuid.uuid4(), academic_year=2026, department_id=dept.id, btech_year=1, section_name="B")
    sec3 = BTechSection(id=uuid.uuid4(), academic_year=2026, department_id=dept.id, btech_year=3, section_name="A")
    db_session.add(sec1)
    db_session.add(sec2)
    db_session.add(sec3)

    # TimeSlots
    slot_mon1 = TimeSlot(id=uuid.uuid4(), day_of_week=DayOfWeek.MONDAY, slot_index=1, start_time=time(9, 0), end_time=time(11, 0))
    slot_mon2 = TimeSlot(id=uuid.uuid4(), day_of_week=DayOfWeek.MONDAY, slot_index=2, start_time=time(11, 0), end_time=time(13, 0))
    slot_tue1 = TimeSlot(id=uuid.uuid4(), day_of_week=DayOfWeek.TUESDAY, slot_index=1, start_time=time(9, 0), end_time=time(11, 0))
    db_session.add(slot_mon1)
    db_session.add(slot_mon2)
    db_session.add(slot_tue1)
    db_session.flush()

    # BTech Sessions
    sess_c1 = BTechLabSession(
        id=uuid.uuid4(), academic_year=2026, semester=Semester.ODD, section_id=sec1.id,
        subject_id=subj_yr1_c.id, laboratory_id=lab1.id, faculty_id=fac1.id, time_slot_id=slot_mon1.id,
        is_active=True, source_type=SourceType.CSV_IMPORT
    )
    sess_c2 = BTechLabSession(
        id=uuid.uuid4(), academic_year=2026, semester=Semester.ODD, section_id=sec2.id,
        subject_id=subj_yr1_c.id, laboratory_id=lab2.id, faculty_id=fac3.id, time_slot_id=slot_mon1.id,
        is_active=True, source_type=SourceType.CSV_IMPORT
    )
    sess_yr3 = BTechLabSession(
        id=uuid.uuid4(), academic_year=2026, semester=Semester.ODD, section_id=sec3.id,
        subject_id=subj_yr3.id, laboratory_id=lab3.id, faculty_id=fac2.id, time_slot_id=slot_mon1.id,
        is_active=True, source_type=SourceType.CSV_IMPORT
    )
    sess_inactive = BTechLabSession(
        id=uuid.uuid4(), academic_year=2026, semester=Semester.ODD, section_id=sec1.id,
        subject_id=subj_yr1_c.id, laboratory_id=lab1.id, faculty_id=fac1.id, time_slot_id=slot_tue1.id,
        is_active=False, source_type=SourceType.CSV_IMPORT
    )
    db_session.add(sess_c1)
    db_session.add(sess_c2)
    db_session.add(sess_yr3)
    db_session.add(sess_inactive)

    # Students
    # M.Tech student 1 (Active, Systems area)
    mtech_user1 = User(id=uuid.uuid4(), email="mtech1@univ.edu", role=UserRole.STUDENT, is_active=True)
    mtech_stud1 = Student(
        id=uuid.uuid4(), user_id=mtech_user1.id, department_id=dept.id,
        registration_number="2026MTECH01", full_name="Rohan Verma",
        degree_program=DegreeProgram.MTECH, enrollment_year=2026,
        is_eligible=True, research_area="Computer Systems", guide_faculty_id=fac1.id
    )
    # M.Tech student 2 (Active)
    mtech_user2 = User(id=uuid.uuid4(), email="mtech2@univ.edu", role=UserRole.STUDENT, is_active=True)
    mtech_stud2 = Student(
        id=uuid.uuid4(), user_id=mtech_user2.id, department_id=dept.id,
        registration_number="2026MTECH02", full_name="Sneha Rao",
        degree_program=DegreeProgram.MTECH, enrollment_year=2026,
        is_eligible=True, research_area="Algorithms"
    )
    # M.Tech student 3 (Inactive)
    mtech_user3 = User(id=uuid.uuid4(), email="mtech3@univ.edu", role=UserRole.STUDENT, is_active=True)
    mtech_stud3 = Student(
        id=uuid.uuid4(), user_id=mtech_user3.id, department_id=dept.id,
        registration_number="2026MTECH03", full_name="Vikram Seth",
        degree_program=DegreeProgram.MTECH, enrollment_year=2026,
        is_eligible=False, research_area="Systems"
    )
    # Ph.D. student 1 (Active)
    phd_user1 = User(id=uuid.uuid4(), email="phd1@univ.edu", role=UserRole.STUDENT, is_active=True)
    phd_stud1 = Student(
        id=uuid.uuid4(), user_id=phd_user1.id, department_id=dept.id,
        registration_number="2026PHD01", full_name="Dr. Candidate Ananya",
        degree_program=DegreeProgram.PHD, enrollment_year=2024,
        is_eligible=True, research_area="Algorithms", guide_faculty_id=fac2.id
    )

    db_session.add_all([mtech_user1, mtech_stud1, mtech_user2, mtech_stud2, mtech_user3, mtech_stud3, phd_user1, phd_stud1])

    # Availability: mtech_stud2 is explicitly unavailable at slot_mon1
    avail_ex = StudentAvailability(
        id=uuid.uuid4(), student_id=mtech_stud2.id, time_slot_id=slot_mon1.id,
        is_available=False, reason="Attending Research Seminar"
    )
    db_session.add(avail_ex)

    # Initial Timetable Version (v1.0)
    version = TimetableVersion(
        id=uuid.uuid4(), version_tag="v1.0", status=TimetableStatus.OPTIMIZED,
        total_sessions=3, assigned_sessions=2, unassigned_sessions=1,
        objective_score=100.0, execution_time_ms=120,
        created_at=datetime.now(timezone.utc)
    )
    db_session.add(version)
    db_session.flush()

    # Initial Assignment 1: sess_c1 assigned to mtech_stud1
    asgn1 = TimetableAssignment(
        id=uuid.uuid4(), version_id=version.id, session_id=sess_c1.id,
        student_id=mtech_stud1.id, is_manual_override=False, score_contribution=10.0
    )
    # Initial Assignment 2: sess_yr3 assigned to phd_stud1
    asgn2 = TimetableAssignment(
        id=uuid.uuid4(), version_id=version.id, session_id=sess_yr3.id,
        student_id=phd_stud1.id, is_manual_override=False, score_contribution=10.0
    )
    # Initial Conflict: sess_c2 unassigned
    conf1 = TimetableConflict(
        id=uuid.uuid4(), version_id=version.id, session_id=sess_c2.id,
        conflict_category=ConflictCategory.C, diagnostic_message="Eligible students have overlapping assignments"
    )
    db_session.add_all([asgn1, asgn2, conf1])
    db_session.commit()

    return {
        "admin": admin_user,
        "student": student_user,
        "version": version,
        "sess_c1": sess_c1,
        "sess_c2": sess_c2,
        "sess_yr3": sess_yr3,
        "sess_inactive": sess_inactive,
        "mtech_stud1": mtech_stud1,
        "mtech_stud2": mtech_stud2,
        "mtech_stud3": mtech_stud3,
        "phd_stud1": phd_stud1,
        "slot_mon1": slot_mon1,
        "slot_mon2": slot_mon2,
    }


def test_database_schema_strictly_21_tables():
    """Verify that the database schema is strictly locked at 21 tables."""
    assert len(Base.metadata.tables) == 21, f"Expected 21 tables, found {len(Base.metadata.tables)}"


def test_override_authorization(override_fixtures, db_session):
    """Verify role authorization for manual override endpoints."""
    fixtures = override_fixtures
    req = OverrideValidationRequest(
        session_id=fixtures["sess_c1"].id,
        proposed_student_id=fixtures["mtech_stud1"].id,
    )

    # 1. Admin allowed
    res = validate_timetable_override(
        version_id=fixtures["version"].id,
        payload=req,
        current_user=fixtures["admin"],
        db=db_session,
    )
    assert res.valid is True

    # 2. Student user blocked by dependency (require_admin raises 403)
    from backend.app.api.deps import require_admin
    with pytest.raises(HTTPException) as exc_info:
        require_admin(current_user=fixtures["student"])
    assert exc_info.value.status_code == 403


def test_override_session_validity(override_fixtures, db_session):
    """Verify session existence and active status in base schedule."""
    fixtures = override_fixtures

    # Non-existent session -> 404
    fake_sess_id = uuid.uuid4()
    with pytest.raises(HTTPException) as exc_info:
        ManualOverrideService.validate_override(
            db=db_session,
            version_id=fixtures["version"].id,
            session_id=fake_sess_id,
            proposed_student_id=fixtures["mtech_stud1"].id,
        )
    assert exc_info.value.status_code == 404

    # Inactive session in base schedule -> Category F violation
    res = ManualOverrideService.validate_override(
        db=db_session,
        version_id=fixtures["version"].id,
        session_id=fixtures["sess_inactive"].id,
        proposed_student_id=fixtures["mtech_stud1"].id,
    )
    assert res.valid is False
    assert res.conflict_category == ConflictCategory.F


def test_override_student_inactive(override_fixtures, db_session):
    """Verify inactive/ineligible student is rejected under Category A."""
    fixtures = override_fixtures
    res = ManualOverrideService.validate_override(
        db=db_session,
        version_id=fixtures["version"].id,
        session_id=fixtures["sess_c1"].id,
        proposed_student_id=fixtures["mtech_stud3"].id,  # is_eligible = False
    )
    assert res.valid is False
    assert res.conflict_category == ConflictCategory.A
    assert "STUDENT_INACTIVE" in res.exclusion_reasons


def test_override_degree_year_hard_constraint(override_fixtures, db_session):
    """Verify strict degree & curricular year scope rules."""
    fixtures = override_fixtures

    # 1. M.Tech assigned to Year 3 Lab -> REJECTED (Category A)
    res_mtech_yr3 = ManualOverrideService.validate_override(
        db=db_session,
        version_id=fixtures["version"].id,
        session_id=fixtures["sess_yr3"].id,
        proposed_student_id=fixtures["mtech_stud1"].id,
    )
    assert res_mtech_yr3.valid is False
    assert res_mtech_yr3.conflict_category == ConflictCategory.A
    assert "WRONG_DEGREE_OR_YEAR" in res_mtech_yr3.exclusion_reasons

    # 2. Ph.D. assigned to Year 1 C Programming Lab -> REJECTED (Category A)
    res_phd_yr1 = ManualOverrideService.validate_override(
        db=db_session,
        version_id=fixtures["version"].id,
        session_id=fixtures["sess_c1"].id,
        proposed_student_id=fixtures["phd_stud1"].id,
    )
    assert res_phd_yr1.valid is False
    assert res_phd_yr1.conflict_category == ConflictCategory.A
    assert "WRONG_DEGREE_OR_YEAR" in res_phd_yr1.exclusion_reasons

    # 3. Ph.D. assigned to Year 3 Lab -> VALID!
    res_phd_yr3 = ManualOverrideService.validate_override(
        db=db_session,
        version_id=fixtures["version"].id,
        session_id=fixtures["sess_yr3"].id,
        proposed_student_id=fixtures["phd_stud1"].id,
    )
    assert res_phd_yr3.valid is True


def test_override_exception_based_availability(override_fixtures, db_session):
    """Verify exception-based availability hard constraint (missing = Available, False = Unavailable)."""
    fixtures = override_fixtures

    # mtech_stud2 has explicit is_available=False for slot_mon1 (sess_c1)
    res_unavail = ManualOverrideService.validate_override(
        db=db_session,
        version_id=fixtures["version"].id,
        session_id=fixtures["sess_c1"].id,
        proposed_student_id=fixtures["mtech_stud2"].id,
    )
    assert res_unavail.valid is False
    assert res_unavail.conflict_category == ConflictCategory.B
    assert "STUDENT_UNAVAILABLE" in res_unavail.exclusion_reasons
    assert "Attending Research Seminar" in res_unavail.message


def test_override_time_slot_overlap_constraint(override_fixtures, db_session):
    """Verify time slot overlap hard constraint within a timetable version."""
    fixtures = override_fixtures
    # In version v1.0, mtech_stud1 is already assigned to sess_c1 at slot_mon1.
    # sess_c2 also takes place at slot_mon1.
    # Attempting to assign mtech_stud1 to sess_c2 in the same version must fail with Category C.
    res_overlap = ManualOverrideService.validate_override(
        db=db_session,
        version_id=fixtures["version"].id,
        session_id=fixtures["sess_c2"].id,
        proposed_student_id=fixtures["mtech_stud1"].id,
    )
    assert res_overlap.valid is False
    assert res_overlap.conflict_category == ConflictCategory.C
    assert "TIME_SLOT_OVERLAP" in res_overlap.exclusion_reasons
    assert res_overlap.conflicting_assignment is not None
    assert res_overlap.conflicting_assignment["session_id"] == str(fixtures["sess_c1"].id)


def test_apply_override_non_destructive_cloning(override_fixtures, db_session):
    """
    Verify that applying an override:
    1. Does NOT mutate the source version.
    2. Creates a new revision with tag '{tag}-rev1'.
    3. Sets is_manual_override=True on the modified assignment.
    4. Copies unaffected assignments and conflicts.
    5. Records an AuditLog entry.
    """
    fixtures = override_fixtures
    orig_version_id = fixtures["version"].id
    orig_version_tag = fixtures["version"].version_tag

    # Assign mtech_stud1 to sess_c1 (or a new student)
    # We create a new active M.Tech student who is available and not overlapping
    mtech_user_new = User(id=uuid.uuid4(), email="mtech_new@univ.edu", role=UserRole.STUDENT, is_active=True)
    mtech_stud_new = Student(
        id=uuid.uuid4(), user_id=mtech_user_new.id, department_id=fixtures["mtech_stud1"].department_id,
        registration_number="2026MTECH99", full_name="Arjun Reddy",
        degree_program=DegreeProgram.MTECH, enrollment_year=2026,
        is_eligible=True, research_area="Systems"
    )
    db_session.add_all([mtech_user_new, mtech_stud_new])
    db_session.commit()

    # Apply override to sess_c1 replacing mtech_stud1 with mtech_stud_new
    res = apply_timetable_override(
        version_id=orig_version_id,
        payload=ApplyOverrideRequest(
            session_id=fixtures["sess_c1"].id,
            proposed_student_id=mtech_stud_new.id,
            reason="Guide requested swap for research alignment",
        ),
        current_user=fixtures["admin"],
        db=db_session,
    )

    assert res.success is True
    assert res.new_version_tag == "v1.0-rev1"
    assert res.is_manual_override is True

    # 1. Source version remains intact and transitions to ARCHIVED
    db_session.expire_all()
    orig_v = db_session.get(TimetableVersion, orig_version_id)
    assert orig_v.version_tag == "v1.0"
    assert orig_v.status == TimetableStatus.ARCHIVED
    assert orig_v.assigned_sessions == 2

    # Check original assignment still points to mtech_stud1 with is_manual_override=False
    orig_asgn = db_session.execute(
        select(TimetableAssignment).where(
            TimetableAssignment.version_id == orig_version_id,
            TimetableAssignment.session_id == fixtures["sess_c1"].id,
        )
    ).scalar_one()
    assert orig_asgn.student_id == fixtures["mtech_stud1"].id
    assert orig_asgn.is_manual_override is False

    # 2. New version created with active status
    new_v = db_session.get(TimetableVersion, res.new_version_id)
    assert new_v is not None
    assert new_v.version_tag == "v1.0-rev1"
    assert new_v.status == TimetableStatus.OPTIMIZED

    # Check new assignment points to mtech_stud_new with is_manual_override=True
    new_asgn = db_session.execute(
        select(TimetableAssignment).where(
            TimetableAssignment.version_id == new_v.id,
            TimetableAssignment.session_id == fixtures["sess_c1"].id,
        )
    ).scalar_one()
    assert new_asgn.student_id == mtech_stud_new.id
    assert new_asgn.is_manual_override is True

    # 3. Unaffected assignment (sess_yr3 -> phd_stud1) cloned properly
    other_asgn = db_session.execute(
        select(TimetableAssignment).where(
            TimetableAssignment.version_id == new_v.id,
            TimetableAssignment.session_id == fixtures["sess_yr3"].id,
        )
    ).scalar_one()
    assert other_asgn.student_id == fixtures["phd_stud1"].id

    # 4. Audit Log entry recorded
    audit_entry = db_session.execute(
        select(AuditLog).where(
            AuditLog.entity_id == new_v.id,
            AuditLog.action == "MANUAL_TIMETABLE_OVERRIDE",
        )
    ).scalar_one_or_none()
    assert audit_entry is not None
    assert audit_entry.actor_id == fixtures["admin"].id
    assert audit_entry.actor_role == "ADMIN"
    assert audit_entry.changes["source_version_tag"] == "v1.0"
    assert audit_entry.changes["new_version_tag"] == "v1.0-rev1"
    assert audit_entry.changes["reason"] == "Guide requested swap for research alignment"


def test_apply_override_unassignment_removal(override_fixtures, db_session):
    """
    Verify that unassigning/removing a TA:
    1. Creates a new revision without the assignment.
    2. Inserts a diagnostic conflict record for the unassigned session.
    3. Updates assigned and unassigned session counts.
    4. Records an AuditLog entry.
    """
    fixtures = override_fixtures
    orig_version_id = fixtures["version"].id

    res = remove_timetable_assignment(
        version_id=orig_version_id,
        payload=RemoveAssignmentRequest(
            session_id=fixtures["sess_c1"].id,
            reason="TA resigned from teaching duties",
        ),
        current_user=fixtures["admin"],
        db=db_session,
    )

    assert res.success is True
    assert res.student_id is None
    assert res.assigned_sessions == 1
    assert res.unassigned_sessions == 2

    # New version has no assignment for sess_c1
    new_asgn = db_session.execute(
        select(TimetableAssignment).where(
            TimetableAssignment.version_id == res.new_version_id,
            TimetableAssignment.session_id == fixtures["sess_c1"].id,
        )
    ).scalar_one_or_none()
    assert new_asgn is None

    # New version has a conflict record for sess_c1
    new_conf = db_session.execute(
        select(TimetableConflict).where(
            TimetableConflict.version_id == res.new_version_id,
            TimetableConflict.session_id == fixtures["sess_c1"].id,
        )
    ).scalar_one_or_none()
    assert new_conf is not None
    assert new_conf.conflict_category == ConflictCategory.E
    assert "TA resigned" in new_conf.diagnostic_message

    # Audit log recorded
    audit_entry = db_session.execute(
        select(AuditLog).where(
            AuditLog.entity_id == res.new_version_id,
            AuditLog.action == "MANUAL_TIMETABLE_REMOVAL",
        )
    ).scalar_one_or_none()
    assert audit_entry is not None
    assert audit_entry.changes["previous_student_id"] == str(fixtures["mtech_stud1"].id)


def test_session_candidates_for_override_query(override_fixtures, db_session):
    """Verify candidates list query with hard constraint evaluations and hints."""
    fixtures = override_fixtures
    result = list_session_candidates_for_override(
        version_id=fixtures["version"].id,
        session_id=fixtures["sess_c1"].id,
        current_user=fixtures["admin"],
        db=db_session,
    )

    assert result.session_id == fixtures["sess_c1"].id
    assert result.canonical_btech_year == 1
    assert result.current_assigned_student_id == fixtures["mtech_stud1"].id

    candidate_ids = {c.student_id: c for c in result.candidates}

    # mtech_stud1: Eligible & Available (currently assigned)
    c1 = candidate_ids[fixtures["mtech_stud1"].id]
    assert c1.is_eligible is True
    assert c1.is_available is True
    assert c1.guide_matched is True  # Turing is guide!
    assert c1.domain_matched is True  # Systems matches faculty area!

    # mtech_stud2: Eligible but Unavailable at slot_mon1
    c2 = candidate_ids[fixtures["mtech_stud2"].id]
    assert c2.is_eligible is True
    assert c2.is_available is False
    assert c2.can_assign is False

    # phd_stud1: Ineligible for 1st Year C Programming Lab
    c_phd = candidate_ids[fixtures["phd_stud1"].id]
    assert c_phd.is_eligible is False
    assert c_phd.can_assign is False


def test_revised_version_document_exports(override_fixtures, db_session):
    """Verify that PDF and Excel exports work seamlessly and isolately on revised versions."""
    fixtures = override_fixtures

    # Apply override to create rev1
    res = ManualOverrideService.apply_override(
        db=db_session,
        version_id=fixtures["version"].id,
        session_id=fixtures["sess_c1"].id,
        proposed_student_id=None,
        reason="Test export on revision",
        actor_id=fixtures["admin"].id,
    )
    rev_version_id = res.new_version_id

    # Timetable PDF
    pdf_buf = ExportService.generate_timetable_pdf(db=db_session, version_id=rev_version_id)
    assert pdf_buf.startswith(b"%PDF")

    # Timetable Excel
    xlsx_buf = ExportService.generate_timetable_excel(db=db_session, version_id=rev_version_id)
    assert xlsx_buf[:2] == b"PK"

    # Diagnostics PDF
    diag_pdf_buf = ExportService.generate_diagnostics_pdf(db=db_session, version_id=rev_version_id)
    assert diag_pdf_buf.startswith(b"%PDF")

    # Diagnostics Excel
    diag_xlsx_buf = ExportService.generate_diagnostics_excel(db=db_session, version_id=rev_version_id)
    assert diag_xlsx_buf[:2] == b"PK"


# =============================================================================
# PHASE 7.1 STALE-VERSION & CONCURRENCY PROTECTION TESTS
# =============================================================================

def test_stale_source_override_rejected(override_fixtures, db_session):
    """
    Test 1 — Stale source rejected:
    1. Create source version V (v1.0).
    2. Apply valid override to V -> V-rev1 created.
    3. Attempt another override targeting V.
    4. Assert HTTP 409 Conflict with clear diagnostic message.
    5. Assert no v1.0-rev2 created.
    6. Assert V-rev1 remains unchanged.
    """
    fixtures = override_fixtures
    orig_version_id = fixtures["version"].id

    # 1. Apply valid override to V creating v1.0-rev1
    res1 = ManualOverrideService.apply_override(
        db=db_session,
        version_id=orig_version_id,
        session_id=fixtures["sess_c1"].id,
        proposed_student_id=None,
        reason="Initial TA removal",
        actor_id=fixtures["admin"].id,
    )
    assert res1.new_version_tag == "v1.0-rev1"
    rev1_id = res1.new_version_id

    # 2. Attempt another override using stale version V
    with pytest.raises(HTTPException) as exc_info:
        ManualOverrideService.apply_override(
            db=db_session,
            version_id=orig_version_id,
            session_id=fixtures["sess_c2"].id,
            proposed_student_id=fixtures["mtech_stud1"].id,
            reason="Attempt override on stale source",
            actor_id=fixtures["admin"].id,
        )
    assert exc_info.value.status_code == 409
    assert "The timetable version is stale; a newer revision already exists" in exc_info.value.detail

    # 3. Assert no v1.0-rev2 was created
    rev2_check = db_session.execute(
        select(TimetableVersion).where(TimetableVersion.version_tag == "v1.0-rev2")
    ).scalar_one_or_none()
    assert rev2_check is None

    # 4. Assert V-rev1 remains unchanged
    rev1 = db_session.get(TimetableVersion, rev1_id)
    assert rev1.version_tag == "v1.0-rev1"
    assert rev1.assigned_sessions == 1


def test_latest_revision_head_remains_usable(override_fixtures, db_session):
    """
    Test 2 — Latest revision head remains usable:
    1. Base version V (v1.0).
    2. Create V-rev1 from V.
    3. Apply another valid override using V-rev1.
    4. Assert V-rev2 is created successfully.
    5. Assert V-rev2 contains the state from V-rev1 plus the new change.
    """
    fixtures = override_fixtures
    orig_version_id = fixtures["version"].id

    # Create V-rev1 (unassign sess_c1)
    res1 = ManualOverrideService.apply_override(
        db=db_session,
        version_id=orig_version_id,
        session_id=fixtures["sess_c1"].id,
        proposed_student_id=None,
        reason="First modification",
        actor_id=fixtures["admin"].id,
    )
    assert res1.new_version_tag == "v1.0-rev1"
    rev1_id = res1.new_version_id

    # Apply second override using V-rev1 as source (assign mtech_stud1 to sess_c2)
    res2 = ManualOverrideService.apply_override(
        db=db_session,
        version_id=rev1_id,
        session_id=fixtures["sess_c2"].id,
        proposed_student_id=fixtures["mtech_stud1"].id,
        reason="Second modification on latest revision head",
        actor_id=fixtures["admin"].id,
    )
    assert res2.new_version_tag == "v1.0-rev2"
    rev2_id = res2.new_version_id

    # Assert V-rev2 contains changes from V-rev1 (sess_c1 unassigned) AND new change (sess_c2 assigned to mtech_stud1)
    db_session.expire_all()
    v_rev2_asgn1 = db_session.execute(
        select(TimetableAssignment).where(
            TimetableAssignment.version_id == rev2_id,
            TimetableAssignment.session_id == fixtures["sess_c1"].id,
        )
    ).scalar_one_or_none()
    assert v_rev2_asgn1 is None  # Inherited unassigned state from rev1

    v_rev2_asgn2 = db_session.execute(
        select(TimetableAssignment).where(
            TimetableAssignment.version_id == rev2_id,
            TimetableAssignment.session_id == fixtures["sess_c2"].id,
        )
    ).scalar_one()
    assert v_rev2_asgn2.student_id == fixtures["mtech_stud1"].id
    assert v_rev2_asgn2.is_manual_override is True

    # Assert V-rev1 is now ARCHIVED and V-rev2 is OPTIMIZED
    v_rev1 = db_session.get(TimetableVersion, rev1_id)
    v_rev2 = db_session.get(TimetableVersion, rev2_id)
    assert v_rev1.status == TimetableStatus.ARCHIVED
    assert v_rev2.status == TimetableStatus.OPTIMIZED


def test_concurrent_stale_protection(override_fixtures, db_session):
    """
    Test 3 — Concurrent / Stale protection:
    Two override attempts targeting the exact same source version.
    One succeeds, the other receives HTTP 409 safely without creating a silent fork.
    """
    fixtures = override_fixtures
    orig_version_id = fixtures["version"].id

    # Attempt 1 succeeds
    res1 = ManualOverrideService.apply_override(
        db=db_session,
        version_id=orig_version_id,
        session_id=fixtures["sess_c1"].id,
        proposed_student_id=None,
        reason="First concurrent attempt",
        actor_id=fixtures["admin"].id,
    )
    assert res1.success is True

    # Attempt 2 targeting the same original source version fails with 409
    with pytest.raises(HTTPException) as exc_info:
        ManualOverrideService.apply_override(
            db=db_session,
            version_id=orig_version_id,
            session_id=fixtures["sess_yr3"].id,
            proposed_student_id=fixtures["phd_stud1"].id,
            reason="Second concurrent attempt on same source",
            actor_id=fixtures["admin"].id,
        )
    assert exc_info.value.status_code == 409
    assert "stale" in exc_info.value.detail.lower()


# =============================================================================
# PHASE 7.1 STUDENT PORTAL REVISION VISIBILITY TESTS
# =============================================================================

def test_student_portal_revised_assignment_visible(override_fixtures, db_session):
    """
    Test 4 — Revised assignment visible to replacement student:
    1. Create optimized source timetable with sess_c1 assigned to student A (mtech_stud1).
    2. Create manual revision replacing student A with student B (mtech_stud_b).
    3. Call GET /api/v1/students/me/timetable as student B.
    4. Assert the revised session is present for student B.
    """
    fixtures = override_fixtures
    dept = fixtures["sess_c1"].subject.department

    # Create replacement student B
    user_b = User(id=uuid.uuid4(), email="student_b@univ.edu", role=UserRole.STUDENT, is_active=True)
    stud_b = Student(
        id=uuid.uuid4(), user_id=user_b.id, department_id=dept.id,
        registration_number="2026MTECH_B", full_name="Student B",
        degree_program=DegreeProgram.MTECH, enrollment_year=2026,
        is_eligible=True, research_area="Computer Systems"
    )
    db_session.add_all([user_b, stud_b])
    db_session.commit()

    # Admin applies override replacing student A with student B
    res = ManualOverrideService.apply_override(
        db=db_session,
        version_id=fixtures["version"].id,
        session_id=fixtures["sess_c1"].id,
        proposed_student_id=stud_b.id,
        reason="Reassigned to Student B",
        actor_id=fixtures["admin"].id,
    )
    assert res.success is True

    # Student B queries their timetable without passing version_id
    timetable_b = get_own_timetable(
        version_id=None,
        auth=(user_b, stud_b),
        db=db_session,
    )

    # Assert student B sees the newly assigned session
    session_ids_b = [a.session_id for a in timetable_b]
    assert fixtures["sess_c1"].id in session_ids_b
    assert len(timetable_b) == 1
    assert timetable_b[0].is_manual_override is True


def test_student_portal_previous_assignment_removed(override_fixtures, db_session):
    """
    Test 5 — Previous assignment removed for superseded student:
    Calling GET /api/v1/students/me/timetable as previous student A
    demonstrates that the reassigned session is no longer present.
    """
    fixtures = override_fixtures
    dept = fixtures["sess_c1"].subject.department

    # Create student B
    user_b = User(id=uuid.uuid4(), email="student_b2@univ.edu", role=UserRole.STUDENT, is_active=True)
    stud_b = Student(
        id=uuid.uuid4(), user_id=user_b.id, department_id=dept.id,
        registration_number="2026MTECH_B2", full_name="Student B2",
        degree_program=DegreeProgram.MTECH, enrollment_year=2026,
        is_eligible=True, research_area="Computer Systems"
    )
    db_session.add_all([user_b, stud_b])
    db_session.commit()

    # Reassign sess_c1 away from student A (mtech_stud1) to student B
    ManualOverrideService.apply_override(
        db=db_session,
        version_id=fixtures["version"].id,
        session_id=fixtures["sess_c1"].id,
        proposed_student_id=stud_b.id,
        reason="Reassignment away from A",
        actor_id=fixtures["admin"].id,
    )

    # Student A queries their timetable without version_id
    stud_a = fixtures["mtech_stud1"]
    timetable_a = get_own_timetable(
        version_id=None,
        auth=(stud_a.user, stud_a),
        db=db_session,
    )

    # Assert sess_c1 is NOT present for student A
    session_ids_a = [a.session_id for a in timetable_a]
    assert fixtures["sess_c1"].id not in session_ids_a


def test_student_portal_latest_revision_selected_automatically(override_fixtures, db_session):
    """
    Test 6 — Latest revision is selected automatically without client knowing revision UUID:
    Calling endpoint without version_id returns the latest revision head.
    """
    fixtures = override_fixtures

    # Apply override (unassign sess_c1)
    res = ManualOverrideService.apply_override(
        db=db_session,
        version_id=fixtures["version"].id,
        session_id=fixtures["sess_c1"].id,
        proposed_student_id=None,
        reason="Unassign for test 6",
        actor_id=fixtures["admin"].id,
    )

    # Student (phd_stud1) queries timetable without version_id
    phd_stud = fixtures["phd_stud1"]
    timetable = get_own_timetable(
        version_id=None,
        auth=(phd_stud.user, phd_stud),
        db=db_session,
    )

    # Verify assignments returned are from the new revision
    assert len(timetable) == 1
    assert timetable[0].session_id == fixtures["sess_yr3"].id


def test_student_portal_historical_version_accessible(override_fixtures, db_session):
    """
    Test 7 — Historical version remains accessible via explicit version_id:
    Requesting the original historical version returns its historical assignments.
    """
    fixtures = override_fixtures
    orig_v_id = fixtures["version"].id
    stud_a = fixtures["mtech_stud1"]

    # Reassign sess_c1 away from student A
    res = ManualOverrideService.apply_override(
        db=db_session,
        version_id=orig_v_id,
        session_id=fixtures["sess_c1"].id,
        proposed_student_id=None,
        reason="Remove from A",
        actor_id=fixtures["admin"].id,
    )

    # Default query -> empty (not in current revision)
    current_tt = get_own_timetable(
        version_id=None,
        auth=(stud_a.user, stud_a),
        db=db_session,
    )
    assert len(current_tt) == 0

    # Explicit historical version query -> returns historical assignment
    hist_tt = get_own_timetable(
        version_id=orig_v_id,
        auth=(stud_a.user, stud_a),
        db=db_session,
    )
    assert len(hist_tt) == 1
    assert hist_tt[0].session_id == fixtures["sess_c1"].id


def test_student_portal_idor_isolation(override_fixtures, db_session):
    """
    Test 8 — Student IDOR isolation:
    Student B's authenticated request never returns Student A's assignments.
    """
    fixtures = override_fixtures
    stud_a = fixtures["mtech_stud1"]
    dept = fixtures["sess_c1"].subject.department

    # Create student B
    user_b = User(id=uuid.uuid4(), email="student_idor@univ.edu", role=UserRole.STUDENT, is_active=True)
    stud_b = Student(
        id=uuid.uuid4(), user_id=user_b.id, department_id=dept.id,
        registration_number="2026MTECH_IDOR", full_name="Student IDOR",
        degree_program=DegreeProgram.MTECH, enrollment_year=2026,
        is_eligible=True, research_area="Systems"
    )
    db_session.add_all([user_b, stud_b])
    db_session.commit()

    # Student B queries their timetable
    timetable_b = get_own_timetable(
        version_id=None,
        auth=(user_b, stud_b),
        db=db_session,
    )
    # Student B has no assignments in version v1.0
    assert len(timetable_b) == 0
    for a in timetable_b:
        assert a.student_id != stud_a.id
