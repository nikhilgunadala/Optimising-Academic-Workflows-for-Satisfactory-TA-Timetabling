from datetime import time
import pytest

from backend.app.models import (
    Department, Faculty, Subject, Laboratory, BTechSection,
    TimeSlot, DayOfWeek, Student, DegreeProgram, BTechLabSession,
    Semester, SourceType, StudentAvailability, ConflictCategory
)
from backend.app.services.preflight_service import PreflightService
from backend.app.services.synthetic_data_service import SyntheticDataService
from tests.test_eligibility import create_test_student


@pytest.fixture
def preflight_setup(db_session):
    """Base setup for preflight diagnostic tests."""
    dept = Department(code="CSE", name="Computer Science")
    db_session.add(dept)
    db_session.flush()

    fac = Faculty(department_id=dept.id, employee_id="FAC-PF-01", full_name="Dr. Preflight", email="pf@univ.edu")
    lab = Laboratory(room_number="LAB-PF-1", building="North Wing", workstation_capacity=45)
    subj_c = Subject(code="CS101L", name="C Lab", department_id=dept.id, btech_year=1, is_c_programming=True)
    subj_ds = Subject(code="CS201L", name="DS Lab", department_id=dept.id, btech_year=2, is_c_programming=False)
    sec1 = BTechSection(academic_year=2026, department_id=dept.id, btech_year=1, section_name="Sec-1")
    sec2 = BTechSection(academic_year=2026, department_id=dept.id, btech_year=2, section_name="Sec-2")
    slot1 = TimeSlot(day_of_week=DayOfWeek.MONDAY, slot_index=1, start_time=time(9, 0), end_time=time(11, 0))
    slot2 = TimeSlot(day_of_week=DayOfWeek.TUESDAY, slot_index=2, start_time=time(11, 0), end_time=time(13, 0))

    db_session.add_all([fac, lab, subj_c, subj_ds, sec1, sec2, slot1, slot2])
    db_session.commit()

    return {
        "dept": dept, "fac": fac, "lab": lab, "subj_c": subj_c,
        "subj_ds": subj_ds, "sec1": sec1, "sec2": sec2, "slot1": slot1, "slot2": slot2
    }


def test_category_a_no_eligible_students(db_session, preflight_setup):
    """
    Test Diagnostic Category A:
    A 1st-year C Programming session exists, but only Ph.D. students are in the candidate pool.
    Total eligible count = 0 -> Category A.
    """
    p = preflight_setup
    # Create only Ph.D. students (ineligible for 1st-year)
    create_test_student(db_session, "PHD-ONLY-1", DegreeProgram.PHD, p["dept"])
    create_test_student(db_session, "PHD-ONLY-2", DegreeProgram.PHD, p["dept"])

    sess = BTechLabSession(
        academic_year=2026, semester=Semester.ODD,
        section_id=p["sec1"].id, subject_id=p["subj_c"].id,
        laboratory_id=p["lab"].id, faculty_id=p["fac"].id,
        time_slot_id=p["slot1"].id, is_active=True, source_type=SourceType.CSV_IMPORT
    )
    db_session.add(sess)
    db_session.commit()

    report = PreflightService.analyze(db_session)
    assert report.total_sessions == 1
    assert report.category_a_sessions == 1
    assert report.session_candidate_summaries[0].diagnostic_category == ConflictCategory.A
    assert report.session_candidate_summaries[0].total_eligible_count == 0


def test_category_b_eligible_but_all_unavailable(db_session, preflight_setup):
    """
    Test Diagnostic Category B:
    Eligible students exist, but 100% of them have declared unavailability for the session slot.
    Eligible > 0, Available = 0 -> Category B.
    """
    p = preflight_setup
    mtech1 = create_test_student(db_session, "MTECH-UNAV-1", DegreeProgram.MTECH, p["dept"])
    mtech2 = create_test_student(db_session, "MTECH-UNAV-2", DegreeProgram.MTECH, p["dept"])

    sess = BTechLabSession(
        academic_year=2026, semester=Semester.ODD,
        section_id=p["sec1"].id, subject_id=p["subj_c"].id,
        laboratory_id=p["lab"].id, faculty_id=p["fac"].id,
        time_slot_id=p["slot1"].id, is_active=True, source_type=SourceType.CSV_IMPORT
    )
    db_session.add(sess)
    db_session.flush()

    # Block both M.Tech students for slot1
    db_session.add_all([
        StudentAvailability(student_id=mtech1.id, time_slot_id=p["slot1"].id, is_available=False, reason="Seminar"),
        StudentAvailability(student_id=mtech2.id, time_slot_id=p["slot1"].id, is_available=False, reason="Coursework")
    ])
    db_session.commit()

    report = PreflightService.analyze(db_session)
    assert report.total_sessions == 1
    assert report.category_b_sessions == 1
    assert report.session_candidate_summaries[0].diagnostic_category == ConflictCategory.B
    assert report.session_candidate_summaries[0].total_eligible_count == 2
    assert report.session_candidate_summaries[0].available_eligible_count == 0


def test_category_f_invalid_session_data(db_session, preflight_setup):
    """Test Diagnostic Category F: Inactive or invalid base session."""
    p = preflight_setup
    sess = BTechLabSession(
        academic_year=2026, semester=Semester.ODD,
        section_id=p["sec1"].id, subject_id=p["subj_c"].id,
        laboratory_id=p["lab"].id, faculty_id=p["fac"].id,
        time_slot_id=p["slot1"].id, is_active=False, source_type=SourceType.CSV_IMPORT
    )
    db_session.add(sess)
    db_session.commit()

    report = PreflightService.analyze(db_session)
    assert report.invalid_sessions == 1
    assert report.category_f_sessions == 1
    assert report.session_candidate_summaries[0].diagnostic_category == ConflictCategory.F


def test_preflight_on_synthetic_fixtures(db_session):
    """
    Test PreflightService on complete synthetic demonstration dataset:
      - 206 sessions
      - 90 candidate students (30 M.Tech, 60 Ph.D.)
      - All 206 sessions are valid
      - Degree distribution matches 44 Yr 1, 72 Yr 2, 64 Yr 3, 26 Yr 4.
    """
    counts = SyntheticDataService.seed_synthetic_fixtures(db_session)
    assert counts["btech_lab_sessions"] == 206

    report = PreflightService.analyze(db_session)

    assert report.total_sessions == 206
    assert report.valid_sessions == 206
    assert report.invalid_sessions == 0

    # Verify Degree Scope Distribution
    deg_dist = report.degree_scope_distribution
    assert deg_dist["mtech_eligible_1st_year_c_prog_sessions"] == 44
    assert deg_dist["phd_eligible_2nd_year_sessions"] == 72
    assert deg_dist["phd_eligible_3rd_year_sessions"] == 64
    assert deg_dist["phd_eligible_4th_year_sessions"] == 26

    # Verify candidate density
    pool = report.candidate_pool_summary
    assert pool["total_students"] == 90
    assert pool["mtech_students"] == 30
    assert pool["phd_students"] == 60
    assert pool["active_students"] == 90
    assert pool["min_available_candidates_per_session"] > 0
    assert report.sessions_with_available_candidates == 206


def test_preflight_determinism(db_session):
    """
    Verify determinism: running PreflightService.analyze twice on the same
    database state yields bit-for-bit identical results.
    """
    SyntheticDataService.seed_synthetic_fixtures(db_session)

    report_run1 = PreflightService.analyze(db_session)
    report_run2 = PreflightService.analyze(db_session)

    assert report_run1.model_dump() == report_run2.model_dump()

