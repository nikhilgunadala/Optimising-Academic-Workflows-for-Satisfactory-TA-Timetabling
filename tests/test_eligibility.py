from datetime import time
import pytest

from backend.app.models import (
    Department, Faculty, FacultyResearchArea, Subject, Laboratory,
    BTechSection, TimeSlot, DayOfWeek, User, UserRole, Student,
    DegreeProgram, BTechLabSession, Semester, SourceType,
    StudentPreference, StudentLabExperience, StudentAvailability
)
from backend.app.schemas.eligibility import (
    ExclusionReason, CandidateStatus
)
from backend.app.services.eligibility_service import EligibilityService


@pytest.fixture
def eligibility_fixtures(db_session):
    """Sets up base departments, faculties, subjects, sections, and slots."""
    dept_cse = Department(code="CSE", name="Computer Science")
    dept_it = Department(code="IT", name="Information Technology")
    db_session.add_all([dept_cse, dept_it])
    db_session.flush()

    # Faculty with research areas
    fac = Faculty(
        department_id=dept_cse.id,
        employee_id="FAC-ELIG-01",
        full_name="Dr. Alan Turing",
        email="alan@cse.univ.edu"
    )
    db_session.add(fac)
    db_session.flush()
    db_session.add_all([
        FacultyResearchArea(faculty_id=fac.id, research_area="Distributed Systems"),
        FacultyResearchArea(faculty_id=fac.id, research_area="Cloud Computing"),
    ])

    other_fac = Faculty(
        department_id=dept_cse.id,
        employee_id="FAC-ELIG-02",
        full_name="Dr. Ada Lovelace",
        email="ada@cse.univ.edu"
    )
    db_session.add(other_fac)
    db_session.flush()

    # Subjects for all 4 years
    subj_yr1_c = Subject(code="CS101L", name="C Prog Lab", department_id=dept_cse.id, btech_year=1, is_c_programming=True)
    subj_yr1_non_c = Subject(code="CS102L", name="Basic IT Lab", department_id=dept_cse.id, btech_year=1, is_c_programming=False)
    subj_yr2 = Subject(code="CS201L", name="DS Lab", department_id=dept_cse.id, btech_year=2, is_c_programming=False)
    subj_yr3 = Subject(code="CS301L", name="OS Lab", department_id=dept_cse.id, btech_year=3, is_c_programming=False)
    subj_yr4 = Subject(code="CS401L", name="Cloud Lab", department_id=dept_cse.id, btech_year=4, is_c_programming=False)
    db_session.add_all([subj_yr1_c, subj_yr1_non_c, subj_yr2, subj_yr3, subj_yr4])

    lab = Laboratory(room_number="LAB-ELIG-1", building="Main", workstation_capacity=40)
    slots = []
    days = [DayOfWeek.MONDAY, DayOfWeek.TUESDAY, DayOfWeek.WEDNESDAY, DayOfWeek.THURSDAY, DayOfWeek.FRIDAY]
    for idx, day in enumerate(days):
        slot = TimeSlot(day_of_week=day, slot_index=1, start_time=time(9, 0), end_time=time(11, 0))
        db_session.add(slot)
        slots.append(slot)
    db_session.add(lab)
    db_session.flush()

    sec_yr1 = BTechSection(academic_year=2026, department_id=dept_cse.id, btech_year=1, section_name="Sec-1")
    sec_yr2 = BTechSection(academic_year=2026, department_id=dept_cse.id, btech_year=2, section_name="Sec-2")
    sec_yr3 = BTechSection(academic_year=2026, department_id=dept_cse.id, btech_year=3, section_name="Sec-3")
    sec_yr4 = BTechSection(academic_year=2026, department_id=dept_cse.id, btech_year=4, section_name="Sec-4")
    db_session.add_all([sec_yr1, sec_yr2, sec_yr3, sec_yr4])
    db_session.commit()

    return {
        "dept_cse": dept_cse, "dept_it": dept_it,
        "fac": fac, "other_fac": other_fac,
        "subj_yr1_c": subj_yr1_c, "subj_yr1_non_c": subj_yr1_non_c,
        "subj_yr2": subj_yr2, "subj_yr3": subj_yr3, "subj_yr4": subj_yr4,
        "lab": lab, "slots": slots,
        "sec_yr1": sec_yr1, "sec_yr2": sec_yr2, "sec_yr3": sec_yr3, "sec_yr4": sec_yr4,
    }


def create_test_session(db_session, fixtures, subject, section, slot=None, faculty=None, lab=None):
    """Helper to create and persist a test BTechLabSession."""
    time_slot = slot or fixtures["slots"][0]
    fac = faculty or fixtures["fac"]
    laboratory = lab or fixtures["lab"]
    sess = BTechLabSession(
        academic_year=2026,
        semester=Semester.ODD,
        section_id=section.id,
        subject_id=subject.id,
        laboratory_id=laboratory.id,
        faculty_id=fac.id,
        time_slot_id=time_slot.id,
        is_active=True,
        source_type=SourceType.CSV_IMPORT
    )
    db_session.add(sess)
    db_session.commit()
    return sess


def create_test_student(db_session, registration_number, degree, dept, is_eligible=True, guide=None, research_area=None):
    """Helper to create and persist a test Student with associated User."""
    user = User(email=f"{registration_number.lower()}@univ.edu", role=UserRole.STUDENT, is_active=True)
    db_session.add(user)
    db_session.flush()

    student = Student(
        user_id=user.id,
        registration_number=registration_number,
        full_name=f"Student {registration_number}",
        department_id=dept.id,
        degree_program=degree,
        enrollment_year=2024,
        is_eligible=is_eligible,
        guide_faculty_id=guide.id if guide else None,
        research_area=research_area
    )
    db_session.add(student)
    db_session.commit()
    return student


def test_mtech_eligibility_rules(db_session, eligibility_fixtures):
    """
    Verify M.Tech hard eligibility:
      - 1st-year C-Programming -> ELIGIBLE
      - 1st-year non-C lab -> INELIGIBLE (NOT_C_PROGRAMMING)
      - 2nd, 3rd, 4th-year labs -> INELIGIBLE (WRONG_BTECH_YEAR)
    """
    f = eligibility_fixtures
    mtech = create_test_student(db_session, "MTECH-001", DegreeProgram.MTECH, f["dept_cse"])

    # 1. 1st Year C Programming -> Eligible (Slot 0)
    sess_c = create_test_session(db_session, f, f["subj_yr1_c"], f["sec_yr1"], slot=f["slots"][0])
    graph_c = EligibilityService.get_candidates_for_session(db_session, sess_c.id)
    cand_c = next(c for c in graph_c.candidates if c.student_id == mtech.id)
    assert cand_c.is_eligible is True
    assert cand_c.status == CandidateStatus.ELIGIBLE_AND_AVAILABLE
    assert len(cand_c.exclusion_reasons) == 0

    # 2. 1st Year Non-C -> Ineligible (Slot 1)
    sess_non_c = create_test_session(db_session, f, f["subj_yr1_non_c"], f["sec_yr1"], slot=f["slots"][1])
    graph_non_c = EligibilityService.get_candidates_for_session(db_session, sess_non_c.id)
    cand_non_c = next(c for c in graph_non_c.candidates if c.student_id == mtech.id)
    assert cand_non_c.is_eligible is False
    assert ExclusionReason.NOT_C_PROGRAMMING in cand_non_c.exclusion_reasons

    # 3. 2nd Year Lab -> Ineligible (Slot 2)
    sess_yr2 = create_test_session(db_session, f, f["subj_yr2"], f["sec_yr2"], slot=f["slots"][2])
    graph_yr2 = EligibilityService.get_candidates_for_session(db_session, sess_yr2.id)
    cand_yr2 = next(c for c in graph_yr2.candidates if c.student_id == mtech.id)
    assert cand_yr2.is_eligible is False
    assert ExclusionReason.WRONG_BTECH_YEAR in cand_yr2.exclusion_reasons

    # 4. 3rd Year Lab -> Ineligible (Slot 3)
    sess_yr3 = create_test_session(db_session, f, f["subj_yr3"], f["sec_yr3"], slot=f["slots"][3])
    graph_yr3 = EligibilityService.get_candidates_for_session(db_session, sess_yr3.id)
    cand_yr3 = next(c for c in graph_yr3.candidates if c.student_id == mtech.id)
    assert cand_yr3.is_eligible is False
    assert ExclusionReason.WRONG_BTECH_YEAR in cand_yr3.exclusion_reasons

    # 5. 4th Year Lab -> Ineligible (Slot 4)
    sess_yr4 = create_test_session(db_session, f, f["subj_yr4"], f["sec_yr4"], slot=f["slots"][4])
    graph_yr4 = EligibilityService.get_candidates_for_session(db_session, sess_yr4.id)
    cand_yr4 = next(c for c in graph_yr4.candidates if c.student_id == mtech.id)
    assert cand_yr4.is_eligible is False
    assert ExclusionReason.WRONG_BTECH_YEAR in cand_yr4.exclusion_reasons


def test_phd_eligibility_rules(db_session, eligibility_fixtures):
    """
    Verify Ph.D. hard eligibility:
      - 2nd-year lab -> ELIGIBLE
      - 3rd-year lab -> ELIGIBLE
      - 4th-year lab -> ELIGIBLE
      - 1st-year lab -> INELIGIBLE (WRONG_BTECH_YEAR)
    """
    f = eligibility_fixtures
    phd = create_test_student(db_session, "PHD-001", DegreeProgram.PHD, f["dept_cse"])

    # 1. 2nd Year Lab -> Eligible (Slot 0)
    sess_yr2 = create_test_session(db_session, f, f["subj_yr2"], f["sec_yr2"], slot=f["slots"][0])
    graph_yr2 = EligibilityService.get_candidates_for_session(db_session, sess_yr2.id)
    cand_yr2 = next(c for c in graph_yr2.candidates if c.student_id == phd.id)
    assert cand_yr2.is_eligible is True
    assert cand_yr2.status == CandidateStatus.ELIGIBLE_AND_AVAILABLE

    # 2. 3rd Year Lab -> Eligible (Slot 1)
    sess_yr3 = create_test_session(db_session, f, f["subj_yr3"], f["sec_yr3"], slot=f["slots"][1])
    graph_yr3 = EligibilityService.get_candidates_for_session(db_session, sess_yr3.id)
    cand_yr3 = next(c for c in graph_yr3.candidates if c.student_id == phd.id)
    assert cand_yr3.is_eligible is True

    # 3. 4th Year Lab -> Eligible (Slot 2)
    sess_yr4 = create_test_session(db_session, f, f["subj_yr4"], f["sec_yr4"], slot=f["slots"][2])
    graph_yr4 = EligibilityService.get_candidates_for_session(db_session, sess_yr4.id)
    cand_yr4 = next(c for c in graph_yr4.candidates if c.student_id == phd.id)
    assert cand_yr4.is_eligible is True

    # 4. 1st Year C Programming Lab -> Ineligible (Slot 3)
    sess_yr1 = create_test_session(db_session, f, f["subj_yr1_c"], f["sec_yr1"], slot=f["slots"][3])
    graph_yr1 = EligibilityService.get_candidates_for_session(db_session, sess_yr1.id)
    cand_yr1 = next(c for c in graph_yr1.candidates if c.student_id == phd.id)
    assert cand_yr1.is_eligible is False
    assert ExclusionReason.WRONG_BTECH_YEAR in cand_yr1.exclusion_reasons


def test_cross_department_open_policy(db_session, eligibility_fixtures):
    """
    Verify that department matching is NOT a hard constraint:
    A student from IT is eligible for a CSE lab session.
    """
    f = eligibility_fixtures
    # Student in IT Department
    it_student = create_test_student(db_session, "PHD-IT-01", DegreeProgram.PHD, f["dept_it"])

    # CSE Lab Session
    sess_cse = create_test_session(db_session, f, f["subj_yr2"], f["sec_yr2"])
    graph = EligibilityService.get_candidates_for_session(db_session, sess_cse.id)

    cand = next(c for c in graph.candidates if c.student_id == it_student.id)
    assert cand.is_eligible is True
    assert cand.department_code == "IT"
    assert graph.department_code == "CSE"
    assert len(cand.exclusion_reasons) == 0


def test_optimization_metadata_extraction(db_session, eligibility_fixtures):
    """
    Verify that guide mismatch, research area mismatch, preferences, and experience
    do NOT remove eligibility, but are correctly populated in CandidateMetadata.
    """
    f = eligibility_fixtures
    # Student with guide = fac, research_area = 'Distributed Systems'
    phd_matched = create_test_student(
        db_session, "PHD-MATCH-01", DegreeProgram.PHD, f["dept_cse"],
        guide=f["fac"], research_area="Distributed Systems"
    )

    # Student with guide = other_fac, research_area = 'Bioinformatics' (no match)
    phd_unmatched = create_test_student(
        db_session, "PHD-UNMATCH-02", DegreeProgram.PHD, f["dept_cse"],
        guide=f["other_fac"], research_area="Bioinformatics"
    )

    sess = create_test_session(db_session, f, f["subj_yr3"], f["sec_yr3"], faculty=f["fac"])

    # Add preference Rank 1 for matched student
    db_session.add(StudentPreference(student_id=phd_matched.id, subject_id=f["subj_yr3"].id, preference_rank=1))
    # Add 2 years of prior experience for matched student
    db_session.add(StudentLabExperience(student_id=phd_matched.id, subject_id=f["subj_yr3"].id, years_handled=2))
    db_session.commit()

    graph = EligibilityService.get_candidates_for_session(db_session, sess.id)

    cand_m = next(c for c in graph.candidates if c.student_id == phd_matched.id)
    cand_u = next(c for c in graph.candidates if c.student_id == phd_unmatched.id)

    # Both must be 100% eligible
    assert cand_m.is_eligible is True
    assert cand_u.is_eligible is True

    # Check Matched Candidate Metadata
    assert cand_m.metadata.guide_match is True
    assert cand_m.metadata.research_domain_match is True
    assert cand_m.metadata.preference_rank == 1
    assert cand_m.metadata.years_handled == 2

    # Check Unmatched Candidate Metadata
    assert cand_u.metadata.guide_match is False
    assert cand_u.metadata.research_domain_match is False
    assert cand_u.metadata.preference_rank is None
    assert cand_u.metadata.years_handled is None


def test_candidate_graph_availability_handling(db_session, eligibility_fixtures):
    """
    Verify availability distinction:
      - Missing record -> AVAILABLE (ELIGIBLE_AND_AVAILABLE)
      - Explicit False -> UNAVAILABLE (ELIGIBLE_BUT_UNAVAILABLE)
    """
    f = eligibility_fixtures
    phd1 = create_test_student(db_session, "PHD-AV-1", DegreeProgram.PHD, f["dept_cse"])
    phd2 = create_test_student(db_session, "PHD-AV-2", DegreeProgram.PHD, f["dept_cse"])

    sess = create_test_session(db_session, f, f["subj_yr2"], f["sec_yr2"], slot=f["slots"][0])

    # phd2 declared unavailable at slot 0
    db_session.add(StudentAvailability(
        student_id=phd2.id,
        time_slot_id=f["slots"][0].id,
        is_available=False,
        reason="Doctoral Defense"
    ))
    db_session.commit()

    graph = EligibilityService.get_candidates_for_session(db_session, sess.id)

    c1 = next(c for c in graph.candidates if c.student_id == phd1.id)
    c2 = next(c for c in graph.candidates if c.student_id == phd2.id)

    # c1 has no availability row -> Available
    assert c1.is_eligible is True
    assert c1.is_available is True
    assert c1.status == CandidateStatus.ELIGIBLE_AND_AVAILABLE

    # c2 is eligible but declared unavailable -> ELIGIBLE_BUT_UNAVAILABLE
    assert c2.is_eligible is True
    assert c2.is_available is False
    assert c2.status == CandidateStatus.ELIGIBLE_BUT_UNAVAILABLE
    assert c2.availability_reason == "Doctoral Defense"


def test_inactive_student_exclusion(db_session, eligibility_fixtures):
    """Verify that an inactive student (is_eligible=False) is excluded with STUDENT_INACTIVE."""
    f = eligibility_fixtures
    inactive_phd = create_test_student(
        db_session, "PHD-INACTIVE", DegreeProgram.PHD, f["dept_cse"], is_eligible=False
    )
    sess = create_test_session(db_session, f, f["subj_yr2"], f["sec_yr2"])
    graph = EligibilityService.get_candidates_for_session(db_session, sess.id)

    cand = next(c for c in graph.candidates if c.student_id == inactive_phd.id)
    assert cand.is_eligible is False
    assert cand.status == CandidateStatus.INELIGIBLE
    assert ExclusionReason.STUDENT_INACTIVE in cand.exclusion_reasons


def test_deterministic_candidate_sorting(db_session, eligibility_fixtures):
    """
    Verify that candidates are deterministically ordered:
    Eligible & Available first, then Eligible but Unavailable, then Ineligible;
    Ties broken strictly by registration_number ascending.
    """
    f = eligibility_fixtures
    # Create 4 students with varied availability and degrees
    s_avail_b = create_test_student(db_session, "STUDENT-B", DegreeProgram.PHD, f["dept_cse"])
    s_avail_a = create_test_student(db_session, "STUDENT-A", DegreeProgram.PHD, f["dept_cse"])
    s_unavail = create_test_student(db_session, "STUDENT-UNAVAIL", DegreeProgram.PHD, f["dept_cse"])
    s_inelig = create_test_student(db_session, "STUDENT-INELIG", DegreeProgram.MTECH, f["dept_cse"])

    sess = create_test_session(db_session, f, f["subj_yr2"], f["sec_yr2"], slot=f["slots"][0])

    db_session.add(StudentAvailability(
        student_id=s_unavail.id,
        time_slot_id=f["slots"][0].id,
        is_available=False
    ))
    db_session.commit()

    graph = EligibilityService.get_candidates_for_session(db_session, sess.id)

    reg_order = [c.registration_number for c in graph.candidates]
    # Expected order:
    # Available Ph.Ds: STUDENT-A, STUDENT-B (alphabetical)
    # Unavailable Ph.D: STUDENT-UNAVAIL
    # Ineligible M.Tech: STUDENT-INELIG
    assert reg_order == ["STUDENT-A", "STUDENT-B", "STUDENT-UNAVAIL", "STUDENT-INELIG"]


def test_no_workload_cap_multiple_weekly_sessions_permitted(db_session, eligibility_fixtures):
    """
    Regression Test:
    Verify that there is NO fixed weekly workload quota or session cap.
    A student is NOT disqualified, marked unavailable, or flagged with Category D
    merely because they are evaluated for or assigned to multiple sessions across the week.
    """
    f = eligibility_fixtures
    phd_scholar = create_test_student(db_session, "PHD-MULTI-LOAD", DegreeProgram.PHD, f["dept_cse"])

    # Create 5 distinct sessions across 5 non-overlapping daily time slots
    sessions = []
    for idx in range(5):
        sess = create_test_session(
            db_session, f, f["subj_yr2"], f["sec_yr2"], slot=f["slots"][idx]
        )
        sessions.append(sess)

    # Evaluate the student across all 5 sessions
    for sess in sessions:
        graph = EligibilityService.get_candidates_for_session(db_session, sess.id)
        cand = next(c for c in graph.candidates if c.student_id == phd_scholar.id)

        # 1. Candidate must be 100% eligible
        assert cand.is_eligible is True
        # 2. Candidate must be 100% available (no time conflict at that slot)
        assert cand.is_available is True
        # 3. Status must be ELIGIBLE_AND_AVAILABLE
        assert cand.status == CandidateStatus.ELIGIBLE_AND_AVAILABLE
        # 4. No exclusion reasons must exist
        assert len(cand.exclusion_reasons) == 0
        # 5. Session must NOT be marked with Category D (or any other failure)
        assert graph.diagnostic_category is None

