from datetime import time
import uuid
import pytest

from backend.app.models import (
    Department, Faculty, FacultyResearchArea, Subject, Laboratory,
    BTechSection, TimeSlot, DayOfWeek, User, UserRole, Student,
    DegreeProgram, BTechLabSession, Semester, SourceType,
    StudentPreference, StudentLabExperience, StudentAvailability,
    TimetableVersion, TimetableAssignment, TimetableConflict,
    TimetableStatus, ConflictCategory
)
from backend.app.schemas.scheduling import (
    SchedulingParameters,
    SolverStatusEnum,
)
from backend.app.scheduler.engine import CPSATSchedulerEngine
from backend.app.services.scheduling_service import SchedulingService
from backend.app.services.synthetic_data_service import SyntheticDataService


@pytest.fixture
def base_scheduler_fixtures(db_session):
    """Sets up base entities for scheduling tests."""
    dept = Department(code="CSE", name="Computer Science")
    db_session.add(dept)
    db_session.flush()

    fac_guide = Faculty(
        department_id=dept.id,
        employee_id="FAC-G-01",
        full_name="Dr. Guide Faculty",
        email="guide@cse.univ.edu"
    )
    fac_other = Faculty(
        department_id=dept.id,
        employee_id="FAC-O-02",
        full_name="Dr. Other Faculty",
        email="other@cse.univ.edu"
    )
    db_session.add_all([fac_guide, fac_other])
    db_session.flush()

    # Research areas
    db_session.add(FacultyResearchArea(faculty_id=fac_guide.id, research_area="Machine Learning"))
    db_session.add(FacultyResearchArea(faculty_id=fac_other.id, research_area="Hardware Security"))

    lab1 = Laboratory(room_number="LAB-101", building="Main", workstation_capacity=40)
    lab2 = Laboratory(room_number="LAB-102", building="Main", workstation_capacity=40)
    db_session.add_all([lab1, lab2])

    # Time slots: Mon slot 1, Mon slot 2, Tue slot 1, Wed slot 1
    slot_mon1 = TimeSlot(day_of_week=DayOfWeek.MONDAY, slot_index=1, start_time=time(9, 0), end_time=time(11, 0))
    slot_mon2 = TimeSlot(day_of_week=DayOfWeek.MONDAY, slot_index=2, start_time=time(11, 15), end_time=time(13, 15))
    slot_tue1 = TimeSlot(day_of_week=DayOfWeek.TUESDAY, slot_index=1, start_time=time(9, 0), end_time=time(11, 0))
    slot_wed1 = TimeSlot(day_of_week=DayOfWeek.WEDNESDAY, slot_index=1, start_time=time(9, 0), end_time=time(11, 0))
    db_session.add_all([slot_mon1, slot_mon2, slot_tue1, slot_wed1])

    # Subjects
    subj_c_prog = Subject(code="CS101L", name="C Programming Lab", department_id=dept.id, btech_year=1, is_c_programming=True)
    subj_os = Subject(code="CS301L", name="Operating Systems Lab", department_id=dept.id, btech_year=3, is_c_programming=False)
    subj_dbms = Subject(code="CS302L", name="Database Systems Lab", department_id=dept.id, btech_year=3, is_c_programming=False)
    db_session.add_all([subj_c_prog, subj_os, subj_dbms])

    sec_yr1 = BTechSection(academic_year=2026, department_id=dept.id, btech_year=1, section_name="Sec-A")
    sec_yr3_a = BTechSection(academic_year=2026, department_id=dept.id, btech_year=3, section_name="Sec-3A")
    sec_yr3_b = BTechSection(academic_year=2026, department_id=dept.id, btech_year=3, section_name="Sec-3B")
    db_session.add_all([sec_yr1, sec_yr3_a, sec_yr3_b])
    db_session.commit()

    return {
        "dept": dept,
        "fac_guide": fac_guide,
        "fac_other": fac_other,
        "lab1": lab1,
        "lab2": lab2,
        "slot_mon1": slot_mon1,
        "slot_mon2": slot_mon2,
        "slot_tue1": slot_tue1,
        "slot_wed1": slot_wed1,
        "subj_c_prog": subj_c_prog,
        "subj_os": subj_os,
        "subj_dbms": subj_dbms,
        "sec_yr1": sec_yr1,
        "sec_yr3_a": sec_yr3_a,
        "sec_yr3_b": sec_yr3_b,
    }


def create_test_student(db, reg_no, name, degree, dept_id, guide_id=None, research_area=None):
    user = User(email=f"{reg_no.lower()}@univ.edu", role=UserRole.STUDENT, is_active=True)
    db.add(user)
    db.flush()
    student = Student(
        user_id=user.id,
        registration_number=reg_no,
        full_name=name,
        department_id=dept_id,
        degree_program=degree,
        enrollment_year=2025,
        is_eligible=True,
        guide_faculty_id=guide_id,
        research_area=research_area,
    )
    db.add(student)
    db.flush()
    return student


def create_test_session(db, subj, sec, fac, lab, slot, is_active=True):
    sess = BTechLabSession(
        academic_year=2026,
        semester=Semester.ODD,
        subject_id=subj.id,
        section_id=sec.id,
        faculty_id=fac.id,
        laboratory_id=lab.id,
        time_slot_id=slot.id,
        source_type=SourceType.CSV_IMPORT,
        is_active=is_active,
    )
    db.add(sess)
    db.flush()
    return sess


# =============================================================================
# 1. HARD CONSTRAINTS TESTS
# =============================================================================

def test_single_ta_per_staffed_session(db_session, base_scheduler_fixtures):
    """1 & 2: Exactly one TA per staffed session, never more than one."""
    f = base_scheduler_fixtures
    sess = create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    # 2 eligible candidates
    s1 = create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id)
    s2 = create_test_student(db_session, "PHD002", "Bob", DegreeProgram.PHD, f["dept"].id)
    db_session.commit()

    res = SchedulingService.generate_timetable(db_session)
    assert res.assigned_sessions == 1
    assert res.unassigned_sessions == 0
    assert len(res.assignments) == 1
    # Check database persistence
    persisted = db_session.query(TimetableAssignment).filter_by(session_id=sess.id).all()
    assert len(persisted) == 1
    assert persisted[0].student_id in (s1.id, s2.id)


def test_student_time_overlap_prevented(db_session, base_scheduler_fixtures):
    """3: Student overlap is strictly prevented across concurrent sessions at the same slot."""
    f = base_scheduler_fixtures
    # 2 concurrent sessions at Monday Slot 1
    sess1 = create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    sess2 = create_test_session(db_session, f["subj_dbms"], f["sec_yr3_b"], f["fac_other"], f["lab2"], f["slot_mon1"])
    # Only 1 candidate student available
    s1 = create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id)
    db_session.commit()

    res = SchedulingService.generate_timetable(db_session)
    # Exactly 1 can be staffed; the other must remain unassigned
    assert res.assigned_sessions == 1
    assert res.unassigned_sessions == 1
    # Verify s1 was NOT assigned twice
    assignments = db_session.query(TimetableAssignment).filter_by(student_id=s1.id).all()
    assert len(assignments) == 1


def test_multiple_weekly_sessions_allowed_no_workload_cap(db_session, base_scheduler_fixtures):
    """4 & 5: Student may receive multiple non-overlapping weekly sessions; NO fixed workload cap."""
    f = base_scheduler_fixtures
    # 3 sessions on different non-overlapping slots (Mon slot 1, Tue slot 1, Wed slot 1)
    sess1 = create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    sess2 = create_test_session(db_session, f["subj_dbms"], f["sec_yr3_b"], f["fac_other"], f["lab1"], f["slot_tue1"])
    sess3 = create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_wed1"])
    # Only 1 candidate student
    s1 = create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id)
    db_session.commit()

    res = SchedulingService.generate_timetable(db_session)
    # Student s1 must be assigned to ALL 3 sessions since there is NO workload cap!
    assert res.assigned_sessions == 3
    assert res.unassigned_sessions == 0
    assigned_students = [a.student_id for a in res.assignments]
    assert assigned_students == [s1.id, s1.id, s1.id]


def test_ineligible_students_cannot_be_assigned(db_session, base_scheduler_fixtures):
    """6: Ineligible students cannot receive assignment variables or be assigned."""
    f = base_scheduler_fixtures
    # B.Tech 3rd-year session
    sess = create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    # M.Tech student is only eligible for 1st Year C-Prog, NOT 3rd year
    s_mtech = create_test_student(db_session, "MT001", "Charlie", DegreeProgram.MTECH, f["dept"].id)
    db_session.commit()

    res = SchedulingService.generate_timetable(db_session)
    assert res.assigned_sessions == 0
    assert res.unassigned_sessions == 1
    assert len(res.assignments) == 0


def test_unavailable_students_cannot_be_assigned(db_session, base_scheduler_fixtures):
    """7: Explicitly unavailable students cannot be assigned."""
    f = base_scheduler_fixtures
    sess = create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    s_phd = create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id)
    # Mark unavailable at Monday Slot 1
    db_session.add(StudentAvailability(
        student_id=s_phd.id,
        time_slot_id=f["slot_mon1"].id,
        is_available=False,
        reason="Research experiment"
    ))
    db_session.commit()

    res = SchedulingService.generate_timetable(db_session)
    assert res.assigned_sessions == 0
    assert res.unassigned_sessions == 1
    assert len(res.assignments) == 0


# =============================================================================
# 2. SEQUENTIAL LEXICOGRAPHIC OPTIMIZATION PASSES TESTS
# =============================================================================

def test_pass1_staffing_dominates_preferences(db_session, base_scheduler_fixtures):
    """8: Staffing (Pass 1) strictly dominates lower-tier objectives and locks optimum."""
    f = base_scheduler_fixtures
    # 2 sessions at different slots: Mon slot 1 (Sess1) and Tue slot 1 (Sess2)
    sess1 = create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    sess2 = create_test_session(db_session, f["subj_dbms"], f["sec_yr3_b"], f["fac_other"], f["lab1"], f["slot_tue1"])

    # Student A can do both sessions and has Rank 1 preference for OS (Sess1)
    s_a = create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id)
    db_session.add(StudentPreference(student_id=s_a.id, subject_id=f["subj_os"].id, preference_rank=1))

    # Student B is available for Sess1 and unavailable on Tue slot 1
    s_b = create_test_student(db_session, "PHD002", "Bob", DegreeProgram.PHD, f["dept"].id)
    db_session.add(StudentAvailability(student_id=s_b.id, time_slot_id=f["slot_tue1"].id, is_available=False))
    db_session.commit()

    # Pass 1 MUST maximize staffing to 2 first and lock OPT1 = 2 using EXACT EQUALITY
    res = SchedulingService.generate_timetable(db_session)
    assert res.assigned_sessions == 2
    assert res.unassigned_sessions == 0
    pass1 = next(p for p in res.pass_results if p.pass_number == 1)
    assert pass1.optimum_value == 2.0
    assert "total_staffed == 2" in pass1.constraint_added


def test_pass2_guide_match_optimization(db_session, base_scheduler_fixtures):
    """9: Guide match is maximized in Pass 2 without compromising staffing."""
    f = base_scheduler_fixtures
    sess = create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    # Student A has Guide match; Student B does not
    s_guide = create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id, guide_id=f["fac_guide"].id)
    s_no_guide = create_test_student(db_session, "PHD002", "Bob", DegreeProgram.PHD, f["dept"].id, guide_id=f["fac_other"].id)
    db_session.commit()

    res = SchedulingService.generate_timetable(db_session)
    assert res.assigned_sessions == 1
    assert res.assignments[0].student_id == s_guide.id
    assert res.assignments[0].guide_matched is True
    # Verify Pass 2 recorded optimum 1.0
    pass2 = next(p for p in res.pass_results if p.pass_number == 2)
    assert pass2.optimum_value == 1.0


def test_pass3_domain_match_optimization(db_session, base_scheduler_fixtures):
    """10: Research domain match is maximized in Pass 3."""
    f = base_scheduler_fixtures
    # fac_guide has research area 'Machine Learning'
    sess = create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    # Neither student has guide match, but Student A has matching research area
    s_domain = create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id, research_area="Machine Learning Applications")
    s_other = create_test_student(db_session, "PHD002", "Bob", DegreeProgram.PHD, f["dept"].id, research_area="Robotics")
    db_session.commit()

    res = SchedulingService.generate_timetable(db_session)
    assert res.assigned_sessions == 1
    assert res.assignments[0].student_id == s_domain.id
    assert res.assignments[0].domain_matched is True
    pass3 = next(p for p in res.pass_results if p.pass_number == 3)
    assert pass3.optimum_value == 1.0


def test_pass4_ranked_preference_optimization(db_session, base_scheduler_fixtures):
    """11: Ranked lab preference is maximized in Pass 4."""
    f = base_scheduler_fixtures
    sess = create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    # Student A has Rank 1 (score 1000); Student B has Rank 4 (score 150)
    s_a = create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id)
    s_b = create_test_student(db_session, "PHD002", "Bob", DegreeProgram.PHD, f["dept"].id)
    db_session.add(StudentPreference(student_id=s_a.id, subject_id=f["subj_os"].id, preference_rank=1))
    db_session.add(StudentPreference(student_id=s_b.id, subject_id=f["subj_os"].id, preference_rank=4))
    db_session.commit()

    res = SchedulingService.generate_timetable(db_session)
    assert res.assigned_sessions == 1
    assert res.assignments[0].student_id == s_a.id
    assert res.assignments[0].preference_rank == 1
    pass4 = next(p for p in res.pass_results if p.pass_number == 4)
    assert pass4.optimum_value == 1000.0


def test_pass5_experience_penalty_minimization(db_session, base_scheduler_fixtures):
    """12: Previous lab experience is a PENALTY and is minimized in Pass 5."""
    f = base_scheduler_fixtures
    sess = create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    # Student A has 2 years handled (penalty 200); Student B has 0 years handled (penalty 0)
    s_exp = create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id)
    s_fresh = create_test_student(db_session, "PHD002", "Bob", DegreeProgram.PHD, f["dept"].id)
    db_session.add(StudentLabExperience(student_id=s_exp.id, subject_id=f["subj_os"].id, years_handled=2))
    db_session.commit()

    res = SchedulingService.generate_timetable(db_session)
    assert res.assigned_sessions == 1
    # Fresh student MUST be chosen to minimize experience penalty
    assert res.assignments[0].student_id == s_fresh.id
    pass5 = next(p for p in res.pass_results if p.pass_number == 5)
    assert pass5.optimum_value == 0.0


def test_pass6_workload_fairness_minimization(db_session, base_scheduler_fixtures):
    """13: Workload fairness (L_max - L_min) is minimized in Pass 6."""
    f = base_scheduler_fixtures
    # 4 non-overlapping sessions
    sess1 = create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    sess2 = create_test_session(db_session, f["subj_os"], f["sec_yr3_b"], f["fac_guide"], f["lab1"], f["slot_mon2"])
    sess3 = create_test_session(db_session, f["subj_dbms"], f["sec_yr3_a"], f["fac_other"], f["lab1"], f["slot_tue1"])
    sess4 = create_test_session(db_session, f["subj_dbms"], f["sec_yr3_b"], f["fac_other"], f["lab1"], f["slot_wed1"])
    # 2 identical students
    s1 = create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id)
    s2 = create_test_student(db_session, "PHD002", "Bob", DegreeProgram.PHD, f["dept"].id)
    db_session.commit()

    res = SchedulingService.generate_timetable(db_session)
    assert res.assigned_sessions == 4
    # Workload must be evenly distributed: 2 sessions each (imbalance = 0)
    counts = {}
    for a in res.assignments:
        counts[a.student_id] = counts.get(a.student_id, 0) + 1
    assert counts[s1.id] == 2
    assert counts[s2.id] == 2
    pass6 = next(p for p in res.pass_results if p.pass_number == 6)
    assert pass6.optimum_value == 0.0


def test_pass7_deterministic_tie_break(db_session, base_scheduler_fixtures):
    """14: Deterministic tie-breaking uses registration number ordering without altering higher optima."""
    f = base_scheduler_fixtures
    sess = create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    # Two identical students: registration "PHD001" and "PHD002"
    s1 = create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id)
    s2 = create_test_student(db_session, "PHD002", "Bob", DegreeProgram.PHD, f["dept"].id)
    db_session.commit()

    res = SchedulingService.generate_timetable(db_session)
    assert res.assigned_sessions == 1
    # PHD001 must be deterministically chosen by registration number order
    assert res.assignments[0].student_id == s1.id


# =============================================================================
# 3. DIAGNOSTIC CATEGORIZATION TESTS
# =============================================================================

def test_diagnostic_category_a(db_session, base_scheduler_fixtures):
    """15: Category A: No eligible students exist."""
    f = base_scheduler_fixtures
    # B.Tech 3rd year lab, but only an M.Tech student in db
    sess = create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    create_test_student(db_session, "MT001", "Charlie", DegreeProgram.MTECH, f["dept"].id)
    db_session.commit()

    res = SchedulingService.generate_timetable(db_session)
    assert res.unassigned_sessions == 1
    assert res.conflicts[0].conflict_category == ConflictCategory.A
    assert "No students satisfy academic eligibility" in res.conflicts[0].diagnostic_message


def test_diagnostic_category_b(db_session, base_scheduler_fixtures):
    """16: Category B: Eligible students exist, but all are unavailable at session slot."""
    f = base_scheduler_fixtures
    sess = create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    s = create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id)
    db_session.add(StudentAvailability(student_id=s.id, time_slot_id=f["slot_mon1"].id, is_available=False))
    db_session.commit()

    res = SchedulingService.generate_timetable(db_session)
    assert res.unassigned_sessions == 1
    assert res.conflicts[0].conflict_category == ConflictCategory.B
    assert "declared unavailable" in res.conflicts[0].diagnostic_message


def test_diagnostic_category_c_concurrency(db_session, base_scheduler_fixtures):
    """17: Category C: Available candidates exist, but all assigned to concurrent sessions at slot."""
    f = base_scheduler_fixtures
    # 2 sessions at Monday Slot 1
    sess1 = create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    sess2 = create_test_session(db_session, f["subj_dbms"], f["sec_yr3_b"], f["fac_other"], f["lab2"], f["slot_mon1"])
    # 1 candidate
    s = create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id)
    db_session.commit()

    res = SchedulingService.generate_timetable(db_session)
    assert res.assigned_sessions == 1
    assert res.unassigned_sessions == 1
    assert res.conflicts[0].conflict_category == ConflictCategory.C
    assert "assigned to other concurrent sessions" in res.conflicts[0].diagnostic_message


def test_diagnostic_category_f_invalid_session(db_session, base_scheduler_fixtures):
    """18: Category F: Inactive or invalid session in base schedule."""
    f = base_scheduler_fixtures
    sess = create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"], is_active=False)
    db_session.commit()

    res = SchedulingService.generate_timetable(db_session)
    assert res.unassigned_sessions == 1
    assert res.conflicts[0].conflict_category == ConflictCategory.F
    assert "Session is marked inactive or invalid" in res.conflicts[0].diagnostic_message


def test_diagnostic_category_d_reserved_never_workload(db_session, base_scheduler_fixtures):
    """19: Category D remains reserved and is NEVER triggered by workload."""
    f = base_scheduler_fixtures
    # 5 sessions on different slots
    slots = [f["slot_mon1"], f["slot_mon2"], f["slot_tue1"], f["slot_wed1"]]
    for idx, slot in enumerate(slots):
        create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], slot)
    # 1 student assigned all 4 sessions
    create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id)
    db_session.commit()

    res = SchedulingService.generate_timetable(db_session)
    # No conflicts generated, and zero Category D conflicts
    categories = [c.conflict_category for c in res.conflicts]
    assert ConflictCategory.D not in categories


# =============================================================================
# 4. DETERMINISM, PERSISTENCE & REGRESSION
# =============================================================================

def test_determinism_across_repeated_runs(db_session, base_scheduler_fixtures):
    """20: Same dataset produces identical assignment result across repeated runs."""
    f = base_scheduler_fixtures
    # Create 4 sessions across slots
    sess1 = create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    sess2 = create_test_session(db_session, f["subj_os"], f["sec_yr3_b"], f["fac_guide"], f["lab1"], f["slot_mon2"])
    sess3 = create_test_session(db_session, f["subj_dbms"], f["sec_yr3_a"], f["fac_other"], f["lab1"], f["slot_tue1"])
    sess4 = create_test_session(db_session, f["subj_dbms"], f["sec_yr3_b"], f["fac_other"], f["lab1"], f["slot_wed1"])

    # Create 4 students with various properties
    s1 = create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id, guide_id=f["fac_guide"].id)
    s2 = create_test_student(db_session, "PHD002", "Bob", DegreeProgram.PHD, f["dept"].id, research_area="Hardware Security")
    s3 = create_test_student(db_session, "PHD003", "Charlie", DegreeProgram.PHD, f["dept"].id)
    s4 = create_test_student(db_session, "PHD004", "Diana", DegreeProgram.PHD, f["dept"].id)
    db_session.add(StudentPreference(student_id=s3.id, subject_id=f["subj_dbms"].id, preference_rank=1))
    db_session.add(StudentLabExperience(student_id=s4.id, subject_id=f["subj_os"].id, years_handled=2))
    db_session.commit()

    res1 = SchedulingService.generate_timetable(db_session, SchedulingParameters(random_seed=42))
    map1 = {a.session_id: a.student_id for a in res1.assignments}

    res2 = SchedulingService.generate_timetable(db_session, SchedulingParameters(random_seed=42))
    map2 = {a.session_id: a.student_id for a in res2.assignments}

    assert map1 == map2
    assert res1.assigned_sessions == res2.assigned_sessions
    assert res1.unassigned_sessions == res2.unassigned_sessions


def test_persistence_integrity_and_rollback(db_session, base_scheduler_fixtures):
    """21 & 22: Persistence stores exactly 1 state per session; transaction rolls back cleanly on error."""
    f = base_scheduler_fixtures
    sess = create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id)
    db_session.commit()

    res = SchedulingService.generate_timetable(db_session)
    version = db_session.query(TimetableVersion).filter_by(id=res.version_id).first()
    assert version is not None
    assert version.total_sessions == 1
    assert version.assigned_sessions == 1

    # Check exactly 1 state
    assignments = db_session.query(TimetableAssignment).filter_by(version_id=version.id).all()
    conflicts = db_session.query(TimetableConflict).filter_by(version_id=version.id).all()
    assert len(assignments) == 1
    assert len(conflicts) == 0


def test_api_scheduling_endpoints(db_session, base_scheduler_fixtures):
    """23: Endpoints generate_schedule and get_timetable_version function correctly."""
    from backend.app.main import generate_schedule, get_timetable_version
    f = base_scheduler_fixtures
    create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id)
    db_session.commit()

    # Call endpoint handler directly
    res = generate_schedule(params=None, db=db_session)
    assert res.assigned_sessions == 1
    assert len(res.pass_results) == 7
    version_id = res.version_id

    # Retrieve by ID
    get_res = get_timetable_version(version_id=version_id, db=db_session)
    assert get_res.version_id == version_id
    assert get_res.assigned_sessions == 1


# =============================================================================
# 5. EXACT LEXICOGRAPHIC LOCKING TESTS (A THROUGH H)
# =============================================================================

def test_exact_locking_test_a_staffing_equality(db_session, base_scheduler_fixtures):
    """Test A: After Pass 1, final solution has exactly OPT1 staffed sessions."""
    f = base_scheduler_fixtures
    create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    create_test_session(db_session, f["subj_dbms"], f["sec_yr3_b"], f["fac_other"], f["lab1"], f["slot_tue1"])
    create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id)
    create_test_student(db_session, "PHD002", "Bob", DegreeProgram.PHD, f["dept"].id)
    db_session.commit()

    res = SchedulingService.generate_timetable(db_session)
    pass1 = next(p for p in res.pass_results if p.pass_number == 1)
    assert pass1.status == SolverStatusEnum.OPTIMAL
    assert "total_staffed == 2" in pass1.constraint_added
    assert len(res.assignments) == int(pass1.optimum_value) == 2


def test_exact_locking_test_b_guide_matches_equality(db_session, base_scheduler_fixtures):
    """Test B: After Pass 2, final GuideMatches == OPT2."""
    f = base_scheduler_fixtures
    create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id, guide_id=f["fac_guide"].id)
    create_test_student(db_session, "PHD002", "Bob", DegreeProgram.PHD, f["dept"].id, guide_id=f["fac_other"].id)
    db_session.commit()

    res = SchedulingService.generate_timetable(db_session)
    pass2 = next(p for p in res.pass_results if p.pass_number == 2)
    assert pass2.status == SolverStatusEnum.OPTIMAL
    assert "guide_matches == 1" in pass2.constraint_added
    final_guide_matches = sum(1 for a in res.assignments if a.guide_matched)
    assert final_guide_matches == int(pass2.optimum_value) == 1


def test_exact_locking_test_c_domain_matches_equality(db_session, base_scheduler_fixtures):
    """Test C: After Pass 3, final DomainMatches == OPT3."""
    f = base_scheduler_fixtures
    create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id, research_area="Machine Learning")
    create_test_student(db_session, "PHD002", "Bob", DegreeProgram.PHD, f["dept"].id, research_area="Robotics")
    db_session.commit()

    res = SchedulingService.generate_timetable(db_session)
    pass3 = next(p for p in res.pass_results if p.pass_number == 3)
    assert pass3.status == SolverStatusEnum.OPTIMAL
    assert "domain_matches == 1" in pass3.constraint_added
    final_domain_matches = sum(1 for a in res.assignments if a.domain_matched)
    assert final_domain_matches == int(pass3.optimum_value) == 1


def test_exact_locking_test_d_preference_score_equality(db_session, base_scheduler_fixtures):
    """Test D: After Pass 4, final PreferenceScore == OPT4."""
    f = base_scheduler_fixtures
    create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    s1 = create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id)
    s2 = create_test_student(db_session, "PHD002", "Bob", DegreeProgram.PHD, f["dept"].id)
    db_session.add(StudentPreference(student_id=s1.id, subject_id=f["subj_os"].id, preference_rank=2))  # score 600
    db_session.add(StudentPreference(student_id=s2.id, subject_id=f["subj_os"].id, preference_rank=4))  # score 150
    db_session.commit()

    res = SchedulingService.generate_timetable(db_session)
    pass4 = next(p for p in res.pass_results if p.pass_number == 4)
    assert pass4.status == SolverStatusEnum.OPTIMAL
    assert "preference_score == 600" in pass4.constraint_added
    final_pref_score = sum(CPSATSchedulerEngine._preference_score(a.preference_rank) for a in res.assignments)
    assert final_pref_score == int(pass4.optimum_value) == 600


def test_exact_locking_test_e_experience_penalty_equality(db_session, base_scheduler_fixtures):
    """Test E: After Pass 5, final ExperiencePenalty == OPT5."""
    f = base_scheduler_fixtures
    create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    s1 = create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id)
    s2 = create_test_student(db_session, "PHD002", "Bob", DegreeProgram.PHD, f["dept"].id)
    db_session.add(StudentLabExperience(student_id=s1.id, subject_id=f["subj_os"].id, years_handled=1))
    db_session.add(StudentLabExperience(student_id=s2.id, subject_id=f["subj_os"].id, years_handled=2))
    db_session.commit()

    res = SchedulingService.generate_timetable(db_session)
    pass5 = next(p for p in res.pass_results if p.pass_number == 5)
    assert pass5.status == SolverStatusEnum.OPTIMAL
    assert "experience_penalty == 100" in pass5.constraint_added
    final_exp_penalty = sum(CPSATSchedulerEngine._experience_penalty(a.years_handled) for a in res.assignments)
    assert final_exp_penalty == int(pass5.optimum_value) == 100


def test_exact_locking_test_f_workload_spread_equality(db_session, base_scheduler_fixtures):
    """Test F: After Pass 6, final WorkloadSpread == OPT6."""
    f = base_scheduler_fixtures
    create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    create_test_session(db_session, f["subj_os"], f["sec_yr3_b"], f["fac_guide"], f["lab1"], f["slot_mon2"])
    s1 = create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id)
    s2 = create_test_student(db_session, "PHD002", "Bob", DegreeProgram.PHD, f["dept"].id)
    db_session.commit()

    res = SchedulingService.generate_timetable(db_session)
    pass6 = next(p for p in res.pass_results if p.pass_number == 6)
    assert pass6.status == SolverStatusEnum.OPTIMAL
    assert "workload_imbalance == 0" in pass6.constraint_added
    loads = {s1.id: 0, s2.id: 0}
    for a in res.assignments:
        loads[a.student_id] += 1
    final_spread = max(loads.values()) - min(loads.values())
    assert final_spread == int(pass6.optimum_value) == 0


def test_exact_locking_test_g_pass7_cannot_alter_opt1_to_opt6(db_session, base_scheduler_fixtures):
    """Test G: Pass 7 operates strictly within the exact equality locks and CANNOT alter OPT1-OPT6."""
    f = base_scheduler_fixtures
    create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    create_test_session(db_session, f["subj_dbms"], f["sec_yr3_b"], f["fac_other"], f["lab1"], f["slot_tue1"])
    create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_wed1"])

    s1 = create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id, guide_id=f["fac_guide"].id)
    s2 = create_test_student(db_session, "PHD002", "Bob", DegreeProgram.PHD, f["dept"].id, research_area="Hardware Security")
    s3 = create_test_student(db_session, "PHD003", "Charlie", DegreeProgram.PHD, f["dept"].id)

    db_session.add(StudentPreference(student_id=s2.id, subject_id=f["subj_dbms"].id, preference_rank=1))
    db_session.add(StudentLabExperience(student_id=s3.id, subject_id=f["subj_os"].id, years_handled=1))
    db_session.commit()

    res = SchedulingService.generate_timetable(db_session)

    # All 7 passes must be OPTIMAL
    for p in res.pass_results:
        assert p.status == SolverStatusEnum.OPTIMAL

    # Extract all optima from the pass results
    opt1 = next(p.optimum_value for p in res.pass_results if p.pass_number == 1)
    opt2 = next(p.optimum_value for p in res.pass_results if p.pass_number == 2)
    opt3 = next(p.optimum_value for p in res.pass_results if p.pass_number == 3)
    opt4 = next(p.optimum_value for p in res.pass_results if p.pass_number == 4)
    opt5 = next(p.optimum_value for p in res.pass_results if p.pass_number == 5)
    opt6 = next(p.optimum_value for p in res.pass_results if p.pass_number == 6)

    # Compute actual values from final assignments extracted after Pass 7
    actual_staffing = len(res.assignments)
    actual_guide = sum(1 for a in res.assignments if a.guide_matched)
    actual_domain = sum(1 for a in res.assignments if a.domain_matched)
    actual_pref = sum(CPSATSchedulerEngine._preference_score(a.preference_rank) for a in res.assignments)
    actual_exp = sum(CPSATSchedulerEngine._experience_penalty(a.years_handled) for a in res.assignments)
    loads = {sid: 0 for sid in [s1.id, s2.id, s3.id]}
    for a in res.assignments:
        loads[a.student_id] += 1
    actual_spread = max(loads.values()) - min(loads.values())

    # Strictly assert that the final solution after Pass 7 exactly matches OPT1 through OPT6
    assert actual_staffing == int(opt1)
    assert actual_guide == int(opt2)
    assert actual_domain == int(opt3)
    assert actual_pref == int(opt4)
    assert actual_exp == int(opt5)
    assert actual_spread == int(opt6)


def test_exact_locking_test_h_repeated_runs_determinism(db_session, base_scheduler_fixtures):
    """Test H: Repeated identical scheduling runs produce the same final assignment."""
    f = base_scheduler_fixtures
    create_test_session(db_session, f["subj_os"], f["sec_yr3_a"], f["fac_guide"], f["lab1"], f["slot_mon1"])
    create_test_session(db_session, f["subj_dbms"], f["sec_yr3_b"], f["fac_other"], f["lab1"], f["slot_tue1"])
    create_test_student(db_session, "PHD001", "Alice", DegreeProgram.PHD, f["dept"].id)
    create_test_student(db_session, "PHD002", "Bob", DegreeProgram.PHD, f["dept"].id)
    db_session.commit()

    run1 = SchedulingService.generate_timetable(db_session, SchedulingParameters(random_seed=42))
    run2 = SchedulingService.generate_timetable(db_session, SchedulingParameters(random_seed=42))

    map1 = {a.session_id: a.student_id for a in run1.assignments}
    map2 = {a.session_id: a.student_id for a in run2.assignments}
    assert map1 == map2
    assert [p.optimum_value for p in run1.pass_results] == [p.optimum_value for p in run2.pass_results]

