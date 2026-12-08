import uuid
from typing import Optional
from fastapi import FastAPI, Depends, File, UploadFile, HTTPException, Query, status, Body
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.config import settings, CurricularYearPolicy
from backend.app.core.logging import logger
from backend.app.db.session import get_db, SyncSessionLocal
from backend.app.services.student_availability_service import (
    is_student_available, is_student_available_sync
)
from backend.app.services.upstream_validation_service import UpstreamValidationService
from backend.app.services.ingestion_service import IngestionService
from backend.app.services.synthetic_data_service import SyntheticDataService
from backend.app.services.eligibility_service import EligibilityService
from backend.app.services.preflight_service import PreflightService
from backend.app.services.scheduling_service import SchedulingService
from backend.app.schemas.common import ServiceResult
from backend.app.schemas.ingestion import IngestionReport
from backend.app.schemas.eligibility import SessionCandidateGraph, PreflightReport
from backend.app.schemas.scheduling import SchedulingParameters, SchedulingRunResponse
from backend.app.api.v1 import api_v1_router

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Mount Modular API v1 Routers (Auth, Student Portal, Admin Management)
app.include_router(api_v1_router, prefix=settings.API_V1_STR)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["System"])
async def health_check():
    return {
        "status": "healthy",
        "project": settings.PROJECT_NAME,
        "environment": settings.ENVIRONMENT.value,
        "version": "0.1.0"
    }


# Helper for sync session in background/file operations
def get_sync_db():
    db = SyncSessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.post(
    f"{settings.API_V1_STR}/btech-sessions/import",
    response_model=ServiceResult[IngestionReport],
    tags=["Upstream Ingestion"]
)
def import_btech_sessions(
    file: UploadFile = File(...),
    policy: CurricularYearPolicy = CurricularYearPolicy.STRICT,
    db: Session = Depends(get_sync_db)
):
    """Imports B.Tech laboratory sessions from CSV or XLSX with upstream validation."""
    contents = file.file.read()
    result = IngestionService.import_btech_sessions(
        db=db,
        file_bytes=contents,
        filename=file.filename or "import.csv",
        policy=policy
    )
    if not result.success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": "Upstream B.Tech timetable validation failed", "errors": [e.model_dump() for e in result.errors]}
        )
    return result


@app.post(
    f"{settings.API_V1_STR}/students/import",
    response_model=ServiceResult[IngestionReport],
    tags=["Candidate Ingestion"]
)
def import_students(
    file: UploadFile = File(...),
    db: Session = Depends(get_sync_db)
):
    """Imports M.Tech and Ph.D. Teaching Assistant candidates from CSV or XLSX."""
    contents = file.file.read()
    result = IngestionService.import_students(
        db=db,
        file_bytes=contents,
        filename=file.filename or "students.csv"
    )
    if not result.success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": "Student candidate import failed", "errors": [e.model_dump() for e in result.errors]}
        )
    return result


@app.get(
    f"{settings.API_V1_STR}/btech-sessions/validate",
    response_model=ServiceResult[bool],
    tags=["Upstream Validation"]
)
def validate_upstream_schedule(
    policy: CurricularYearPolicy = CurricularYearPolicy.STRICT,
    db: Session = Depends(get_sync_db)
):
    """Validates the current active B.Tech schedule against room, faculty, and section collision invariants."""
    return UpstreamValidationService.validate_btech_schedule_sync(db=db, policy=policy)


@app.get(
    f"{settings.API_V1_STR}/students/{{student_id}}/availability/{{time_slot_id}}",
    tags=["Availability"]
)
def check_availability(
    student_id: uuid.UUID,
    time_slot_id: uuid.UUID,
    db: Session = Depends(get_sync_db)
):
    """Evaluates student availability using the approved exception-based 3-state semantics."""
    available = is_student_available_sync(db=db, student_id=student_id, time_slot_id=time_slot_id)
    return {
        "student_id": str(student_id),
        "time_slot_id": str(time_slot_id),
        "is_available": available
    }


@app.post(
    f"{settings.API_V1_STR}/synthetic/seed",
    tags=["Synthetic Data Management"]
)
def seed_synthetic_fixtures(db: Session = Depends(get_sync_db)):
    """Seeds the approved synthetic demo fixtures (206 sessions, 30 M.Tech, 60 Ph.D.)."""
    counts = SyntheticDataService.seed_synthetic_fixtures(db)
    return {"message": "Synthetic demo data seeded successfully", "counts": counts}


@app.delete(
    f"{settings.API_V1_STR}/synthetic/purge",
    tags=["Synthetic Data Management"]
)
def purge_synthetic_fixtures(db: Session = Depends(get_sync_db)):
    """Cleanly purges all synthetic demo data without leaving orphaned rows."""
    counts = SyntheticDataService.purge_synthetic_data(db)
    return {"message": "Synthetic demo data purged cleanly", "deleted_counts": counts}


@app.get(
    f"{settings.API_V1_STR}/eligibility/sessions/{{session_id}}",
    response_model=SessionCandidateGraph,
    tags=["Eligibility & Candidate Graph"]
)
def get_session_candidate_graph(
    session_id: uuid.UUID,
    db: Session = Depends(get_sync_db)
):
    """Returns the complete candidate evaluation graph for a given B.Tech lab session."""
    try:
        return EligibilityService.get_candidates_for_session(db=db, session_id=session_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@app.get(
    f"{settings.API_V1_STR}/eligibility/preflight",
    response_model=PreflightReport,
    tags=["Pre-Flight Feasibility Diagnostics"]
)
def run_preflight_analysis(
    policy: CurricularYearPolicy = CurricularYearPolicy.STRICT,
    db: Session = Depends(get_sync_db)
):
    """Executes a pre-flight feasibility analysis across all active B.Tech lab sessions."""
    return PreflightService.analyze(db=db, policy=policy)


@app.post(
    f"{settings.API_V1_STR}/scheduling/generate",
    response_model=SchedulingRunResponse,
    tags=["Scheduling Engine"]
)
def generate_schedule(
    params: Optional[SchedulingParameters] = Body(default=None),
    db: Session = Depends(get_sync_db)
):
    """
    Executes the CP-SAT Sequential Lexicographic Scheduling Engine.
    Solves 7 passes (Staffing, Guide Match, Domain Match, Preference, Experience Penalty, Workload Fairness, Tie-Break)
    and transactionally persists timetable versions, assignments, and categorized conflicts.
    """
    try:
        return SchedulingService.generate_timetable(db=db, params=params)
    except Exception as e:
        logger.exception("Failed to generate timetable schedule")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Scheduling execution failed: {str(e)}"
        )


@app.get(
    f"{settings.API_V1_STR}/scheduling/versions/{{version_id}}",
    response_model=SchedulingRunResponse,
    tags=["Scheduling Engine"]
)
def get_timetable_version(
    version_id: uuid.UUID,
    db: Session = Depends(get_sync_db)
):
    """Retrieves an existing timetable version with all assignments and diagnostic conflicts."""
    result = SchedulingService.get_timetable_version(db=db, version_id=version_id)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Timetable version '{version_id}' not found."
        )
    return result


