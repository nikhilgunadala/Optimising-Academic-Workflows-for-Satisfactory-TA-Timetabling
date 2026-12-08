import io
import openpyxl
import pytest
from sqlalchemy import select

from backend.app.core.config import CurricularYearPolicy
from backend.app.models import (
    BTechLabSession, Student, User, Department, Faculty, DegreeProgram
)
from backend.app.services.ingestion_service import IngestionService


def test_import_btech_sessions_csv(db_session):
    """Test importing valid B.Tech sessions from CSV format."""
    csv_content = """academic_year,semester,btech_year,section_name,department_code,subject_code,subject_name,subject_year,is_c_programming,laboratory_room,laboratory_building,laboratory_capacity,faculty_employee_id,faculty_name,faculty_email,day_of_week,slot_index
2026,ODD,1,Sec-A,CSE,CS101L,C Programming Lab,1,true,LAB-101,Main,60,FAC-001,Dr. John,john@univ.edu,MONDAY,1
2026,ODD,1,Sec-B,CSE,CS101L,C Programming Lab,1,true,LAB-102,Main,60,FAC-002,Dr. Jane,jane@univ.edu,MONDAY,2
"""
    result = IngestionService.import_btech_sessions(
        db=db_session,
        file_bytes=csv_content.encode("utf-8"),
        filename="btech_sessions.csv",
        policy=CurricularYearPolicy.STRICT
    )
    assert result.success is True
    assert result.data.records_inserted == 2

    sessions = list(db_session.execute(select(BTechLabSession)).scalars().all())
    assert len(sessions) == 2


def test_import_btech_sessions_xlsx(db_session):
    """Test importing valid B.Tech sessions from XLSX format."""
    wb = openpyxl.Workbook()
    ws = wb.active
    headers = [
        "academic_year", "semester", "btech_year", "section_name", "department_code",
        "subject_code", "subject_name", "subject_year", "is_c_programming",
        "laboratory_room", "laboratory_building", "laboratory_capacity",
        "faculty_employee_id", "faculty_name", "faculty_email", "day_of_week", "slot_index"
    ]
    ws.append(headers)
    ws.append([2026, "ODD", 2, "Sec-A", "CSE", "CS201L", "DS Lab", 2, False, "LAB-201", "West", 50, "FAC-010", "Dr. Bob", "bob@univ.edu", "TUESDAY", 1])
    ws.append([2026, "ODD", 2, "Sec-B", "CSE", "CS201L", "DS Lab", 2, False, "LAB-202", "West", 50, "FAC-011", "Dr. Ann", "ann@univ.edu", "TUESDAY", 2])

    stream = io.BytesIO()
    wb.save(stream)
    xlsx_bytes = stream.getvalue()

    result = IngestionService.import_btech_sessions(
        db=db_session,
        file_bytes=xlsx_bytes,
        filename="btech_sessions.xlsx",
        policy=CurricularYearPolicy.STRICT
    )
    assert result.success is True
    assert result.data.records_inserted == 2


def test_import_btech_sessions_malformed_row(db_session):
    """Test that malformed rows with invalid slot index are rejected with diagnostics."""
    bad_csv = """academic_year,semester,btech_year,section_name,department_code,subject_code,subject_name,subject_year,is_c_programming,laboratory_room,faculty_employee_id,day_of_week,slot_index
2026,ODD,1,Sec-A,CSE,CS101L,C Lab,1,true,LAB-101,FAC-001,MONDAY,99
"""
    result = IngestionService.import_btech_sessions(
        db=db_session,
        file_bytes=bad_csv.encode("utf-8"),
        filename="bad_sessions.csv"
    )
    assert result.success is False
    assert result.data.failed_records == 1
    assert any("slot_index" in err.field for err in result.errors)


def test_import_students_csv(db_session):
    """Test importing student candidates with user creation and guide faculty linking."""
    # Pre-create guide faculty
    dept = Department(code="CSE", name="Computer Science")
    db_session.add(dept)
    db_session.flush()

    fac = Faculty(department_id=dept.id, employee_id="GUIDE-001", full_name="Dr. Advisor", email="advisor@univ.edu")
    db_session.add(fac)
    db_session.commit()

    student_csv = """registration_number,full_name,email,degree_program,department_code,enrollment_year,guide_employee_id,research_area,is_eligible
2025MTECHCSE01,Aakash Sharma,aakash@univ.edu,MTECH,CSE,2025,,,true
2023PHDCSE01,Priyanka Sen,priyanka@univ.edu,PHD,CSE,2023,GUIDE-001,Distributed Systems,true
"""
    result = IngestionService.import_students(
        db=db_session,
        file_bytes=student_csv.encode("utf-8"),
        filename="students.csv"
    )
    assert result.success is True
    assert result.data.records_inserted == 2

    # Verify student records
    mtech = db_session.execute(select(Student).where(Student.registration_number == "2025MTECHCSE01")).scalar_one()
    phd = db_session.execute(select(Student).where(Student.registration_number == "2023PHDCSE01")).scalar_one()

    assert mtech.degree_program == DegreeProgram.MTECH
    assert phd.degree_program == DegreeProgram.PHD
    assert phd.guide_faculty_id == fac.id
    assert phd.research_area == "Distributed Systems"

    # Verify user records created
    user_mtech = db_session.get(User, mtech.user_id)
    assert user_mtech.email == "aakash@univ.edu"

