from datetime import time
import pytest

from backend.app.core.config import CurricularYearPolicy
from backend.app.models import (
    Department, Faculty, Laboratory, Subject, BTechSection, TimeSlot,
    DayOfWeek, BTechLabSession, Semester, SourceType,
    FacultyAvailability, LaboratoryAvailability, ConflictCategory
)
from backend.app.services.upstream_validation_service import UpstreamValidationService


@pytest.fixture
def base_entities(db_session):
    """Sets up base entities for timetable collision tests."""
    dept = Department(code="CSE", name="Computer Science")
    db_session.add(dept)
    db_session.flush()

    fac1 = Faculty(department_id=dept.id, employee_id="FAC-V1", full_name="Dr. One", email="one@univ.edu")
    fac2 = Faculty(department_id=dept.id, employee_id="FAC-V2", full_name="Dr. Two", email="two@univ.edu")
    lab1 = Laboratory(room_number="LAB-V1", building="B1", workstation_capacity=50)
    lab2 = Laboratory(room_number="LAB-V2", building="B1", workstation_capacity=50)
    subj1 = Subject(code="CS201L", name="DS Lab", department_id=dept.id, btech_year=2)
    subj2 = Subject(code="CS301L", name="OS Lab", department_id=dept.id, btech_year=3)
    sec1 = BTechSection(academic_year=2026, department_id=dept.id, btech_year=2, section_name="Sec-A")
    sec2 = BTechSection(academic_year=2026, department_id=dept.id, btech_year=2, section_name="Sec-B")
    slot1 = TimeSlot(day_of_week=DayOfWeek.MONDAY, slot_index=1, start_time=time(9, 0), end_time=time(11, 0))
    slot2 = TimeSlot(day_of_week=DayOfWeek.MONDAY, slot_index=2, start_time=time(11, 0), end_time=time(13, 0))

    db_session.add_all([fac1, fac2, lab1, lab2, subj1, subj2, sec1, sec2, slot1, slot2])
    db_session.commit()

    return {
        "dept": dept, "fac1": fac1, "fac2": fac2, "lab1": lab1, "lab2": lab2,
        "subj1": subj1, "subj2": subj2, "sec1": sec1, "sec2": sec2, "slot1": slot1, "slot2": slot2
    }


def test_reject_duplicate_room_booking(db_session, base_entities):
    """Validation detects duplicate room booking in the same time slot."""
    e = base_entities
    sess1 = BTechLabSession(
        academic_year=2026, semester=Semester.ODD,
        section_id=e["sec1"].id, subject_id=e["subj1"].id,
        laboratory_id=e["lab1"].id, faculty_id=e["fac1"].id,
        time_slot_id=e["slot1"].id, source_type=SourceType.CSV_IMPORT
    )
    sess2 = BTechLabSession(
        academic_year=2026, semester=Semester.ODD,
        section_id=e["sec2"].id, subject_id=e["subj1"].id,
        laboratory_id=e["lab1"].id,  # Same lab!
        faculty_id=e["fac2"].id,
        time_slot_id=e["slot1"].id,  # Same slot!
        source_type=SourceType.CSV_IMPORT
    )
    result = UpstreamValidationService.validate_btech_schedule_sync(
        db=db_session, sessions=[sess1, sess2]
    )
    assert result.success is False
    assert any(err.field == "laboratory_id" for err in result.errors)


def test_reject_duplicate_faculty_booking(db_session, base_entities):
    """Validation detects duplicate faculty booking in the same time slot."""
    e = base_entities
    sess1 = BTechLabSession(
        academic_year=2026, semester=Semester.ODD,
        section_id=e["sec1"].id, subject_id=e["subj1"].id,
        laboratory_id=e["lab1"].id, faculty_id=e["fac1"].id,
        time_slot_id=e["slot1"].id, source_type=SourceType.CSV_IMPORT
    )
    sess2 = BTechLabSession(
        academic_year=2026, semester=Semester.ODD,
        section_id=e["sec2"].id, subject_id=e["subj1"].id,
        laboratory_id=e["lab2"].id,
        faculty_id=e["fac1"].id,  # Same faculty!
        time_slot_id=e["slot1"].id,  # Same slot!
        source_type=SourceType.CSV_IMPORT
    )
    result = UpstreamValidationService.validate_btech_schedule_sync(
        db=db_session, sessions=[sess1, sess2]
    )
    assert result.success is False
    assert any(err.field == "faculty_id" for err in result.errors)


def test_reject_duplicate_section_booking(db_session, base_entities):
    """Validation detects duplicate section booking in the same time slot."""
    e = base_entities
    sess1 = BTechLabSession(
        academic_year=2026, semester=Semester.ODD,
        section_id=e["sec1"].id, subject_id=e["subj1"].id,
        laboratory_id=e["lab1"].id, faculty_id=e["fac1"].id,
        time_slot_id=e["slot1"].id, source_type=SourceType.CSV_IMPORT
    )
    sess2 = BTechLabSession(
        academic_year=2026, semester=Semester.ODD,
        section_id=e["sec1"].id,  # Same section!
        subject_id=e["subj1"].id,
        laboratory_id=e["lab2"].id, faculty_id=e["fac2"].id,
        time_slot_id=e["slot1"].id,  # Same slot!
        source_type=SourceType.CSV_IMPORT
    )
    result = UpstreamValidationService.validate_btech_schedule_sync(
        db=db_session, sessions=[sess1, sess2]
    )
    assert result.success is False
    assert any(err.field == "section_id" for err in result.errors)


def test_strict_vs_permissive_curricular_year(db_session, base_entities):
    """
    Test that section year != subject year is rejected in STRICT mode
    and accepted in PERMISSIVE_AUDIT mode.
    """
    e = base_entities
    # sec1 is Year 2, subj2 is Year 3 -> Mismatch!
    sess_mismatch = BTechLabSession(
        academic_year=2026, semester=Semester.ODD,
        section_id=e["sec1"].id,
        subject_id=e["subj2"].id,
        laboratory_id=e["lab1"].id,
        faculty_id=e["fac1"].id,
        time_slot_id=e["slot1"].id,
        source_type=SourceType.CSV_IMPORT
    )

    # STRICT Mode -> Must fail
    strict_res = UpstreamValidationService.validate_btech_schedule_sync(
        db=db_session, sessions=[sess_mismatch], policy=CurricularYearPolicy.STRICT
    )
    assert strict_res.success is False
    assert any(err.field == "btech_year" for err in strict_res.errors)

    # PERMISSIVE_AUDIT Mode -> Must succeed
    permissive_res = UpstreamValidationService.validate_btech_schedule_sync(
        db=db_session, sessions=[sess_mismatch], policy=CurricularYearPolicy.PERMISSIVE_AUDIT
    )
    assert permissive_res.success is True


def test_valid_schedule_passes(db_session, base_entities):
    """Validation accepts conflict-free sessions."""
    e = base_entities
    sess1 = BTechLabSession(
        academic_year=2026, semester=Semester.ODD,
        section_id=e["sec1"].id, subject_id=e["subj1"].id,
        laboratory_id=e["lab1"].id, faculty_id=e["fac1"].id,
        time_slot_id=e["slot1"].id, source_type=SourceType.CSV_IMPORT
    )
    sess2 = BTechLabSession(
        academic_year=2026, semester=Semester.ODD,
        section_id=e["sec2"].id, subject_id=e["subj1"].id,
        laboratory_id=e["lab2"].id, faculty_id=e["fac2"].id,
        time_slot_id=e["slot2"].id, source_type=SourceType.CSV_IMPORT
    )
    result = UpstreamValidationService.validate_btech_schedule_sync(
        db=db_session, sessions=[sess1, sess2]
    )
    assert result.success is True
    assert len(result.errors) == 0

