import os
import uuid
from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field

from backend.app.models.academic import DayOfWeek
from backend.app.models.student import DegreeProgram
from backend.app.models.timetable import TimetableStatus, ConflictCategory


class SolverStatusEnum(str, Enum):
    OPTIMAL = "OPTIMAL"
    FEASIBLE = "FEASIBLE"
    INFEASIBLE = "INFEASIBLE"
    MODEL_INVALID = "MODEL_INVALID"
    UNKNOWN = "UNKNOWN"


class SchedulingParameters(BaseModel):
    version_tag: Optional[str] = None
    max_time_per_pass_seconds: float = Field(default=2.0, ge=0.5, le=300.0)
    random_seed: int = 42
    num_search_workers: int = Field(default=8)  # Multi-threaded search workers for accelerated solving
    session_ids: Optional[List[uuid.UUID]] = None


class OptimizationPassResult(BaseModel):
    pass_number: int
    name: str
    objective_type: str  # MAXIMIZE or MINIMIZE
    optimum_value: float
    status: SolverStatusEnum
    solve_time_ms: int
    constraint_added: str


class ModelStatistics(BaseModel):
    total_sessions: int = 0
    candidate_pairs_count: int = 0
    decision_variables_count: int = 0
    slack_variables_count: int = 0
    hard_constraints_count: int = 0
    eligible_students_count: int = 0
    unavailable_candidates_count: int = 0
    expected_unassigned_from_preflight: int = 0


class SchedulingAssignmentResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    assignment_id: uuid.UUID
    session_id: uuid.UUID
    student_id: uuid.UUID
    student_reg_no: str
    student_name: str
    degree_program: DegreeProgram
    subject_code: str
    subject_name: str
    day_of_week: DayOfWeek
    slot_index: int
    laboratory_room: str
    faculty_name: str
    is_manual_override: bool = False
    guide_matched: bool = False
    domain_matched: bool = False
    preference_rank: Optional[int] = None
    years_handled: Optional[int] = None
    score_contribution: Optional[float] = None


class SchedulingConflictResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    conflict_id: uuid.UUID
    session_id: uuid.UUID
    subject_code: str
    day_of_week: DayOfWeek
    slot_index: int
    laboratory_room: str
    conflict_category: ConflictCategory
    diagnostic_message: str
    evaluated_candidate_details: Optional[Any] = None


class SchedulingRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    version_id: uuid.UUID
    version_tag: str
    status: TimetableStatus
    solver_status: SolverStatusEnum
    total_sessions: int
    assigned_sessions: int
    unassigned_sessions: int
    total_execution_time_ms: int
    model_statistics: ModelStatistics
    pass_results: List[OptimizationPassResult]
    assignments: List[SchedulingAssignmentResult]
    conflicts: List[SchedulingConflictResult]

