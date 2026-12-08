import uuid
from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, ConfigDict
from backend.app.models.academic import DayOfWeek
from backend.app.models.student import DegreeProgram
from backend.app.models.timetable import ConflictCategory


class ExclusionReason(str, Enum):
    WRONG_DEGREE = "WRONG_DEGREE"
    WRONG_BTECH_YEAR = "WRONG_BTECH_YEAR"
    NOT_C_PROGRAMMING = "NOT_C_PROGRAMMING"
    STUDENT_INACTIVE = "STUDENT_INACTIVE"
    INVALID_SESSION_DATA = "INVALID_SESSION_DATA"
    UNAVAILABLE_AT_SESSION_SLOT = "UNAVAILABLE_AT_SESSION_SLOT"
    DEPARTMENT_RESTRICTION = "DEPARTMENT_RESTRICTION"


class CandidateStatus(str, Enum):
    ELIGIBLE_AND_AVAILABLE = "ELIGIBLE_AND_AVAILABLE"
    ELIGIBLE_BUT_UNAVAILABLE = "ELIGIBLE_BUT_UNAVAILABLE"
    INELIGIBLE = "INELIGIBLE"


class CandidateMetadata(BaseModel):
    """Informational optimization metadata for future CP-SAT phases."""
    guide_match: bool = False
    research_domain_match: bool = False
    preference_rank: Optional[int] = None
    years_handled: Optional[int] = None


class CandidateEvaluation(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    student_id: uuid.UUID
    registration_number: str
    full_name: str
    degree_program: DegreeProgram
    department_code: str
    status: CandidateStatus
    is_eligible: bool
    is_available: bool
    exclusion_reasons: List[ExclusionReason] = []
    availability_reason: Optional[str] = None
    metadata: CandidateMetadata = CandidateMetadata()


class SessionCandidateGraph(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    session_id: uuid.UUID
    academic_year: int
    subject_code: str
    subject_name: str
    canonical_btech_year: int
    section_btech_year: int
    section_name: str
    department_code: str
    faculty_employee_id: str
    faculty_name: str
    laboratory_room: str
    day_of_week: DayOfWeek
    slot_index: int
    time_slot_id: uuid.UUID
    is_active: bool
    diagnostic_category: Optional[ConflictCategory] = None
    diagnostic_message: Optional[str] = None
    total_eligible_count: int = 0
    available_eligible_count: int = 0
    candidates: List[CandidateEvaluation] = []


class PreflightReport(BaseModel):
    total_sessions: int = 0
    valid_sessions: int = 0
    invalid_sessions: int = 0
    sessions_with_available_candidates: int = 0
    category_a_sessions: int = 0  # No eligible students
    category_b_sessions: int = 0  # Eligible but all unavailable
    category_d_sessions: int = 0  # Reserved strictly for future approved hard constraints (never a workload cap)
    category_e_sessions: int = 0  # Reserved for solver-level optimization decisions
    category_f_sessions: int = 0  # Invalid session data
    candidate_pool_summary: Dict[str, Any] = {}
    degree_scope_distribution: Dict[str, Any] = {}
    session_candidate_summaries: List[SessionCandidateGraph] = []

