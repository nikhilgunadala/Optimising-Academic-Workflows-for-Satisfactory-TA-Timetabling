# System Demonstration Guide (End-to-End Walkthrough)

This guide provides a step-by-step walkthrough for evaluating the **Automated M.Tech & Ph.D. Lab Timetable Allocation & Management System**. Follow these scenarios in sequence to demonstrate the platform's core capabilities, constraint guarantees, and security features.

---

## Prerequisites for Demonstration

1. Ensure backend is running:
   ```powershell
   $env:PYTHONPATH = "backend"
   uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
   ```
2. Ensure frontend is running:
   ```powershell
   cd frontend
   npm run dev
   ```
3. Open your browser and navigate to: `http://localhost:3000`

---

## Demo 1 — Admin Authentication Flow

### Scenario
An administrator accesses the management dashboard via secure two-factor email OTP.

1. Navigate to: `http://localhost:3000/login/admin`
2. **Request OTP**:
   - Enter registered admin email: `admin@univ.edu`
   - Click **Send Verification Code**.
   - The backend cryptographically generates a 6-digit numeric OTP, hashes it via HMAC-SHA256, and stores it with a 5-minute expiration timestamp.
3. **Verify OTP**:
   - In a production environment, the code arrives via secure email. In demonstration/testing mode, retrieve the plain OTP from backend logs or the test harness.
   - Enter the 6-digit OTP code into the verification form.
   - Click **Verify & Sign In**.
4. **Result**:
   - System verifies the code using constant-time comparison, marks the token consumed (single-use), and issues a signed JWT.
   - Browser redirects to the **Admin Dashboard** (`/admin`).

---

## Demo 2 — Input Entities & Fixed B.Tech Schedule Review

### Scenario
Review the institutional reference data and the immutable undergraduate laboratory timetable.

1. Click **B.Tech Timetable** in the navigation sidebar (`/admin/btech-timetable`):
   - Observe the pre-established B.Tech laboratory sessions.
   - Note key attributes: Course Year (1st through 4th Year), Section, Subject, Assigned Faculty Member, Lab Facility, Day of Week, and Time Slot.
   - Emphasize: **The undergraduate lab schedule is fixed upstream and immutable.**
2. Click **Students** (`/admin/students`):
   - Review the postgraduate roster: M.Tech (Years 1–2) and Ph.D. candidates (Years 1–5).
   - Inspect candidate metadata: Guide Faculty Member, Research Domain, and Curricular Eligibility Flag.
3. Click **Self-Service / Availability Reference**:
   - Show that time slots not explicitly flagged as "Busy" by candidates are treated as **Available** under institutional exception-based availability semantics.

---

## Demo 3 — Preflight Feasibility Diagnostics

### Scenario
Before running the combinatorial optimizer, evaluate the candidate graph to detect impossible staffing constraints.

1. Navigate to **Diagnostics** (`/admin/diagnostics`) or **Scheduling** (`/admin/scheduling`).
2. Click **Run Pre-Flight Feasibility Analysis**.
3. **Inspect Diagnostic Output**:
   - The system constructs the bipartite candidate graph matching eligible and available assistants to sessions.
   - Inspect the categorization breakdown:
     - **Category A**: Zero eligible students in the entire department for this subject.
     - **Category B**: Eligible students exist, but all are unavailable at this specific time slot.
     - **Category C**: Feasible candidates exist, but potential concurrent session clashes may arise during assignment.
     - **Category F**: Invalid session reference data or laboratory misconfiguration.
4. **Key Takeaway**: Preflight provides transparent, explainable institutional feedback before solver execution.

---

## Demo 4 — Timetable Generation with CP-SAT

### Scenario
Execute the Google OR-Tools CP-SAT scheduler to assign assistants across all active B.Tech lab sessions.

1. Navigate to **Scheduling** (`/admin/scheduling`).
2. Enter an optional run tag (e.g. `2026-Fall-Run-1`) or leave blank for automatic timestamping.
3. Click **Generate Timetable Allocation**.
4. **Observe Execution Metrics**:
   - Execution time (typically < 300 ms for synthetic demo sets).
   - Total sessions evaluated, total staffed sessions, and unassigned sessions.
   - Each unassigned session displays a clear, categorized diagnostic reason (e.g., Category B: Time Slot Unavailability).

---

## Demo 5 — 7-Pass Lexicographic Optimization Review

### Scenario
Inspect how the sequential solver satisfied competing institutional objectives without compromise.

1. In the **Scheduling Results** view, review the sequential pass results:
   - **Pass 1 (Staffing)**: Maximized total lab coverage. The resulting count $\text{OPT}_1$ is locked as a hard equality constraint `total_staffed == OPT1`.
   - **Pass 2 (Guide Match)**: Maximized sessions where student's guide is the lab faculty. Proved $\text{OPT}_2$ is locked `guide_matches == OPT2`.
   - **Pass 3 (Domain Match)**: Maximized student research domain alignment. Proved $\text{OPT}_3$ is locked `domain_matches == OPT3`.
   - **Pass 4 (Preferences)**: Maximized student ranked subject preferences. Proved $\text{OPT}_4$ is locked `preference_score == OPT4`.
   - **Pass 5 (Experience Penalty)**: Minimized repetitive lab assignments to encourage skill broadening. Proved $\text{OPT}_5$ is locked `experience_penalty == OPT5`.
   - **Pass 6 (Workload Fairness)**: Minimized workload spread $(L_{\max} - L_{\min})$. Proved $\text{OPT}_6$ is locked `workload_imbalance == OPT6`.
   - **Pass 7 (Deterministic Tie-Break)**: Broke residual mathematical symmetries deterministically using registration number order.
2. Emphasize: **No weighted sum distortion. Lower-priority objectives never degrade higher-priority achievements.**

---

## Demo 6 — Student Portal Verification & Data Isolation (IDOR Protection)

### Scenario
Log in as an allocated postgraduate student to inspect the published schedule and verify data isolation.

1. Log out from the Admin session.
2. Navigate to: `http://localhost:3000/login/student`
3. Enter student credentials:
   - Registration Number: e.g. `2026MTECH01`
   - Password: `Password123!`
4. Click **Sign In**.
5. **Inspect the Student Portal** (`/student/timetable`):
   - The student views **only their personal assigned lab sessions**.
   - Details displayed: Subject Name, Section, Lab Venue, In-charge Faculty, Day, and Time Slot.
   - Verify: Attempting to supply another student's ID or access administrative endpoints returns **HTTP 403 Forbidden** or **HTTP 401 Unauthorized**.

---

## Demo 7 — Controlled Manual Override & Non-Destructive Versioning

### Scenario
An administrator adjusts a student assignment due to a departmental research request, demonstrating non-destructive cloning and stale-version concurrency protection.

1. Log back in as Administrator.
2. Navigate to **Timetable Versions** (`/admin/versions`).
3. Select the latest active timetable version (e.g. `v1.0`).
4. Click **Inspect Sessions** and locate a staffed session.
5. Click **Adjust TA**:
   - The modal queries valid candidate options with real-time hard-constraint validation.
   - Note: Candidates with time-slot collisions or ineligible degree levels are visibly flagged and disabled.
6. Select an eligible, available candidate and provide a mandatory institutional reason (e.g., *"Guide requested reallocation for thesis project alignment"*).
7. Click **Confirm Reassignment**:
   - The system creates a new revision tagged `v1.0-rev1`.
   - The original `v1.0` is preserved intact and transitioned to `ARCHIVED`.
   - An immutable record is written to the **Audit Log** (`/admin/audit-logs`).
8. **Demonstrate Stale-Version Protection**:
   - Attempting to submit another override using the original `v1.0` ID is rejected with **HTTP 409 Conflict**: *"The timetable version is stale; a newer revision already exists. Refresh and use the latest revision."*
9. **Verify Student Portal Update**:
   - Switch back to the Student Portal.
   - The replacement student immediately sees the new lab session on their timetable without administrative republishing.
   - The replaced student no longer sees the reassigned session on their active timetable.

---

## Demo 8 — Google Sheets Integration (Data Synchronization)

### Scenario
Demonstrate automated ingestion of candidate submissions from Google Forms / Google Sheets.

> **Note on Live Testing**: This demonstration requires valid Google Cloud service account credentials and a target spreadsheet ID configured in `.env`. If credentials are not configured, the interface displays: *"Google Sheets integration is not configured"*.

1. Navigate to **Data Integration** (`/admin/integrations/google-sheets`).
2. **Review Connection Status**:
   - Displays spreadsheet ID, worksheet tab name, and service account status.
3. **Execute Dry-Run Preview**:
   - Click **Run Dry-Run Preview**.
   - The system connects to Google Sheets API, parses columns using fuzzy header normalization, and validates each row against Pydantic models.
   - The preview table highlights: New Students to be created, Existing Students to be updated, and Rows with Validation Errors (e.g. duplicate roll numbers).
4. **Execute Transactional Sync**:
   - Click **Synchronize to Database**.
   - System commits student records, preferences, and availability within an atomic database transaction.

---

## Demo 9 — Official Document Exports & Version Isolation

### Scenario
Generate university-grade PDF and Excel reports, proving strict version binding.

1. Navigate to **Timetable Versions** (`/admin/versions`).
2. For version `v1.0-rev1`, click **Export PDF**:
   - Generates an official university timetable PDF formatted with ReportLab.
   - Note the header metadata: Version Tag `v1.0-rev1`, Status `OPTIMIZED`, and manual override markers.
3. Click **Export Excel**:
   - Downloads a formatted multi-sheet `.xlsx` workbook containing a `Version Info` metadata sheet and detailed session assignment sheets.
4. Navigate to **Diagnostics** (`/admin/diagnostics`):
   - Select version `v1.0-rev1` and click **Export Diagnostics PDF**.
   - Note that conflict records and unassigned sessions correspond strictly to version `v1.0-rev1`.
   - Historical diagnostic reports for archived versions (e.g., `v1.0`) remain accessible via explicit version ID and **never mix records across versions**.

