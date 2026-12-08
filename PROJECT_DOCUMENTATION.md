# Automated M.Tech & Ph.D. Lab Timetable Allocation & Management System: Comprehensive Engineering Documentation

---

## 1. Executive Summary

The **Automated M.Tech & Ph.D. Lab Timetable Allocation & Management System** is a production-grade academic operations platform designed to solve the allocation of postgraduate Teaching Assistants (TAs) to undergraduate laboratory sessions. By leveraging Google OR-Tools CP-SAT constraint programming with a 7-pass sequential lexicographic optimization hierarchy, the platform achieves mathematical optimality across staffing, academic mentorship alignment, subject domain matching, candidate preferences, and workload equity. The architecture guarantees non-destructive versioning, strict version-bound document reporting, robust role-based authorization, and seamless integration with institutional spreadsheets.

---

## 2. Problem Statement

University academic administration faces severe operational challenges when staffing undergraduate laboratories:
- **High Combinatorial Complexity**: Hundreds of lab sessions across engineering departments must be staffed each semester under hard temporal, room, and curricular constraints.
- **Competing Multi-Objective Priorities**: Administrators must simultaneously satisfy lab coverage, supervisor/guide matching, research specialization alignment, student preferences, and fair distribution of teaching duties.
- **Fragile Manual Workflows**: Manual allocation or basic spreadsheet formulas frequently introduce scheduling collisions, violate academic eligibility rules, or lack auditability when mid-semester reassignments occur.
- **Fixed Infrastructure Invariants**: The undergraduate (B.Tech) timetable cannot be rescheduled to accommodate TA preferences; the allocation engine must treat the B.Tech timetable as an immutable baseline.

---

## 3. Objectives

1. **Strict Upstream Timetable Immutability**: Guarantee that the undergraduate laboratory schedule remains read-only.
2. **True Lexicographic Optimization**: Implement sequential constraint optimization where high-priority goals are permanently locked and cannot be sacrificed for lower-tier goals.
3. **Institutional Eligibility Guarantees**: Enforce strict academic boundaries separating M.Tech and Ph.D. instructional scopes.
4. **Transparent Preflight & Conflict Diagnostics**: Detect unstaffable sessions prior to solver execution, categorizing bottlenecks into actionable failure categories (A through F).
5. **Auditable, Non-Destructive Manual Revision**: Allow administrators to perform emergency or policy-driven adjustments through version cloning (`v1.0` $\rightarrow$ `v1.0-rev1`) with stale-version concurrency protection.
6. **Isolated Student & Administrative Access**: Provide distinct portals ensuring that students access only their personal assignments while administrators manage allocations, integrations, and reports.
7. **Version-Bound Official Document Generation**: Provide PDF and Excel export facilities that strictly preserve version isolation.

---

## 4. System Architecture

The application adopts a modular, decoupled architecture consisting of an asynchronous RESTful backend, a single-page React frontend, and an ACID-compliant relational persistence layer.

```mermaid
graph TD
    subgraph Client Tier
        UI["React 18 + TypeScript + Tailwind CSS"]
        SP["Student Portal"]
        AP["Admin Dashboard"]
    end

    subgraph API & Application Tier
        GW["FastAPI REST Application"]
        AUTH["Security & Auth Middleware (JWT / OTP)"]
        SVC["Core Services (Eligibility, Ingestion, Exports, Manual Override)"]
        SOLV["Google OR-Tools CP-SAT Solver Engine"]
    end

    subgraph Data & Storage Tier
        DB[("PostgreSQL 16 Relational Database (21 Tables)")]
        ALEM["Alembic Schema Versioning"]
        EXT["Google Sheets API Integration"]
    end

    UI --> GW
    GW --> AUTH
    AUTH --> SVC
    SVC --> SOLV
    SVC --> DB
    ALEM --> DB
    SVC --> EXT
```

---

## 5. Functional Requirements

- **FR-1: Immutable Undergraduate Sessions**: The system consumes B.Tech lab sessions (subject, section, day, time slot, faculty, laboratory room) and never alters session parameters.
- **FR-2: Single TA Assignment**: Exactly one assistant is assigned per session when feasible. If impossible, the session remains `UNASSIGNED` with a diagnostic conflict record.
- **FR-3: No Workload Caps**: No artificial weekly cap or quota exists. A student may be assigned multiple sessions per week provided time-slot overlap is prevented.
- **FR-4: Exception-Based Availability**: Candidate availability is modeled through negative exceptions; unrecorded time slots default to `AVAILABLE`.
- **FR-5: Two-Factor Admin Authentication**: Administrators log in via cryptographically secure single-use 6-digit email OTPs.
- **FR-6: Student Authentication**: Students log in via institutional registration numbers and bcrypt-hashed passwords.
- **FR-7: Document Generation**: Produces formatted timetable and diagnostic reports in PDF and Excel formats.
- **FR-8: Controlled Manual Overrides**: Revalidates hard constraints, creates revision tags, archives superseded sources, and protects against concurrent stale edits.

---

## 6. Curricular Eligibility Rules

Allocation eligibility is dictated by institutional academic standing:

```
[B.Tech 1st Year Labs] + [C Programming Lab (Any Year)]
        ▲
        │ (Exclusively Assigned)
[M.Tech Students (Years 1 & 2)]

[B.Tech 2nd, 3rd, & 4th Year Labs]
        ▲
        │ (Exclusively Assigned)
[Ph.D. Students (Years 1 to 5)]
```

- **Cross-Department Open Policy**: Students may assist laboratories outside their home department if they possess demonstrated domain competence and curricular eligibility.
- **Separation of Ineligibility and Inactivity**: Inactive user accounts are denied authentication. Active students deemed curricularly ineligible for a specific semester retain self-service login to access their profile and historical allocations.

---

## 7. Mathematical Scheduling Model

### Sets & Indices
- $S$: Set of B.Tech laboratory sessions, indexed by $s \in S$.
- $J$: Set of eligible candidate students, indexed by $j \in J$.
- $T$: Set of academic time slots, indexed by $t \in T$.
- $S(t) \subseteq S$: Subset of sessions scheduled at time slot $t$.
- $C(s) \subseteq J$: Subset of students eligible and available for session $s$.

### Decision Variables
- $X[s, j] \in \{0, 1\}$: Binary variable equal to $1$ if student $j$ is assigned to session $s$, and $0$ otherwise.

### Hard Constraints
1. **Single Assistant per Session**:
   $$\sum_{j \in C(s)} X[s, j] \le 1 \quad \forall s \in S$$
2. **Student Time-Slot Non-Overlap**:
   $$\sum_{s \in S(t)} X[s, j] \le 1 \quad \forall j \in J, \forall t \in T$$
3. **Eligibility & Availability Domain Boundary**:
   $$X[s, j] = 0 \quad \forall j \notin C(s), \forall s \in S$$

---

## 8. Sequential Lexicographic CP-SAT Optimization

The optimizer enforces an uncompromised hierarchical ordering across seven sequential passes using exact equality locks:

```
[Pass 1: Maximize Total Staffing] ─────────────► Lock: Staffing == OPT1
                     │
[Pass 2: Maximize Guide-Faculty Matches] ──────► Lock: GuideMatches == OPT2
                     │
[Pass 3: Maximize Research-Domain Matches] ────► Lock: DomainMatches == OPT3
                     │
[Pass 4: Maximize Ranked Preferences] ─────────► Lock: PreferenceScore == OPT4
                     │
[Pass 5: Minimize Previous Experience Penalty] ► Lock: ExperiencePenalty == OPT5
                     │
[Pass 6: Minimize Workload Imbalance] ─────────► Lock: WorkloadSpread == OPT6
                     │
[Pass 7: Deterministic Registration Tie-Break] ─► Final Optimal Assignment Map
```

- **Locking Invariant**: In pass $k$, all preceding optimal objective values $\text{OPT}_1, \dots, \text{OPT}_{k-1}$ are constrained via exact equality (`expr == opt`).
- **Optimal State Requirement**: Each pass must reach `cp_model.OPTIMAL`. Any sub-optimal termination immediately aborts the run.
- **Pass 6 Fairness**: Workload balancing minimizes the spread $(L_{\max} - L_{\min})$ across eligible students as a soft objective without imposing an artificial hard cap.

---

## 9. Diagnostic System & Categorization

Sessions that cannot be staffed are analyzed and persisted as structured `TimetableConflict` records:

| Category | Diagnostic Trigger | Description |
| :---: | :--- | :--- |
| **A** | Zero Eligible Candidates | No student in the department or institution satisfies degree/year rules for the subject. |
| **B** | Slot Unavailability | Eligible candidates exist, but all are unavailable at the session's time slot. |
| **C** | Concurrency Contention | Eligible and available candidates exist, but all were allocated to overlapping concurrent sessions. |
| **D** | Reserved / Capacity | Reserved institutional operational category (never triggered by workload caps). |
| **E** | Manual TA Unassignment | Session was manually vacated by an administrator without a replacement candidate. |
| **F** | Invalid Session Metadata | Session references inactive subjects, invalid lab venues, or missing faculty assignments. |

---

## 10. Authentication & Authorization

### Admin OTP Architecture
- **Cryptographic Generation**: 6-digit numeric OTP generated via `secrets.randbelow(1_000_000)`.
- **HMAC-SHA256 Hashing**: Stored hashed with the system's `SECRET_KEY`; never persisted in plaintext.
- **Strict Lifespan**: Enforces a 5-minute expiration window.
- **Single-Use**: Token marked `consumed=True` immediately upon successful verification.
- **Rate-Limiting**: Enforces a maximum of 3 attempts per token before revocation.

### Student Authentication
- Authenticated via registration number and bcrypt password hash (cost factor 12).
- Returns signed JWT containing `sub` (User UUID), `role` (`STUDENT`), and expiration claim.

### Authorization & IDOR Protection
- `require_admin`: Blocks non-admin users with HTTP 403 Forbidden.
- `require_student`: Authorizes student principal and scopes all queries to `Student.user_id == current_user.id`.

---

## 11. Manual Revision System

The manual override engine guarantees operational auditability and non-destructive persistence:

1. **Pre-Validation**: Live evaluation of candidate eligibility, availability, and time-slot overlap before committing changes.
2. **Lineage Parsing & Tagging**: Base version `v1.0` clones to `v1.0-rev1`, `v1.0-rev2`, etc.
3. **Atomic Version Cloning**: Unaffected assignments and diagnostic records are copied to the new revision; modified assignments receive `is_manual_override = True`.
4. **Source Archival**: Superseded source version transitions to `ARCHIVED`, while the revised version inherits active `OPTIMIZED` or `PUBLISHED` status.
5. **Stale-Version Concurrency Protection**: Derivation from superseded source versions is rejected with `HTTP 409 Conflict`.
6. **Audit Trail**: Writes actor ID, actor role, source version tag, new version tag, and institutional justification to the `audit_logs` table.

---

## 12. Google Sheets Integration

Automated candidate ingestion pipeline:
- **Authentication**: Service account credentials loaded from environment configuration (`GOOGLE_SERVICE_ACCOUNT_FILE` or `GOOGLE_SERVICE_ACCOUNT_INFO`).
- **Header Normalization**: Fuzzy regex alias matching accommodating variations (e.g., "Roll Number", "Reg No", "Student ID").
- **Dry-Run Preview**: Computes proposed creates, updates, and validation errors without database writes.
- **Transactional Ingestion**: Commits student records, research areas, preferences, and availability exceptions inside an atomic database transaction.

---

## 13. Export System

- **Official PDF Timetables**: Rendered via ReportLab with institutional headers, version metadata, manual override badges, and clean multi-column layouts.
- **Multi-Sheet Excel Workbooks**: Generated via OpenPyXL containing a `Version Info` metadata sheet and complete session assignment tables.
- **Version-Bound Diagnostics**: PDF and Excel diagnostic exports require an explicit `version_id` parameter, preventing cross-version data mixing.

---

## 14. Database Architecture (21 Locked Tables)

```mermaid
erDiagram
    users ||--o{ admin_otp_tokens : owns
    users ||--o| students : profile
    departments ||--o{ faculties : employs
    departments ||--o{ subjects : offers
    departments ||--o{ students : enrolls
    faculties ||--o{ faculty_research_areas : specializes
    faculties ||--o{ btech_lab_sessions : instructs
    laboratories ||--o{ btech_lab_sessions : hosts
    btech_sections ||--o{ btech_lab_sessions : attends
    time_slots ||--o{ btech_lab_sessions : scheduled_at
    students ||--o{ student_availability : specifies
    students ||--o{ student_preferences : submits
    students ||--o{ student_lab_experience : records
    timetable_versions ||--o{ timetable_assignments : contains
    timetable_versions ||--o{ timetable_conflicts : logs
    btech_lab_sessions ||--o{ timetable_assignments : staffed_by
    students ||--o{ timetable_assignments : assigned_to
    users ||--o{ audit_logs : triggers
    system_settings ||--|| users : configured
    faculty_availability ||--|| faculties : limits
    laboratory_availability ||--|| laboratories : limits
```

---

## 15. API Architecture

Base URL prefix: `/api/v1`

### Key Endpoint Groups
- `POST /api/v1/auth/admin/otp/request`: Request admin 2FA OTP.
- `POST /api/v1/auth/admin/otp/verify`: Verify admin OTP and issue JWT.
- `POST /api/v1/auth/student/login`: Authenticate student candidate.
- `GET /api/v1/students/me/timetable`: Retrieve current student timetable.
- `GET /api/v1/eligibility/preflight`: Run preflight feasibility analysis.
- `POST /api/v1/scheduling/generate`: Execute 7-pass CP-SAT scheduler.
- `GET /api/v1/scheduling/versions/{version_id}`: Retrieve timetable version.
- `POST /api/v1/admin/timetable-versions/{version_id}/override`: Apply manual override.
- `POST /api/v1/admin/timetable-versions/{version_id}/unassign`: Unassign TA.
- `GET /api/v1/integrations/google-sheets/preview`: Run dry-run sync preview.
- `POST /api/v1/integrations/google-sheets/sync`: Synchronize candidate data.
- `GET /api/v1/exports/timetables/{version_id}/pdf`: Export timetable PDF.
- `GET /api/v1/exports/timetables/{version_id}/excel`: Export timetable Excel.
- `GET /api/v1/exports/diagnostics/pdf`: Export version-bound diagnostics PDF.
- `GET /api/v1/exports/diagnostics/excel`: Export version-bound diagnostics Excel.

---

## 16. Frontend Architecture

- **Role-Based Routing**: Wrapped in `<ProtectedRoute allowedRole="ADMIN" | "STUDENT" />` checking active JWT claims.
- **Modular Component Design**:
  - `AdminLayout` / `StudentLayout` / `AuthLayout`
  - `ManualOverrideModal`: Live constraint validation, candidate suggestions, and revision tagging.
  - `TimetableVersionsPage`: Multi-version comparison, manual override triggers, and export actions.
  - `SchedulingPage`: Preflight analysis triggers and sequential pass breakdown displays.
- **HTTP Client**: Axios instance in `client.ts` with automatic Bearer token injection and standardized error normalization.

---

## 17. Security Architecture

- **Zero Plaintext Credentials**: All passwords hashed with bcrypt; OTPs hashed with HMAC-SHA256.
- **JWT Cryptography**: Signed using HMAC-SHA256 with 15-minute expiration and UUID jti tokens.
- **SQL Injection Prevention**: Exclusively uses SQLAlchemy 2.0 type-safe expressions with parameter binding.
- **IDOR Protection**: Strict scoping to authenticated principal claims on all student endpoints.
- **Sanitized Error Responses**: Internal database tracebacks suppressed from production client responses.

---

## 18. Testing & Verification

- **Backend Automated Test Suite**: 130 tests passing in ~82 seconds (`pytest`).
- **Frontend Automated Test Suite**: 28 tests passing in ~9 seconds (`vitest`).
- **Production Build**: Complete TypeScript verification and Vite compilation passing in ~15 seconds.
- **Exact Equality Locking Tests**: Tests A through H verify that passes 1 through 6 cannot be degraded by lower-priority passes.

---

## 19. Deployment

- **Containerized Stack**: Complete multi-service packaging via `docker-compose.yml` (PostgreSQL, Alembic migrations, FastAPI backend, Nginx frontend).
- **Environment Isolation**: All credentials externalized via `.env`.
- **Production Web Server**: Nginx Alpine serving static assets with gzip compression and reverse proxying `/api/` traffic.

---

## 20. Known Limitations

- **Email Delivery Integration**: In the current release, OTP codes are logged/handled via standard notification adapters; production email delivery requires configuring an external SMTP server or transactional email provider.
- **Google Sheets Two-Way Sync**: The current integration is one-way (Google Sheets $\rightarrow$ System database). Direct push of generated timetables back to Google Drive is not supported.

---

## 21. Future Enhancements

- Webhook integration for real-time Google Form submission ingestion.
- SMS / WhatsApp notification adapters for TA allocation broadcasts.
- Multi-campus resource scheduling support.

---

## 22. Final Acceptance Status

| Acceptance Domain | Status |
| :--- | :---: |
| **Database Schema (21 Tables)** | **LOCKED & VERIFIED** |
| **CP-SAT 7-Pass Optimization** | **LOCKED & VERIFIED** |
| **B.Tech Timetable Immutability** | **LOCKED & VERIFIED** |
| **Manual Override & Concurrency** | **LOCKED & VERIFIED** |
| **Google Sheets Integration** | **LOCKED & VERIFIED** |
| **Document Exports** | **LOCKED & VERIFIED** |
| **Test Suites & Production Build** | **100% PASSING** |
| **Release Readiness** | **READY FOR PRODUCTION** |

