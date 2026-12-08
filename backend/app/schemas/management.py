import uuid
from datetime import datetime, time
from typing import Optional, List, Any
from pydantic import BaseModel, EmailStr, ConfigDict, Field

from backend.app.models.user import UserRole
from backend.app.models.academic import DayOfWeek
from backend.app.models.student import DegreeProgram
from backend.app.models.session import Semester, SourceType


# =============================================================================
# DEPARTMENT SCHEMAS
# =============================================================================

class DepartmentCreateRequest(BaseModel):
    code: str = Field(min_length=2, max_length=10)
    name: str = Field(min_length=2, max_length=100)


class DepartmentUpdateRequest(BaseModel):
    code: Optional[str] = Field(default=None, min_length=2, max_length=10)
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)


class DepartmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    name: str


# =============================================================================
# SUBJECT SCHEMAS
# =============================================================================

class SubjectCreateRequest(BaseModel):
    code: str = Field(min_length=2, max_length=20)
    name: str = Field(min_length=2, max_length=150)
    department_id: uuid.UUID
    btech_year: int = Field(ge=1, le=4)
    is_c_programming: bool = False


class SubjectUpdateRequest(BaseModel):
    name: Optional[str] = None
    department_id: Optional[uuid.UUID] = None
    btech_year: Optional[int] = Field(default=None, ge=1, le=4)
    is_c_programming: Optional[bool] = None
    is_active: Optional[bool] = None


class SubjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    name: str
    department_id: uuid.UUID
    department_code: str
    btech_year: int
    is_c_programming: bool
    is_active: bool = True


# =============================================================================
# LABORATORY SCHEMAS
# =============================================================================

class LaboratoryCreateRequest(BaseModel):
    room_number: str = Field(min_length=1, max_length=50)
    building: str = Field(min_length=1, max_length=100)
    workstation_capacity: int = Field(ge=1, le=500)


class LaboratoryUpdateRequest(BaseModel):
    room_number: Optional[str] = None
    building: Optional[str] = None
    workstation_capacity: Optional[int] = Field(default=None, ge=1, le=500)
    is_operational: Optional[bool] = None
    is_active: Optional[bool] = None


class LaboratoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    room_number: str
    building: str
    workstation_capacity: int
    is_operational: bool = True
    is_active: bool = True


# =============================================================================
# TIME SLOT SCHEMAS
# =============================================================================

class TimeSlotResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    day_of_week: DayOfWeek
    slot_index: int
    start_time: time
    end_time: time


# =============================================================================
# B.TECH SECTION SCHEMAS
# =============================================================================

class BTechSectionCreateRequest(BaseModel):
    academic_year: int = Field(ge=2020, le=2050)
    department_id: uuid.UUID
    btech_year: int = Field(ge=1, le=4)
    section_name: str = Field(min_length=1, max_length=50)


class BTechSectionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    academic_year: int
    department_id: uuid.UUID
    department_code: str
    btech_year: int
    section_name: str


class BTechSectionUpdateRequest(BaseModel):
    academic_year: Optional[int] = Field(default=None, ge=2020, le=2050)
    department_id: Optional[uuid.UUID] = None
    btech_year: Optional[int] = Field(default=None, ge=1, le=4)
    section_name: Optional[str] = Field(default=None, min_length=1, max_length=50)


# =============================================================================
# B.TECH SESSION SCHEMAS (FIXED TIMETABLE READ-ONLY)
# =============================================================================

class BTechLabSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    academic_year: int
    semester: Semester
    subject_code: str
    subject_name: str
    section_name: str
    btech_year: int
    faculty_employee_id: str
    faculty_name: str
    laboratory_room: str
    day_of_week: DayOfWeek
    slot_index: int
    time_slot_id: uuid.UUID
    source_type: SourceType
    is_active: bool = True


# =============================================================================
# FACULTY SCHEMAS
# =============================================================================

class FacultyCreateRequest(BaseModel):
    employee_id: str = Field(min_length=2, max_length=50)
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    department_id: uuid.UUID
    designation: Optional[str] = None
    research_areas: List[str] = []


class FacultyUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    department_id: Optional[uuid.UUID] = None
    designation: Optional[str] = None
    is_active: Optional[bool] = None
    research_areas: Optional[List[str]] = None


class FacultyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    employee_id: str
    full_name: str
    email: str
    department_id: uuid.UUID
    department_code: str
    designation: Optional[str] = None
    is_active: bool = True
    research_areas: List[str] = []


# =============================================================================
# STUDENT SCHEMAS
# =============================================================================

class StudentCreateRequest(BaseModel):
    email: EmailStr
    registration_number: str = Field(min_length=2, max_length=50)
    full_name: str = Field(min_length=2, max_length=150)
    department_id: uuid.UUID
    degree_program: DegreeProgram
    enrollment_year: int = Field(ge=2015, le=2050)
    initial_password: Optional[str] = "Student@123"
    guide_faculty_id: Optional[uuid.UUID] = None
    research_area: Optional[str] = None
    is_eligible: bool = True


class StudentUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    department_id: Optional[uuid.UUID] = None
    degree_program: Optional[DegreeProgram] = None
    enrollment_year: Optional[int] = Field(default=None, ge=2015, le=2050)
    guide_faculty_id: Optional[uuid.UUID] = None
    research_area: Optional[str] = None
    is_eligible: Optional[bool] = None
    is_active: Optional[bool] = None


class StudentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    email: str
    registration_number: str
    full_name: str
    department_id: uuid.UUID
    department_code: str
    degree_program: DegreeProgram
    enrollment_year: int
    guide_faculty_id: Optional[uuid.UUID] = None
    guide_faculty_name: Optional[str] = None
    research_area: Optional[str] = None
    is_eligible: bool
    is_active: bool = True
    created_at: datetime


# =============================================================================
# AVAILABILITY, PREFERENCE, EXPERIENCE SCHEMAS
# =============================================================================

class StudentAvailabilityRequest(BaseModel):
    time_slot_id: uuid.UUID
    is_available: bool = False
    reason: Optional[str] = None


class StudentAvailabilityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    student_id: uuid.UUID
    time_slot_id: uuid.UUID
    day_of_week: DayOfWeek
    slot_index: int
    is_available: bool
    reason: Optional[str] = None


class StudentPreferenceRequest(BaseModel):
    subject_id: uuid.UUID
    preference_rank: int = Field(ge=1, le=10)
    years_handled: Optional[int] = Field(default=None, ge=1, le=10)


class StudentPreferenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    student_id: uuid.UUID
    subject_id: uuid.UUID
    subject_code: str
    subject_name: str
    preference_rank: int
    student_reg_no: Optional[str] = None
    student_name: Optional[str] = None
    years_handled: Optional[int] = None


class StudentExperienceRequest(BaseModel):
    subject_id: uuid.UUID
    years_handled: int = Field(ge=1, le=10)


class StudentExperienceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    student_id: uuid.UUID
    subject_id: uuid.UUID
    subject_code: str
    subject_name: str
    years_handled: int
    student_reg_no: Optional[str] = None
    student_name: Optional[str] = None


# =============================================================================
# SYSTEM SETTINGS SCHEMAS
# =============================================================================

class SystemSettingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    key: str
    value: Any
    description: Optional[str] = None
    updated_at: datetime


class SystemSettingUpdateRequest(BaseModel):
    value: Any
    description: Optional[str] = None
