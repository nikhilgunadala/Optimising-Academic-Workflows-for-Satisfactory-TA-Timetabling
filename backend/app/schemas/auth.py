import uuid
from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel, EmailStr, ConfigDict

from backend.app.models.user import UserRole
from backend.app.models.student import DegreeProgram


class AdminOtpRequest(BaseModel):
    email: EmailStr


class AdminOtpResponse(BaseModel):
    message: str
    expires_in_seconds: int


class AdminVerifyOtpRequest(BaseModel):
    email: EmailStr
    otp: str


class StudentLoginRequest(BaseModel):
    registration_number: str
    password: str

class StudentRegisterRequest(BaseModel):
    registration_number: str
    password: str


class AdminRegisterRequest(BaseModel):
    email: EmailStr
    password: str


class AdminLoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: UserRole
    user_id: uuid.UUID
    email: str
    student_id: Optional[uuid.UUID] = None
    registration_number: Optional[str] = None


class UserProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    role: UserRole
    is_active: bool
    created_at: datetime


class StudentProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    student_id: uuid.UUID
    user_id: uuid.UUID
    email: str
    registration_number: str
    full_name: str
    department_code: str
    degree_program: DegreeProgram
    enrollment_year: int
    guide_faculty_id: Optional[uuid.UUID] = None
    guide_faculty_name: Optional[str] = None
    research_area: Optional[str] = None
    is_eligible: bool
    created_at: datetime


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    actor_id: Optional[uuid.UUID] = None
    actor_role: str
    action: str
    entity_name: str
    entity_id: uuid.UUID
    changes: Optional[Any] = None
    created_at: datetime

