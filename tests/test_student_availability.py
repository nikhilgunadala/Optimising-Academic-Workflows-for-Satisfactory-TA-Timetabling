from datetime import time
import pytest
from backend.app.models import (
    User, UserRole, Department, Student, DegreeProgram,
    TimeSlot, DayOfWeek, StudentAvailability
)
from backend.app.services.student_availability_service import (
    is_student_available, is_student_available_sync
)


def test_exception_based_availability_semantics(db_session):
    """
    Verify the approved 3-state exception-based availability semantics:
      1. Missing record -> AVAILABLE (True)
      2. Explicit is_available=False -> UNAVAILABLE (False)
      3. Explicit is_available=True -> AVAILABLE (True)
    """
    dept = Department(code="CSE", name="Computer Science")
    db_session.add(dept)
    db_session.commit()

    user = User(email="test.student@univ.edu", role=UserRole.STUDENT)
    db_session.add(user)
    db_session.commit()

    student = Student(
        user_id=user.id,
        registration_number="REG-AVAIL-01",
        full_name="Candidate One",
        department_id=dept.id,
        degree_program=DegreeProgram.PHD,
        enrollment_year=2023
    )
    slot1 = TimeSlot(day_of_week=DayOfWeek.MONDAY, slot_index=1, start_time=time(9, 0), end_time=time(11, 0))
    slot2 = TimeSlot(day_of_week=DayOfWeek.MONDAY, slot_index=2, start_time=time(11, 0), end_time=time(13, 0))
    slot3 = TimeSlot(day_of_week=DayOfWeek.MONDAY, slot_index=3, start_time=time(13, 0), end_time=time(15, 0))

    db_session.add_all([student, slot1, slot2, slot3])
    db_session.commit()

    # Case 1: Slot 1 has NO record in student_availability -> Must evaluate to AVAILABLE (True)
    assert is_student_available_sync(db_session, student.id, slot1.id) is True

    # Case 2: Slot 2 has explicit record with is_available = False -> Must evaluate to UNAVAILABLE (False)
    blockout = StudentAvailability(
        student_id=student.id,
        time_slot_id=slot2.id,
        is_available=False,
        reason="Doctoral Seminar"
    )
    db_session.add(blockout)
    db_session.commit()
    assert is_student_available_sync(db_session, student.id, slot2.id) is False

    # Case 3: Slot 3 has explicit record with is_available = True -> Must evaluate to AVAILABLE (True)
    explicit_avail = StudentAvailability(
        student_id=student.id,
        time_slot_id=slot3.id,
        is_available=True,
        reason="Affirmed Open Slot"
    )
    db_session.add(explicit_avail)
    db_session.commit()
    assert is_student_available_sync(db_session, student.id, slot3.id) is True

