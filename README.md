# Automated M.Tech & Ph.D. Lab Timetable Allocation & Management System

[![Build Status](https://img.shields.io/badge/build-passing-brightgreen)]()
[![Tests](https://img.shields.io/badge/tests-130%20backend%20%7C%2028%20frontend-brightgreen)]()
[![License](https://img.shields.io/badge/license-Proprietary-blue)]()

An enterprise-grade academic operations platform designed to automate the assignment of eligible postgraduate (M.Tech) and doctoral (Ph.D.) students as Teaching Assistants (TAs) to an immutable, pre-established undergraduate (B.Tech) laboratory timetable.

---

## 1. Project Purpose & Core Invariants

In higher education institutions, allocating postgraduate teaching assistants to undergraduate laboratory sessions is a highly constrained combinatorial challenge. The system solves this problem while enforcing strict institutional policies:

- **Immutable B.Tech Timetable**: The undergraduate lab schedule (day, slot, subject, lab room, section, and faculty) is fixed upstream and read-only. The system assigns eligible assistants to sessions; it **never modifies the B.Tech timetable**.
- **Single TA Staffing**: Exactly one Teaching Assistant is assigned per lab session when feasible. When no feasible TA exists, the session remains `UNASSIGNED` and a diagnostic conflict reason is recorded. The system never fabricates an assignment.
- **No Weekly Workload Cap**: There is no artificial weekly quota or ceiling on hours. A student may assist multiple lab sessions per week provided hard constraints (such as time-slot non-overlap) are respected.
- **Exception-Based Availability**: Candidate availability is modeled using negative exceptions. An unrecorded time slot indicates the candidate is **AVAILABLE**.

---

## 2. Core Architecture

The allocation pipeline follows a strictly layered, unidirectional processing workflow:

```mermaid
flowchart TD
    A["Fixed B.Tech Timetable (CSV / XLSX / DB)"] --> B["Upstream Validation Service"]
    B --> C["Postgraduate Candidate Roster"]
    C --> D["Eligibility Engine (Degree / Year / Availability)"]
    D --> E["Session Candidate Bipartite Graph"]
    E --> F["Preflight Feasibility Diagnostics (Categories A-F)"]
    F --> G["CP-SAT 7-Pass Sequential Lexicographic Engine"]
    G --> H["Deterministic Tie-Break"]
    H --> I["Transactional Persistence (TimetableVersion & Assignments)"]
    I --> J["Admin Review & Inspection"]
    J --> K["Manual Override with Non-Destructive Versioning"]
    K --> L["Student Portal & Official PDF/Excel Exports"]
```

---

## 3. Technology Stack

The platform is constructed using modern, type-safe, open-source technologies:

### Backend
- **FastAPI** (`>=0.110.0`): Asynchronous, high-performance RESTful API framework.
- **Python** (`3.11+`): Core runtime environment.
- **Google OR-Tools CP-SAT** (`>=9.9.0`): Constraint programming solver for combinatorial optimization.
- **SQLAlchemy 2.0** (`>=2.0.28`): Type-safe Object-Relational Mapper (ORM) supporting both async and sync engines.
- **Alembic** (`>=1.13.1`): Declarative relational schema migration tool.
- **PostgreSQL**: Production relational database management system (with **SQLite** supported for local testing).
- **ReportLab** (`>=4.0.0`): Programmatic university-standard PDF document generation.
- **OpenPyXL** (`>=3.1.2`) & **Pandas** (`>=2.2.0`): Multi-sheet Excel workbook export and CSV/XLSX ingestion.
- **Bcrypt** (`>=4.1.0`) & **PyJWT** (`>=2.8.0`): Cryptographic password hashing and JSON Web Token authorization.

### Frontend
- **React 18** (`18.3.1`): Component-based user interface.
- **TypeScript** (`~5.6.2`): Strict compile-time type safety across domain entities and API schemas.
- **Vite** (`6.0.1`): Build tool and development server.
- **Tailwind CSS** (`3.4.16`): Utility-first styling with responsive layouts.
- **Lucide React** (`0.468.0`): Interface iconography.
- **Axios** (`1.7.9`): HTTP client with JWT interceptors and standardized error handling.
- **Vitest** (`2.1.8`) & **Testing Library**: Unit and integration test harness.

### Infrastructure & Deployment
- **Docker** & **Docker Compose**: Containerization and multi-service deployment.
- **Nginx (Alpine)**: Production frontend web server and reverse proxy.

---

## 4. Curricular Eligibility Rules

Postgraduate lab allocations are strictly governed by degree program and academic stage:

| Degree Program | Eligible Curricular Levels | Prohibited Levels |
| :--- | :--- | :--- |
| **M.Tech** | • 1st-Year B.Tech Labs<br>• C Programming Lab (any year) | • 2nd, 3rd, and 4th-Year non-programming B.Tech Labs |
| **Ph.D.** | • 2nd-Year B.Tech Labs<br>• 3rd-Year B.Tech Labs<br>• 4th-Year B.Tech Labs | • 1st-Year B.Tech Labs (unless designated C Programming) |

*Active vs. Ineligible Separation*: Inactive user accounts are blocked from system access. Active students who are curricularly ineligible for a specific semester can still authenticate to access their historical records and profile.

---

## 5. Scheduling Optimization Hierarchy

The CP-SAT scheduling engine executes a **7-pass sequential lexicographic optimization**. Higher-priority objectives are permanently locked at their proved optimum values via exact equality constraints before subsequent objectives are optimized:

| Pass | Objective Name | Mathematical Goal | Equality Lock Added |
| :---: | :--- | :---: | :--- |
| **1** | **Maximize Staffing** | $\max \sum_{s, j} X[s, j]$ | $\text{Staffing} == \text{OPT}_1$ |
| **2** | **Maximize Guide-Faculty Matches** | $\max \sum_{\text{guide matches}} X[s, j]$ | $\text{GuideMatches} == \text{OPT}_2$ |
| **3** | **Maximize Research-Domain Matches** | $\max \sum_{\text{domain matches}} X[s, j]$ | $\text{DomainMatches} == \text{OPT}_3$ |
| **4** | **Maximize Ranked Lab Preferences** | $\max \sum_{s, j} w_r \cdot X[s, j]$ | $\text{PreferenceScore} == \text{OPT}_4$ |
| **5** | **Minimize Previous Experience Penalty** | $\min \sum_{s, j} P_{\text{exp}} \cdot X[s, j]$ | $\text{ExperiencePenalty} == \text{OPT}_5$ |
| **6** | **Minimize Workload Imbalance** | $\min (L_{\max} - L_{\min})$ | $\text{WorkloadSpread} == \text{OPT}_6$ |
| **7** | **Deterministic Tie-Break** | $\max \sum_j W_j \cdot L_j$ | Resolves alternative optimal assignments |

- **Strict Optimality**: Every optimization pass requires a solver status of `OPTIMAL`. Sub-optimal or non-optimal states halt execution immediately.
- **Pass 6 Fairness**: Workload balancing is a soft optimization goal, **not** an artificial constraint on maximum sessions.

---

## 6. Major System Features

- **Admin Authentication**: Email-based login with single-use, cryptographically secure 6-digit OTP (HMAC-SHA256 hashed, 5-minute expiry, max 3 attempts).
- **Student Authentication**: Registration number and bcrypt-hashed password authentication.
- **Role-Based Access Control**: Strict segregation between Admin and Student interfaces with route guards and IDOR protection.
- **Preflight Diagnostics**: Identifies unstaffable sessions prior to scheduling, categorizing constraints into Categories A through F.
- **Manual Timetable Adjustment**:
  - Revalidates hard constraints (eligibility, availability, time-slot overlap) live.
  - Applies non-destructive version cloning (`v1.0` $\rightarrow$ `v1.0-rev1`).
  - Superseded source version transitions atomically to `ARCHIVED`.
  - Stale-version concurrency protection returns `HTTP 409 Conflict`.
- **Student Portal**:
  - Automatically loads assignments for the latest active revision head.
  - Permits historical timetable inspection via explicit version query parameters.
- **Google Sheets Ingestion**:
  - Service-account based ingestion with dry-run comparison and preview.
  - Header alias normalization, duplicate registration detection, and atomic sync.
- **Reporting & Exports**:
  - Official university PDF timetable and multi-sheet Excel workbooks.
  - Diagnostics PDF and Excel exports strictly bound to explicit timetable versions.
- **Audit Logging**: Comprehensive, immutable trail of all overrides, removals, and administrative modifications without secret leakage.

---

## 7. Installation & Local Setup

### Prerequisites
- **Python**: Version `3.11` or higher
- **Node.js**: Version `18.x` or `20.x` (LTS)
- **Database**: PostgreSQL 14+ (or built-in SQLite for development/testing)

### Backend Setup
1. Clone the repository and navigate to the project directory:
   ```bash
   cd UROP
   ```
2. Create and activate a Python virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
3. Install dependencies:
   ```powershell
   pip install --upgrade pip
   pip install -e backend
   pip install pytest pytest-asyncio httpx
   ```
4. Copy the environment configuration template:
   ```powershell
   Copy-Item .env.example .env
   ```
5. Apply database migrations:
   ```powershell
   alembic -c backend/alembic.ini upgrade head
   ```

### Frontend Setup
1. Navigate to the frontend directory:
   ```powershell
   cd frontend
   ```
2. Install Node dependencies:
   ```powershell
   npm install
   ```

---

## 8. Running the Application

### Start the Backend
From the repository root with virtual environment activated:
```powershell
$env:PYTHONPATH = "backend"
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```
- API Base URL: `http://localhost:8000`
- Interactive Swagger Documentation: `http://localhost:8000/docs`
- Healthcheck Endpoint: `http://localhost:8000/health`

### Start the Frontend
From the `frontend/` directory:
```powershell
npm run dev
```
- Web Application URL: `http://localhost:3000`

### Demo Fixtures
To populate the database with approved synthetic demo fixtures (206 B.Tech sessions, 30 M.Tech students, 60 Ph.D. students):
```bash
curl -X POST http://localhost:8000/api/v1/synthetic/seed
```
To purge demo fixtures:
```bash
curl -X DELETE http://localhost:8000/api/v1/synthetic/purge
```

---

## 9. Testing & Verification

The test suite validates database schema constraints, authentication, CP-SAT optimization, and manual override flows.

### Run Backend Tests (130 Tests)
```powershell
$env:PYTHONPATH = "backend"; python -m pytest tests/ -v
```

### Run Frontend Tests (28 Tests)
```powershell
cd frontend; npx vitest run
```

### Run Frontend Production Build
```powershell
npm run build --prefix frontend
```

---

## 10. Containerized Deployment (Docker)

The repository provides production deployment packaging via Docker and Docker Compose.

### Docker Compose Architecture
The multi-container stack consists of:
1. `db`: PostgreSQL 16 database with persistent volume and healthcheck.
2. `migration`: One-off container executing `alembic upgrade head`.
3. `backend`: FastAPI application running with Gunicorn/Uvicorn workers.
4. `frontend`: High-performance Nginx Alpine server serving the compiled React build and reverse-proxying API traffic.

### Launch with Docker Compose
```bash
# 1. Provide production environment settings
cp .env.example .env

# 2. Build and start containers in detached mode
docker compose up -d --build

# 3. View status and logs
docker compose ps
docker compose logs -f backend
```

---

## 11. Environment Variables Reference

| Variable Name | Default / Sample Value | Description |
| :--- | :--- | :--- |
| `PROJECT_NAME` | `"University Lab Timetable System"` | System display title |
| `API_V1_STR` | `"/api/v1"` | URL prefix for API routes |
| `ENVIRONMENT` | `"production"` | Environment mode (`development`, `testing`, `production`) |
| `DATABASE_URL` | `postgresql+asyncpg://user:pass@db:5432/timetable_db` | Async database connection string |
| `SYNC_DATABASE_URL` | `postgresql://user:pass@db:5432/timetable_db` | Sync database connection string for Alembic |
| `CURRICULAR_YEAR_POLICY` | `"STRICT"` | Upstream collision enforcement (`STRICT` / `PERMISSIVE_AUDIT`) |
| `SECRET_KEY` | `32+ char random string` | HMAC and JWT signing key |
| `ACCESS_TOKEN_EXPIRE_MINUTES`| `15` | Session JWT lifetime |
| `OTP_EXPIRE_MINUTES` | `5` | Admin login OTP expiration time |
| `OTP_MAX_ATTEMPTS` | `3` | Maximum incorrect OTP submissions before token revocation |
| `GOOGLE_SERVICE_ACCOUNT_FILE`| `""` | Optional path to Google Cloud credentials file |
| `GOOGLE_SHEETS_SPREADSHEET_ID`| `""` | Optional Google Sheet ID for candidate ingestion |
| `VITE_API_URL` | `"/api/v1"` | Frontend API base URL |

