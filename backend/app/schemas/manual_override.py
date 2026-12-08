import uuid
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, ConfigDict, Field
from backend.app.models.academic import DayOfWeek
from backend.app.models.student import DegreeProgram
from backend.app.models.timetable import ConflictCategory


class OverrideValidationRequest(BaseModel):
    session_id: uuid.UUID
    proposed_student_id: Optional[uuid.UUID] = None


class OverrideValidationResponse(BaseModel):
    valid: bool
    conflict_category: Optional[ConflictCategory] = None
    message: str
    exclusion_reasons: List[str] = Field(default_factory=list)
    session_details: Optional[Dict[str, Any]] = None
    student_details: Optional[Dict[str, Any]] = None
    conflicting_assignment: Optional[Dict[str, Any]] = None


class ApplyOverrideRequest(BaseModel):
    session_id: uuid.UUID
    proposed_student_id: Optional[uuid.UUID] = None
    reason: Optional[str] = None
    revision_tag: Optional[str] = None


class RemoveAssignmentRequest(BaseModel):
    session_id: uuid.UUID
    reason: Optional[str] = None
    revision_tag: Optional[str] = None


class ApplyOverrideResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    success: bool
    new_version_id: uuid.UUID
    new_version_tag: str
    source_version_id: uuid.UUID
    session_id: uuid.UUID
    student_id: Optional[uuid.UUID] = None
    is_manual_override: bool
    message: str
    total_sessions: int
    assigned_sessions: int
    unassigned_sessions: int


class CandidateOption(BaseModel):
    student_id: uuid.UUID
    registration_number: str
    full_name: str
    degree_program: DegreeProgram
    research_area: Optional[str] = None
    is_eligible: bool
    is_available: bool
    has_overlap: bool
    overlap_session_info: Optional[str] = None
    can_assign: bool
    guide_matched: bool = False
    domain_matched: bool = False
    exclusion_reasons: List[str] = Field(default_factory=list)


class SessionCandidateListResponse(BaseModel):
    session_id: uuid.UUID
    subject_code: str
    subject_name: str
    day_of_week: DayOfWeek
    slot_index: int
    canonical_btech_year: int
    current_assigned_student_id: Optional[uuid.UUID] = None
    current_assigned_student_name: Optional[str] = None
    candidates: List[CandidateOption] = Field(default_factory=list)

