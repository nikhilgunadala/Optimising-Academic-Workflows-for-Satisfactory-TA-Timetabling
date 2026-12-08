export type UserRole = 'ADMIN' | 'STUDENT';

export type DegreeProgram = 'MTECH' | 'PHD';

export type DayOfWeek = 'MONDAY' | 'TUESDAY' | 'WEDNESDAY' | 'THURSDAY' | 'FRIDAY';

export type Semester = 'ODD' | 'EVEN';

export type SourceType = 'SYNTHETIC' | 'CSV_IMPORT';

export type TimetableStatus = 'DRAFT' | 'OPTIMIZED' | 'PUBLISHED' | 'ARCHIVED';

export type SolverStatus = 'OPTIMAL' | 'FEASIBLE' | 'INFEASIBLE' | 'MODEL_INVALID' | 'UNKNOWN';

export type ConflictCategory = 'A' | 'B' | 'C' | 'D' | 'E' | 'F';

export type CurricularYearPolicy = 'STRICT' | 'PERMISSIVE';

export type CandidateStatus = 'ELIGIBLE_AND_AVAILABLE' | 'ELIGIBLE_BUT_UNAVAILABLE' | 'INELIGIBLE';

export type ExclusionReason =
  | 'WRONG_DEGREE'
  | 'WRONG_BTECH_YEAR'
  | 'NOT_C_PROGRAMMING'
  | 'STUDENT_INACTIVE'
  | 'INVALID_SESSION_DATA'
  | 'UNAVAILABLE_AT_SESSION_SLOT'
  | 'DEPARTMENT_RESTRICTION';

// Auth Responses
export interface AdminOtpResponse {
  message: string;
  expires_in_seconds: number;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  role: UserRole;
  user_id: string;
  email: string;
  student_id?: string | null;
  registration_number?: string | null;
}

export interface UserProfileResponse {
  id: string;
  email: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export interface StudentProfileResponse {
  student_id: string;
  user_id: string;
  email: string;
  registration_number: string;
  full_name: string;
  department_code: string;
  degree_program: DegreeProgram;
  enrollment_year: number;
  guide_faculty_id?: string | null;
  guide_faculty_name?: string | null;
  research_area?: string | null;
  is_eligible: boolean;
  created_at: string;
}

// Academic Entities
export interface Department {
  id: string;
  code: string;
  name: string;
}

export interface Subject {
  id: string;
  code: string;
  name: string;
  department_id: string;
  department_code: string;
  btech_year: number;
  is_c_programming: boolean;
  is_active: boolean;
}

export interface Laboratory {
  id: string;
  room_number: string;
  building: string;
  workstation_capacity: number;
  is_operational: boolean;
  is_active: boolean;
}

export interface BTechSection {
  id: string;
  academic_year: number;
  department_id: string;
  department_code: string;
  btech_year: number;
  section_name: string;
}

export interface TimeSlot {
  id: string;
  day_of_week: DayOfWeek;
  slot_index: number;
  start_time: string;
  end_time: string;
}

export interface Faculty {
  id: string;
  employee_id: string;
  full_name: string;
  email: string;
  department_id: string;
  department_code: string;
  designation?: string | null;
  is_active: boolean;
  research_areas: string[];
}

export interface StudentListItem {
  id: string;
  user_id: string;
  email: string;
  registration_number: string;
  full_name: string;
  department_id: string;
  department_code: string;
  degree_program: DegreeProgram;
  enrollment_year: number;
  guide_faculty_id?: string | null;
  guide_faculty_name?: string | null;
  research_area?: string | null;
  is_eligible: boolean;
  is_active: boolean;
  created_at: string;
}

export interface BTechLabSession {
  id: string;
  academic_year: number;
  semester: Semester;
  subject_code: string;
  subject_name: string;
  section_name: string;
  btech_year: number;
  faculty_employee_id: string;
  faculty_name: string;
  laboratory_room: string;
  day_of_week: DayOfWeek;
  slot_index: number;
  time_slot_id: string;
  source_type: SourceType;
  is_active: boolean;
}

// Student Self-Service
export interface StudentAvailability {
  id: string;
  student_id: string;
  time_slot_id: string;
  day_of_week: DayOfWeek;
  slot_index: number;
  is_available: boolean;
  reason?: string | null;
}

export interface StudentPreference {
  id: string;
  student_id: string;
  subject_id: string;
  subject_code: string;
  subject_name: string;
  preference_rank: number;
}

export interface StudentExperience {
  id: string;
  student_id: string;
  subject_id: string;
  subject_code: string;
  subject_name: string;
  years_handled: number;
}

// Scheduling & Diagnostics
export interface CandidateMetadata {
  guide_match: boolean;
  research_domain_match: boolean;
  preference_rank?: number | null;
  years_handled?: number | null;
}

export interface CandidateEvaluation {
  student_id: string;
  registration_number: string;
  full_name: string;
  degree_program: DegreeProgram;
  department_code: string;
  status: CandidateStatus;
  is_eligible: boolean;
  is_available: boolean;
  exclusion_reasons: ExclusionReason[];
  availability_reason?: string | null;
  metadata: CandidateMetadata;
}

export interface SessionCandidateGraph {
  session_id: string;
  academic_year: number;
  subject_code: string;
  subject_name: string;
  canonical_btech_year: number;
  section_btech_year: number;
  section_name: string;
  department_code: string;
  faculty_employee_id: string;
  faculty_name: string;
  laboratory_room: string;
  day_of_week: DayOfWeek;
  slot_index: number;
  time_slot_id: string;
  is_active: boolean;
  diagnostic_category?: ConflictCategory | null;
  diagnostic_message?: string | null;
  total_eligible_count: number;
  available_eligible_count: number;
  candidates: CandidateEvaluation[];
}

export interface PreflightReport {
  total_sessions: number;
  valid_sessions: number;
  invalid_sessions: number;
  sessions_with_available_candidates: number;
  category_a_sessions: number;
  category_b_sessions: number;
  category_d_sessions: number;
  category_e_sessions: number;
  category_f_sessions: number;
  candidate_pool_summary: Record<string, any>;
  degree_scope_distribution: Record<string, any>;
  session_candidate_summaries: SessionCandidateGraph[];
}

export interface OptimizationPassResult {
  pass_number: number;
  name: string;
  objective_type: string;
  optimum_value: number;
  status: SolverStatus;
  solve_time_ms: number;
  constraint_added: string;
}

export interface ModelStatistics {
  total_sessions: number;
  candidate_pairs_count: number;
  decision_variables_count: number;
  slack_variables_count: number;
  hard_constraints_count: number;
  eligible_students_count: number;
  unavailable_candidates_count: number;
  expected_unassigned_from_preflight: number;
}

export interface SchedulingAssignmentResult {
  assignment_id: string;
  session_id: string;
  student_id: string;
  student_reg_no: string;
  student_name: string;
  degree_program: DegreeProgram;
  subject_code: string;
  subject_name: string;
  day_of_week: DayOfWeek;
  slot_index: number;
  laboratory_room: string;
  faculty_name: string;
  is_manual_override: boolean;
  guide_matched: boolean;
  domain_matched: boolean;
  preference_rank?: number | null;
  years_handled?: number | null;
  score_contribution?: number | null;
}

export interface SchedulingConflictResult {
  conflict_id: string;
  session_id: string;
  subject_code: string;
  day_of_week: DayOfWeek;
  slot_index: number;
  laboratory_room: string;
  conflict_category: ConflictCategory;
  diagnostic_message: string;
  evaluated_candidate_details?: any;
}

export interface SchedulingRunResponse {
  version_id: string;
  version_tag: string;
  status: TimetableStatus;
  solver_status: SolverStatus;
  total_sessions: number;
  assigned_sessions: number;
  unassigned_sessions: number;
  total_execution_time_ms: number;
  model_statistics: ModelStatistics;
  pass_results: OptimizationPassResult[];
  assignments: SchedulingAssignmentResult[];
  conflicts: SchedulingConflictResult[];
}

export interface TimetableVersionSummary {
  id: string;
  version_tag: string;
  status: TimetableStatus;
  total_sessions: number;
  assigned_sessions: number;
  unassigned_sessions: number;
  objective_score: number;
  execution_time_ms: number;
  created_at: string;
}

// System & Audit
export interface AuditLog {
  id: string;
  actor_id?: string | null;
  actor_role: string;
  action: string;
  entity_name: string;
  entity_id: string;
  changes?: Record<string, any> | null;
  created_at: string;
}

export interface SystemSetting {
  key: string;
  value: any;
  description?: string | null;
  updated_at: string;
}

// API Error Shape
export interface ApiErrorDetail {
  loc?: (string | number)[];
  msg?: string;
  type?: string;
}

export interface ApiError {
  status: number;
  message: string;
  details?: ApiErrorDetail[] | string;
}

// Manual Override & Adjustment Types
export interface OverrideValidationResponse {
  valid: boolean;
  conflict_category?: ConflictCategory | null;
  message: string;
  exclusion_reasons: string[];
  session_details?: Record<string, any> | null;
  student_details?: Record<string, any> | null;
  conflicting_assignment?: Record<string, any> | null;
}

export interface ApplyOverrideResponse {
  success: boolean;
  new_version_id: string;
  new_version_tag: string;
  source_version_id: string;
  session_id: string;
  student_id?: string | null;
  is_manual_override: boolean;
  message: string;
  total_sessions: number;
  assigned_sessions: number;
  unassigned_sessions: number;
}

export interface CandidateOption {
  student_id: string;
  registration_number: string;
  full_name: string;
  degree_program: DegreeProgram;
  research_area?: string | null;
  is_eligible: boolean;
  is_available: boolean;
  has_overlap: boolean;
  overlap_session_info?: string | null;
  can_assign: boolean;
  guide_matched: boolean;
  domain_matched: boolean;
  exclusion_reasons: string[];
}

export interface SessionCandidateListResponse {
  session_id: string;
  subject_code: string;
  subject_name: string;
  day_of_week: DayOfWeek;
  slot_index: number;
  canonical_btech_year: number;
  current_assigned_student_id?: string | null;
  current_assigned_student_name?: string | null;
  candidates: CandidateOption[];
}

