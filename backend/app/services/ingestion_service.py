import csv
import io
import uuid
from datetime import time
from typing import List, Dict, Any, Union, Optional
import openpyxl
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.config import settings, CurricularYearPolicy
from backend.app.models.user import User, UserRole
from backend.app.models.academic import (
    Department, Faculty, Laboratory, Subject, BTechSection, TimeSlot, DayOfWeek
)
from backend.app.models.student import Student, DegreeProgram
from backend.app.models.session import BTechLabSession, Semester, SourceType
from backend.app.models.preference import (
    StudentAvailability, StudentPreference, StudentLabExperience
)
from backend.app.models.timetable import ConflictCategory
from backend.app.schemas.common import DiagnosticError, ServiceResult
from backend.app.schemas.ingestion import (
    BTechSessionImportRow,
    StudentCandidateImportRow,
    StudentPreferenceImportRow,
    StudentExperienceImportRow,
    StudentAvailabilityImportRow,
    IngestionReport
)
from backend.app.services.upstream_validation_service import UpstreamValidationService

# Standard university slot timing mapping
SLOT_TIMINGS: Dict[int, tuple[time, time]] = {
    1: (time(9, 0), time(11, 0)),
    2: (time(11, 0), time(13, 0)),
    3: (time(13, 0), time(15, 0)),
    4: (time(15, 0), time(17, 0)),
}


class IngestionService:
    @staticmethod
    def _parse_tabular_data(file_bytes: bytes, filename: str) -> List[Dict[str, Any]]:
        """Parses CSV or XLSX into a list of row dictionaries."""
        rows: List[Dict[str, Any]] = []
        if filename.endswith(".csv"):
            text = file_bytes.decode("utf-8-sig")
            reader = csv.DictReader(io.StringIO(text))
            for row in reader:
                rows.append({k.strip(): v.strip() for k, v in row.items() if k})
        elif filename.endswith((".xlsx", ".xls")):
            wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True)
            sheet = wb.active
            headers = [str(cell.value).strip() for cell in sheet[1] if cell.value is not None]
            for row_cells in sheet.iter_rows(min_row=2, values_only=True):
                if not any(row_cells):
                    continue
                row_dict = {}
                for idx, val in enumerate(row_cells[:len(headers)]):
                    row_dict[headers[idx]] = str(val).strip() if val is not None else ""
                rows.append(row_dict)
        else:
            raise ValueError(f"Unsupported file format for '{filename}'. Must be CSV or XLSX.")
        return rows

    @classmethod
    def import_btech_sessions(
        cls,
        db: Session,
        file_bytes: bytes,
        filename: str,
        policy: Optional[CurricularYearPolicy] = None
    ) -> ServiceResult[IngestionReport]:
        """
        Ingests B.Tech Lab Sessions from CSV or XLSX.
        Resolves or creates related entities (Department, Faculty, Laboratory, Subject, Section, TimeSlot).
        Runs upstream timetable validation before committing.
        """
        report = IngestionReport()
        active_policy = policy or settings.CURRICULAR_YEAR_POLICY

        try:
            raw_rows = cls._parse_tabular_data(file_bytes, filename)
        except Exception as e:
            return ServiceResult(
                success=False,
                errors=[DiagnosticError(row_number=0, field="file", category=ConflictCategory.F, message=str(e))]
            )

        report.total_records_processed = len(raw_rows)
        validated_rows: List[BTechSessionImportRow] = []

        for idx, raw in enumerate(raw_rows):
            line_no = idx + 2
            try:
                validated = BTechSessionImportRow(**raw)
                validated_rows.append(validated)
            except ValidationError as ve:
                report.failed_records += 1
                for err in ve.errors():
                    field_name = ".".join(str(loc) for loc in err["loc"])
                    report.errors.append(DiagnosticError(
                        row_number=line_no,
                        field=field_name,
                        category=ConflictCategory.F,
                        message=f"Validation error on row {line_no}: {err['msg']}"
                    ))

        if report.failed_records > 0:
            return ServiceResult(success=False, data=report, errors=report.errors)

        created_sessions: List[BTechLabSession] = []

        for idx, row in enumerate(validated_rows):
            # 1. Department
            dept = db.execute(select(Department).where(Department.code == row.department_code)).scalar_one_or_none()
            if not dept:
                dept = Department(code=row.department_code, name=f"Department of {row.department_code}")
                db.add(dept)
                db.flush()

            # 2. Subject
            subj_year = row.subject_year if row.subject_year is not None else row.btech_year
            subj = db.execute(select(Subject).where(Subject.code == row.subject_code)).scalar_one_or_none()
            if not subj:
                subj = Subject(
                    code=row.subject_code,
                    name=row.subject_name or f"{row.subject_code} Laboratory",
                    department_id=dept.id,
                    btech_year=subj_year,
                    is_c_programming=row.is_c_programming
                )
                db.add(subj)
                db.flush()

            # 3. Laboratory
            lab = db.execute(select(Laboratory).where(Laboratory.room_number == row.laboratory_room)).scalar_one_or_none()
            if not lab:
                lab = Laboratory(
                    room_number=row.laboratory_room,
                    building=row.laboratory_building or "Main Complex",
                    workstation_capacity=row.laboratory_capacity or 60,
                    is_operational=True
                )
                db.add(lab)
                db.flush()

            # 4. Faculty
            fac = db.execute(select(Faculty).where(Faculty.employee_id == row.faculty_employee_id)).scalar_one_or_none()
            if not fac:
                fac = Faculty(
                    employee_id=row.faculty_employee_id,
                    full_name=row.faculty_name or f"Faculty {row.faculty_employee_id}",
                    email=row.faculty_email or f"{row.faculty_employee_id.lower()}@university.edu",
                    department_id=dept.id
                )
                db.add(fac)
                db.flush()

            # 5. BTech Section
            sec = db.execute(select(BTechSection).where(
                BTechSection.academic_year == row.academic_year,
                BTechSection.department_id == dept.id,
                BTechSection.btech_year == row.btech_year,
                BTechSection.section_name == row.section_name
            )).scalar_one_or_none()
            if not sec:
                sec = BTechSection(
                    academic_year=row.academic_year,
                    department_id=dept.id,
                    btech_year=row.btech_year,
                    section_name=row.section_name
                )
                db.add(sec)
                db.flush()

            # 6. TimeSlot
            slot = db.execute(select(TimeSlot).where(
                TimeSlot.day_of_week == row.day_of_week,
                TimeSlot.slot_index == row.slot_index
            )).scalar_one_or_none()
            if not slot:
                st, et = SLOT_TIMINGS[row.slot_index]
                slot = TimeSlot(
                    day_of_week=row.day_of_week,
                    slot_index=row.slot_index,
                    start_time=st,
                    end_time=et
                )
                db.add(slot)
                db.flush()

            # Create session
            session_record = BTechLabSession(
                academic_year=row.academic_year,
                semester=row.semester,
                section_id=sec.id,
                subject_id=subj.id,
                laboratory_id=lab.id,
                faculty_id=fac.id,
                time_slot_id=slot.id,
                is_active=True,
                source_type=SourceType.CSV_IMPORT
            )
            created_sessions.append(session_record)

        # Run Upstream Validation on created sessions
        validation_result = UpstreamValidationService.validate_btech_schedule_sync(
            db=db,
            sessions=created_sessions,
            policy=active_policy
        )

        if not validation_result.success:
            report.failed_records = len(created_sessions)
            report.errors.extend(validation_result.errors)
            return ServiceResult(success=False, data=report, errors=report.errors)

        # Commit all sessions if validation passed
        for sess in created_sessions:
            db.add(sess)
        db.commit()

        report.records_inserted = len(created_sessions)
        return ServiceResult(success=True, data=report, errors=[])

    @classmethod
    def import_students(
        cls,
        db: Session,
        file_bytes: bytes,
        filename: str
    ) -> ServiceResult[IngestionReport]:
        """
        Ingests M.Tech and Ph.D. Teaching Assistant candidates.
        Creates associated User records and links them to Student entities.
        """
        report = IngestionReport()
        try:
            raw_rows = cls._parse_tabular_data(file_bytes, filename)
        except Exception as e:
            return ServiceResult(
                success=False,
                errors=[DiagnosticError(row_number=0, field="file", category=ConflictCategory.F, message=str(e))]
            )

        report.total_records_processed = len(raw_rows)
        validated_rows: List[StudentCandidateImportRow] = []

        for idx, raw in enumerate(raw_rows):
            line_no = idx + 2
            try:
                validated = StudentCandidateImportRow(**raw)
                validated_rows.append(validated)
            except ValidationError as ve:
                report.failed_records += 1
                for err in ve.errors():
                    field_name = ".".join(str(loc) for loc in err["loc"])
                    report.errors.append(DiagnosticError(
                        row_number=line_no,
                        field=field_name,
                        category=ConflictCategory.F,
                        message=f"Student validation error on row {line_no}: {err['msg']}"
                    ))

        if report.failed_records > 0:
            return ServiceResult(success=False, data=report, errors=report.errors)

        for row in validated_rows:
            # 1. Department
            dept = db.execute(select(Department).where(Department.code == row.department_code)).scalar_one_or_none()
            if not dept:
                dept = Department(code=row.department_code, name=f"Department of {row.department_code}")
                db.add(dept)
                db.flush()

            # 2. Guide Faculty (optional)
            guide_id = None
            if row.guide_employee_id:
                fac = db.execute(select(Faculty).where(Faculty.employee_id == row.guide_employee_id)).scalar_one_or_none()
                if fac:
                    guide_id = fac.id

            # 3. User Identity
            user = db.execute(select(User).where(User.email == str(row.email))).scalar_one_or_none()
            if not user:
                user = User(
                    email=str(row.email),
                    role=UserRole.STUDENT,
                    is_active=True
                )
                db.add(user)
                db.flush()

            # 4. Student Profile
            student = db.execute(select(Student).where(Student.registration_number == row.registration_number)).scalar_one_or_none()
            if not student:
                student = Student(
                    user_id=user.id,
                    registration_number=row.registration_number,
                    full_name=row.full_name,
                    department_id=dept.id,
                    degree_program=row.degree_program,
                    enrollment_year=row.enrollment_year,
                    guide_faculty_id=guide_id,
                    research_area=row.research_area,
                    is_eligible=row.is_eligible
                )
                db.add(student)
                report.records_inserted += 1
            else:
                student.full_name = row.full_name
                student.department_id = dept.id
                student.degree_program = row.degree_program
                student.enrollment_year = row.enrollment_year
                student.guide_faculty_id = guide_id
                student.research_area = row.research_area
                student.is_eligible = row.is_eligible
                report.records_updated += 1

        db.commit()
        return ServiceResult(success=True, data=report, errors=[])
