import json
import logging
import re
import uuid
from typing import List, Dict, Any, Optional, Tuple, Set

from pydantic import ValidationError
from sqlalchemy import select, delete
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.models.user import User, UserRole
from backend.app.models.academic import Department, Faculty, Subject, TimeSlot, DayOfWeek
from backend.app.models.student import Student, DegreeProgram
from backend.app.models.preference import StudentAvailability, StudentPreference, StudentLabExperience
from backend.app.schemas.ingestion import StudentCandidateImportRow
from backend.app.schemas.integrations import (
    GoogleSheetsConfigStatus,
    GoogleSheetsPreviewResponse,
    GoogleSheetsSyncResponse
)
from backend.app.services.audit_service import AuditService

logger = logging.getLogger(__name__)

# Canonical field to expected header variations mapping
HEADER_ALIASES: Dict[str, List[str]] = {
    "registration_number": [
        "registration number", "roll number", "reg no", "roll no",
        "reg number", "id number", "registration_number", "roll_number", "student id"
    ],
    "full_name": [
        "full name", "name", "student name", "candidate name", "full_name"
    ],
    "email": [
        "email", "email address", "email id", "student email", "mail"
    ],
    "degree_program": [
        "degree", "program", "degree program", "course", "degree_program"
    ],
    "department_code": [
        "department", "dept", "department code", "branch", "dept code", "department_code"
    ],
    "enrollment_year": [
        "enrollment year", "admission year", "year of admission", "joining year", "year", "enrollment_year"
    ],
    "guide_employee_id": [
        "guide", "supervisor", "guide employee id", "faculty guide", "guide emp id",
        "advisor", "guide_faculty", "guide_employee_id"
    ],
    "research_area": [
        "research area", "specialization", "domain", "area of research", "research topic", "research_area"
    ],
    "is_eligible": [
        "eligible", "is eligible", "is_eligible", "eligibility"
    ],
    "preferences": [
        "preferences", "preferred subjects", "course preferences", "subject preferences", "preference 1", "choices"
    ],
    "experience": [
        "experience", "lab experience", "prior experience", "handled labs", "experience in labs"
    ],
    "unavailable_slots": [
        "unavailable slots", "unavailable time slots", "unavailable slots/times", "busy slots", "unavailability", "unavailable"
    ],
}


class GoogleSheetsService:
    # Class-level mock sheet data provider for testing/mocking
    _mock_data_provider = None

    @classmethod
    def set_mock_data_provider(cls, provider):
        """Allows injecting mock sheet rows for unit testing without live Google API."""
        cls._mock_data_provider = provider

    @classmethod
    def get_config_status(cls) -> GoogleSheetsConfigStatus:
        """Checks whether Google Sheets integration is configured."""
        has_file = bool(settings.GOOGLE_SERVICE_ACCOUNT_FILE)
        has_info = bool(settings.GOOGLE_SERVICE_ACCOUNT_INFO)
        has_sheet = bool(settings.GOOGLE_SHEETS_SPREADSHEET_ID)

        configured = (has_file or has_info or cls._mock_data_provider is not None) and has_sheet
        auth_type = "service_account_file" if has_file else ("service_account_info" if has_info else ("mock" if cls._mock_data_provider else None))

        if configured:
            message = "Google Sheets API integration is configured and ready."
        else:
            missing = []
            if not (has_file or has_info or cls._mock_data_provider):
                missing.append("service account credentials (GOOGLE_SERVICE_ACCOUNT_FILE or GOOGLE_SERVICE_ACCOUNT_INFO)")
            if not has_sheet:
                missing.append("GOOGLE_SHEETS_SPREADSHEET_ID")
            message = f"Google Sheets integration is not configured. Missing: {', '.join(missing)}."

        return GoogleSheetsConfigStatus(
            configured=configured,
            spreadsheet_id=settings.GOOGLE_SHEETS_SPREADSHEET_ID,
            worksheet_name=settings.GOOGLE_SHEETS_WORKSHEET_NAME,
            auth_type=auth_type,
            message=message
        )

    @classmethod
    def fetch_raw_sheet_values(
        cls,
        spreadsheet_id: Optional[str] = None,
        worksheet_name: Optional[str] = None
    ) -> List[List[Any]]:
        """Fetches 2D matrix of raw values from Google Sheets or mock provider."""
        if cls._mock_data_provider is not None:
            return cls._mock_data_provider(spreadsheet_id, worksheet_name)

        sheet_id = spreadsheet_id or settings.GOOGLE_SHEETS_SPREADSHEET_ID
        ws_name = worksheet_name or settings.GOOGLE_SHEETS_WORKSHEET_NAME or "Form Responses 1"

        if not sheet_id:
            raise ValueError("Spreadsheet ID is required but not configured.")

        # Real Google API invocation
        try:
            from google.oauth2 import service_account
            from googleapiclient.discovery import build

            scopes = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
            creds = None

            if settings.GOOGLE_SERVICE_ACCOUNT_INFO:
                info = json.loads(settings.GOOGLE_SERVICE_ACCOUNT_INFO)
                creds = service_account.Credentials.from_service_account_info(info, scopes=scopes)
            elif settings.GOOGLE_SERVICE_ACCOUNT_FILE:
                creds = service_account.Credentials.from_service_account_file(settings.GOOGLE_SERVICE_ACCOUNT_FILE, scopes=scopes)
            else:
                raise ValueError("No Google Service Account credentials configured.")

            service = build("sheets", "v4", credentials=creds)
            sheet_range = f"{ws_name}!A1:Z1000"
            result = service.spreadsheets().values().get(spreadsheetId=sheet_id, range=sheet_range).execute()
            return result.get("values", [])
        except Exception as e:
            logger.error(f"Google Sheets API error: {e}")
            raise RuntimeError(f"Failed to fetch data from Google Sheets: {str(e)}")

    @classmethod
    def normalize_header(cls, raw_header: str) -> Optional[str]:
        """Maps a raw column header to its canonical field name."""
        clean = re.sub(r"[^a-zA-Z0-9 ]", "", raw_header).strip().lower()
        clean_compact = clean.replace(" ", "_")

        for canonical, aliases in HEADER_ALIASES.items():
            if clean in aliases or clean_compact in aliases:
                return canonical
            # Partial substring matching for flexible forms questions
            for alias in aliases:
                if alias in clean or clean in alias:
                    return canonical
        return None

    @classmethod
    def parse_rows(cls, raw_values: List[List[Any]]) -> List[Dict[str, Any]]:
        """Parses sheet raw 2D values into normalized dictionaries."""
        if not raw_values or len(raw_values) < 2:
            return []

        header_row = raw_values[0]
        header_mapping: Dict[int, str] = {}
        for col_idx, col_name in enumerate(header_row):
            canonical = cls.normalize_header(str(col_name))
            if canonical:
                header_mapping[col_idx] = canonical

        parsed_rows: List[Dict[str, Any]] = []
        for row_idx, row in enumerate(raw_values[1:], start=2):
            if not any(row):
                continue
            row_dict: Dict[str, Any] = {"_row_number": row_idx}
            for col_idx, val in enumerate(row):
                if col_idx in header_mapping:
                    field = header_mapping[col_idx]
                    str_val = str(val).strip() if val is not None else ""
                    row_dict[field] = str_val
            parsed_rows.append(row_dict)

        return parsed_rows

    @classmethod
    def normalize_degree(cls, raw: str) -> DegreeProgram:
        """Normalizes free-text degree entry into DegreeProgram enum."""
        clean = raw.strip().upper().replace(".", "").replace(" ", "")
        if "MTECH" in clean or "MASTER" in clean:
            return DegreeProgram.MTECH
        if "PHD" in clean or "DOCTOR" in clean:
            return DegreeProgram.PHD
        # Default fallback attempt
        try:
            return DegreeProgram(raw.strip().upper())
        except ValueError:
            raise ValueError(f"Invalid degree program '{raw}'. Expected MTECH or PHD.")

    @classmethod
    def parse_preferences(cls, pref_str: Optional[str]) -> List[Tuple[str, int]]:
        """
        Parses comma or semicolon separated subject preferences.
        Supports 'CS101, CS102' (ranks 1, 2) or 'CS101: 1, CS102: 2'.
        """
        if not pref_str or not pref_str.strip():
            return []
        items = [i.strip() for i in re.split(r"[,;\n]+", pref_str) if i.strip()]
        result: List[Tuple[str, int]] = []
        for idx, item in enumerate(items, start=1):
            if ":" in item:
                parts = item.split(":")
                subj = parts[0].strip().upper()
                try:
                    rank = int(parts[1].strip())
                except ValueError:
                    rank = idx
            else:
                subj = item.upper()
                rank = idx
            if subj and 1 <= rank <= 5:
                result.append((subj, rank))
        return result

    @classmethod
    def parse_experience(cls, exp_str: Optional[str]) -> List[Tuple[str, int]]:
        """
        Parses comma or semicolon separated lab experience entries.
        Supports 'CS101: 2, CS102: 1' or 'CS101'.
        """
        if not exp_str or not exp_str.strip():
            return []
        items = [i.strip() for i in re.split(r"[,;\n]+", exp_str) if i.strip()]
        result: List[Tuple[str, int]] = []
        for item in items:
            if ":" in item:
                parts = item.split(":")
                subj = parts[0].strip().upper()
                try:
                    years = max(1, int(parts[1].strip()))
                except ValueError:
                    years = 1
            else:
                subj = item.upper()
                years = 1
            if subj:
                result.append((subj, years))
        return result

    @classmethod
    def parse_unavailable_slots(cls, slots_str: Optional[str]) -> List[Tuple[DayOfWeek, int]]:
        """
        Parses unavailable slot strings (e.g. 'MONDAY_1, WEDNESDAY_2', 'Monday Slot 1').
        Missing slots = AVAILABLE (exception-based semantics).
        """
        if not slots_str or not slots_str.strip():
            return []
        items = [i.strip() for i in re.split(r"[,;\n]+", slots_str) if i.strip()]
        result: List[Tuple[DayOfWeek, int]] = []
        day_names = {
            "monday": DayOfWeek.MONDAY,
            "tuesday": DayOfWeek.TUESDAY,
            "wednesday": DayOfWeek.WEDNESDAY,
            "thursday": DayOfWeek.THURSDAY,
            "friday": DayOfWeek.FRIDAY,
        }
        for item in items:
            clean = item.lower().replace("_", " ").replace("-", " ")
            found_day = None
            found_slot = None
            for d_name, d_enum in day_names.items():
                if d_name in clean:
                    found_day = d_enum
                    break
            # Find slot index 1..4
            slot_matches = re.findall(r"\b([1-4])\b", clean)
            if slot_matches:
                found_slot = int(slot_matches[0])
            elif "slot 1" in clean:
                found_slot = 1
            elif "slot 2" in clean:
                found_slot = 2
            elif "slot 3" in clean:
                found_slot = 3
            elif "slot 4" in clean:
                found_slot = 4

            if found_day and found_slot:
                result.append((found_day, found_slot))
        return result

    @classmethod
    def preview_sync(
        cls,
        db: Session,
        spreadsheet_id: Optional[str] = None,
        worksheet_name: Optional[str] = None
    ) -> GoogleSheetsPreviewResponse:
        """
        Dry-run inspection of candidate responses from Google Sheets.
        Detects additions, updates, duplicate registration numbers, and validation errors.
        """
        raw_values = cls.fetch_raw_sheet_values(spreadsheet_id, worksheet_name)
        parsed_rows = cls.parse_rows(raw_values)

        response = GoogleSheetsPreviewResponse()
        response.total_rows = len(parsed_rows)

        if not parsed_rows:
            return response

        # Check duplicate registration numbers in sheet
        reg_seen: Dict[str, List[int]] = {}
        for r in parsed_rows:
            reg = str(r.get("registration_number", "")).strip().upper()
            row_no = r["_row_number"]
            if reg:
                reg_seen.setdefault(reg, []).append(row_no)

        duplicates = [reg for reg, rows in reg_seen.items() if len(rows) > 1]
        response.duplicate_registration_numbers = duplicates

        # Existing registration numbers in DB
        existing_students = set(
            db.execute(select(Student.registration_number)).scalars().all()
        )

        valid_count = 0
        rows_to_create = 0
        rows_to_update = 0

        for r in parsed_rows:
            row_no = r["_row_number"]
            reg = str(r.get("registration_number", "")).strip().upper()
            email = str(r.get("email", "")).strip()

            # Row validation
            errors = []
            if not reg:
                errors.append("Missing registration number.")
            if not email:
                errors.append("Missing email address.")
            if not r.get("full_name"):
                errors.append("Missing full name.")
            if not r.get("department_code"):
                errors.append("Missing department code.")

            degree_val = None
            if r.get("degree_program"):
                try:
                    degree_val = cls.normalize_degree(r["degree_program"])
                except Exception as ex:
                    errors.append(str(ex))
            else:
                errors.append("Missing degree program.")

            year_val = None
            if r.get("enrollment_year"):
                try:
                    year_val = int(r["enrollment_year"])
                    if not (2000 <= year_val <= 2100):
                        errors.append(f"Enrollment year {year_val} out of range [2000, 2100].")
                except ValueError:
                    errors.append(f"Invalid enrollment year '{r.get('enrollment_year')}'.")
            else:
                errors.append("Missing enrollment year.")

            if reg in duplicates:
                errors.append(f"Duplicate registration number '{reg}' detected across rows {reg_seen[reg]}.")

            if errors:
                response.validation_errors.append({
                    "row_number": row_no,
                    "registration_number": reg or "UNKNOWN",
                    "errors": errors
                })
            else:
                valid_count += 1
                if reg in existing_students:
                    rows_to_update += 1
                else:
                    rows_to_create += 1

            # Sample row for preview (up to 5)
            if len(response.sample_rows) < 5:
                response.sample_rows.append({
                    "row_number": row_no,
                    "registration_number": reg,
                    "full_name": r.get("full_name", ""),
                    "email": email,
                    "degree_program": degree_val.value if degree_val else r.get("degree_program", ""),
                    "department_code": str(r.get("department_code", "")).upper(),
                    "enrollment_year": year_val or r.get("enrollment_year", ""),
                    "status": "DUPLICATE" if reg in duplicates else ("UPDATE" if reg in existing_students else "CREATE")
                })

        response.valid_count = valid_count
        response.rows_to_create = rows_to_create
        response.rows_to_update = rows_to_update

        if duplicates:
            response.warnings.append(
                f"Found {len(duplicates)} duplicate registration number(s) in the sheet. Duplicates must be resolved before sync."
            )

        return response

    @classmethod
    def sync_google_sheet(
        cls,
        db: Session,
        actor_id: uuid.UUID,
        spreadsheet_id: Optional[str] = None,
        worksheet_name: Optional[str] = None
    ) -> GoogleSheetsSyncResponse:
        """
        Executes full transactional synchronization from Google Sheets.
        If duplicates or validation errors are present, rolls back completely.
        Logs audit record with summary.
        """
        preview = cls.preview_sync(db, spreadsheet_id, worksheet_name)

        if preview.duplicate_registration_numbers:
            return GoogleSheetsSyncResponse(
                success=False,
                total_processed=preview.total_rows,
                errors=[{
                    "message": f"Synchronization rejected: duplicate registration numbers found: {', '.join(preview.duplicate_registration_numbers)}."
                }],
                message="Sync aborted due to duplicate registration numbers in sheet."
            )

        if preview.validation_errors:
            return GoogleSheetsSyncResponse(
                success=False,
                total_processed=preview.total_rows,
                errors=preview.validation_errors,
                message=f"Sync aborted due to {len(preview.validation_errors)} row validation errors."
            )

        # Re-fetch and parse rows for insertion
        raw_values = cls.fetch_raw_sheet_values(spreadsheet_id, worksheet_name)
        parsed_rows = cls.parse_rows(raw_values)

        inserted_count = 0
        updated_count = 0

        try:
            for r in parsed_rows:
                reg = str(r["registration_number"]).strip().upper()
                email = str(r["email"]).strip()
                full_name = str(r["full_name"]).strip()
                dept_code = str(r["department_code"]).strip().upper()
                degree = cls.normalize_degree(r["degree_program"])
                year = int(r["enrollment_year"])
                guide_emp_id = str(r.get("guide_employee_id", "")).strip() or None
                research_area = str(r.get("research_area", "")).strip() or None
                is_eligible_raw = str(r.get("is_eligible", "true")).strip().lower()
                is_eligible = is_eligible_raw not in ("false", "0", "no", "inactive")

                # 1. Department
                dept = db.execute(select(Department).where(Department.code == dept_code)).scalar_one_or_none()
                if not dept:
                    dept = Department(code=dept_code, name=f"Department of {dept_code}")
                    db.add(dept)
                    db.flush()

                # 2. Guide Faculty (optional)
                guide_id = None
                if guide_emp_id:
                    fac = db.execute(select(Faculty).where(Faculty.employee_id == guide_emp_id)).scalar_one_or_none()
                    if fac:
                        guide_id = fac.id

                # 3. User Identity
                user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
                if not user:
                    user = User(
                        email=email,
                        role=UserRole.STUDENT,
                        is_active=True
                    )
                    db.add(user)
                    db.flush()

                # 4. Student Profile
                student = db.execute(select(Student).where(Student.registration_number == reg)).scalar_one_or_none()
                if not student:
                    student = Student(
                        user_id=user.id,
                        registration_number=reg,
                        full_name=full_name,
                        department_id=dept.id,
                        degree_program=degree,
                        enrollment_year=year,
                        guide_faculty_id=guide_id,
                        research_area=research_area,
                        is_eligible=is_eligible
                    )
                    db.add(student)
                    db.flush()
                    inserted_count += 1
                else:
                    student.full_name = full_name
                    student.department_id = dept.id
                    student.degree_program = degree
                    student.enrollment_year = year
                    student.guide_faculty_id = guide_id
                    student.research_area = research_area
                    student.is_eligible = is_eligible
                    db.flush()
                    updated_count += 1

                # 5. Preferences (if specified)
                pref_entries = cls.parse_preferences(r.get("preferences"))
                if pref_entries:
                    # Clear old preferences for this student
                    db.execute(delete(StudentPreference).where(StudentPreference.student_id == student.id))
                    for subj_code, rank in pref_entries:
                        subj = db.execute(select(Subject).where(Subject.code == subj_code)).scalar_one_or_none()
                        if subj:
                            pref = StudentPreference(
                                student_id=student.id,
                                subject_id=subj.id,
                                preference_rank=rank
                            )
                            db.add(pref)

                # 6. Lab Experience (if specified)
                exp_entries = cls.parse_experience(r.get("experience"))
                if exp_entries:
                    db.execute(delete(StudentLabExperience).where(StudentLabExperience.student_id == student.id))
                    for subj_code, yrs in exp_entries:
                        subj = db.execute(select(Subject).where(Subject.code == subj_code)).scalar_one_or_none()
                        if subj:
                            exp = StudentLabExperience(
                                student_id=student.id,
                                subject_id=subj.id,
                                years_handled=yrs
                            )
                            db.add(exp)

                # 7. Unavailability (exception-based: missing = available)
                unavail_slots = cls.parse_unavailable_slots(r.get("unavailable_slots"))
                if unavail_slots:
                    db.execute(delete(StudentAvailability).where(StudentAvailability.student_id == student.id))
                    for day_enum, slot_idx in unavail_slots:
                        slot = db.execute(select(TimeSlot).where(
                            TimeSlot.day_of_week == day_enum,
                            TimeSlot.slot_index == slot_idx
                        )).scalar_one_or_none()
                        if slot:
                            unavail = StudentAvailability(
                                student_id=student.id,
                                time_slot_id=slot.id,
                                is_available=False,
                                reason="Google Form Response Unavailability"
                            )
                            db.add(unavail)

            db.commit()

            # Audit Logging (Safe: no secrets logged)
            AuditService.log(
                db=db,
                actor_id=actor_id,
                actor_role="ADMIN",
                action="GOOGLE_SHEET_SYNC",
                entity_name="students",
                entity_id=uuid.uuid4(),
                changes={
                    "records_inserted": inserted_count,
                    "records_updated": updated_count,
                    "total_processed": len(parsed_rows),
                    "spreadsheet_id": spreadsheet_id or settings.GOOGLE_SHEETS_SPREADSHEET_ID,
                    "worksheet_name": worksheet_name or settings.GOOGLE_SHEETS_WORKSHEET_NAME
                }
            )

            return GoogleSheetsSyncResponse(
                success=True,
                records_inserted=inserted_count,
                records_updated=updated_count,
                total_processed=len(parsed_rows),
                message=f"Successfully synchronized {len(parsed_rows)} candidate records ({inserted_count} created, {updated_count} updated)."
            )
        except Exception as e:
            db.rollback()
            logger.error(f"Google Sheet synchronization failed: {e}", exc_info=True)
            return GoogleSheetsSyncResponse(
                success=False,
                total_processed=len(parsed_rows),
                errors=[{"message": str(e)}],
                message="Synchronization failed and was safely rolled back."
            )
