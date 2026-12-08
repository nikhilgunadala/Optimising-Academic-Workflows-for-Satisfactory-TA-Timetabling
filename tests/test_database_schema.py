import uuid
from datetime import time
import pytest
from sqlalchemy.exc import IntegrityError

from backend.app.db.base import Base
from backend.app.models import (
    User, UserRole, Department, Faculty, Subject, Laboratory,
    BTechSection, TimeSlot, DayOfWeek, Student, DegreeProgram,
    BTechLabSession, Semester, SourceType,
    TimetableVersion, TimetableAssignment, TimetableStatus
)


def test_registered_table_count():
    """Verify that exactly 21 normalized tables are registered in the metadata."""
    assert len(Base.metadata.tables) == 21
    expected_tables = {
        "users", "admin_otp_tokens", "departments", "faculties", "faculty_research_areas",
        "subjects", "laboratories", "btech_sections", "time_slots", "btech_lab_sessions",
        "faculty_availability", "laboratory_availability", "student_availability",
        "student_preferences", "student_lab_experience", "students", "timetable_versions",
        "timetable_assignments", "timetable_conflicts", "system_settings", "audit_logs"
    }
    assert set(Base.metadata.tables.keys()) == expected_tables


def test_user_email_uniqueness(db_session):
    """Enforce email uniqueness in the users table."""
    user1 = User(email="test.admin@university.edu", role=UserRole.ADMIN)
    db_session.add(user1)
    db_session.commit()

    user2 = User(email="test.admin@university.edu", role=UserRole.STUDENT)
    db_session.add(user2)
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_student_registration_uniqueness(db_session):
    """Enforce registration number uniqueness and user_id 1:1 link in students table."""
    dept = Department(code="CSE", name="Computer Science")
    db_session.add(dept)
    db_session.commit()

    user1 = User(email="student1@university.edu", role=UserRole.STUDENT)
    user2 = User(email="student2@university.edu", role=UserRole.STUDENT)
    db_session.add_all([user1, user2])
    db_session.commit()

    student1 = Student(
        user_id=user1.id,
        registration_number="REG-001",
        full_name="Alice Smith",
        department_id=dept.id,
        degree_program=DegreeProgram.MTECH,
        enrollment_year=2025
    )
    db_session.add(student1)
    db_session.commit()

    # Duplicate registration number should fail
    student2 = Student(
        user_id=user2.id,
        registration_number="REG-001",
        full_name="Bob Jones",
        department_id=dept.id,
        degree_program=DegreeProgram.MTECH,
        enrollment_year=2025
    )
    db_session.add(student2)
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_timetable_assignment_single_ta_uniqueness(db_session):
    """Enforce UNIQUE(version_id, session_id) on timetable_assignments (Single-TA rule)."""
    # Setup prerequisite records
    dept = Department(code="CSE", name="Computer Science")
    db_session.add(dept)
    db_session.commit()

    user_s1 = User(email="ta1@univ.edu", role=UserRole.STUDENT)
    user_s2 = User(email="ta2@univ.edu", role=UserRole.STUDENT)
    db_session.add_all([user_s1, user_s2])
    db_session.commit()

    s1 = Student(user_id=user_s1.id, registration_number="TA-1", full_name="TA One", department_id=dept.id, degree_program=DegreeProgram.MTECH, enrollment_year=2025)
    s2 = Student(user_id=user_s2.id, registration_number="TA-2", full_name="TA Two", department_id=dept.id, degree_program=DegreeProgram.MTECH, enrollment_year=2025)
    fac = Faculty(department_id=dept.id, employee_id="FAC-01", full_name="Dr. Smith", email="smith@univ.edu")
    lab = Laboratory(room_number="LAB-01", building="B1", workstation_capacity=40)
    subj = Subject(code="CS101", name="C Lab", department_id=dept.id, btech_year=1, is_c_programming=True)
    sec = BTechSection(academic_year=2026, department_id=dept.id, btech_year=1, section_name="Sec-A")
    slot = TimeSlot(day_of_week=DayOfWeek.MONDAY, slot_index=1, start_time=time(9, 0), end_time=time(11, 0))
    version = TimetableVersion(version_tag="v1.0-TEST", status=TimetableStatus.DRAFT)

    db_session.add_all([s1, s2, fac, lab, subj, sec, slot, version])
    db_session.commit()

    session = BTechLabSession(
        academic_year=2026, semester=Semester.ODD,
        section_id=sec.id, subject_id=subj.id, laboratory_id=lab.id,
        faculty_id=fac.id, time_slot_id=slot.id, source_type=SourceType.SYNTHETIC
    )
    db_session.add(session)
    db_session.commit()

    # First TA assignment
    assign1 = TimetableAssignment(version_id=version.id, session_id=session.id, student_id=s1.id)
    db_session.add(assign1)
    db_session.commit()

    # Second TA assignment for the same session in the same version MUST be rejected
    assign2 = TimetableAssignment(version_id=version.id, session_id=session.id, student_id=s2.id)
    db_session.add(assign2)
    with pytest.raises(IntegrityError):
        db_session.commit()

