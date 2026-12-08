from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field, field_validator
from backend.app.models.academic import DayOfWeek
from backend.app.models.student import DegreeProgram
from backend.app.models.session import Semester
from backend.app.schemas.common import DiagnosticError


class BTechSessionImportRow(BaseModel):
    academic_year: int = Field(..., ge=2000, le=2100)
    semester: Semester
    btech_year: int = Field(..., ge=1, le=4)
    section_name: str = Field(..., min_length=1, max_length=20)
    department_code: str = Field(..., min_length=1, max_length=10)
    subject_code: str = Field(..., min_length=1, max_length=20)
    subject_name: Optional[str] = None
    subject_year: Optional[int] = Field(None, ge=1, le=4)
    is_c_programming: bool = False
    laboratory_room: str = Field(..., min_length=1, max_length=50)
    laboratory_building: Optional[str] = "Main Building"
    laboratory_capacity: Optional[int] = 60
    faculty_employee_id: str = Field(..., min_length=1, max_length=50)
    faculty_name: Optional[str] = None
    faculty_email: Optional[EmailStr] = None
    day_of_week: DayOfWeek
    slot_index: int = Field(..., ge=1, le=4)

    @field_validator("department_code", "subject_code", "section_name", "laboratory_room", "faculty_employee_id")
    @classmethod
    def strip_strings(cls, v: str) -> str:
        return v.strip()


class StudentCandidateImportRow(BaseModel):
    registration_number: str = Field(..., min_length=1, max_length=50)
    full_name: str = Field(..., min_length=1, max_length=150)
    email: EmailStr
    degree_program: DegreeProgram
    department_code: str = Field(..., min_length=1, max_length=10)
    enrollment_year: int = Field(..., ge=2000, le=2100)
    guide_employee_id: Optional[str] = None
    research_area: Optional[str] = None
    is_eligible: bool = True

    @field_validator("registration_number", "full_name", "department_code")
    @classmethod
    def strip_strings(cls, v: str) -> str:
        return v.strip()


class StudentPreferenceImportRow(BaseModel):
    registration_number: str = Field(..., min_length=1, max_length=50)
    subject_code: str = Field(..., min_length=1, max_length=20)
    preference_rank: int = Field(..., ge=1, le=5)


class StudentExperienceImportRow(BaseModel):
    registration_number: str = Field(..., min_length=1, max_length=50)
    subject_code: str = Field(..., min_length=1, max_length=20)
    years_handled: int = Field(..., ge=1)


class StudentAvailabilityImportRow(BaseModel):
    registration_number: str = Field(..., min_length=1, max_length=50)
    day_of_week: DayOfWeek
    slot_index: int = Field(..., ge=1, le=4)
    is_available: bool = False
    reason: Optional[str] = None


class IngestionReport(BaseModel):
    total_records_processed: int = 0
    records_inserted: int = 0
    records_updated: int = 0
    failed_records: int = 0
    errors: List[DiagnosticError] = []

