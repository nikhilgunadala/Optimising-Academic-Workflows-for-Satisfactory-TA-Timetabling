import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.api.deps import get_sync_db, require_admin
from backend.app.models.user import User
from backend.app.schemas.manual_override import (
    OverrideValidationRequest,
    OverrideValidationResponse,
    ApplyOverrideRequest,
    RemoveAssignmentRequest,
    ApplyOverrideResponse,
    SessionCandidateListResponse,
)
from backend.app.services.manual_override_service import ManualOverrideService

router = APIRouter(tags=["Admin Manual Timetable Adjustment"])


# =============================================================================
# MANUAL TIMETABLE ADJUSTMENT ENDPOINTS
# =============================================================================

@router.post(
    "/admin/timetable-versions/{version_id}/assignments/validate",
    response_model=OverrideValidationResponse,
)
@router.post(
    "/admin/scheduling/versions/{version_id}/assignments/validate",
    response_model=OverrideValidationResponse,
)
def validate_timetable_override(
    version_id: uuid.UUID,
    payload: OverrideValidationRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """
    Validates a proposed TA reassignment or unassignment against all hard constraints
    (degree/year scope, exception-based availability, time slot overlap, active status).
    Does NOT modify the database.
    """
    return ManualOverrideService.validate_override(
        db=db,
        version_id=version_id,
        session_id=payload.session_id,
        proposed_student_id=payload.proposed_student_id,
    )


@router.post(
    "/admin/timetable-versions/{version_id}/assignments/override",
    response_model=ApplyOverrideResponse,
)
@router.post(
    "/admin/scheduling/versions/{version_id}/assignments/override",
    response_model=ApplyOverrideResponse,
)
def apply_timetable_override(
    version_id: uuid.UUID,
    payload: ApplyOverrideRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """
    Applies a manual TA override to a session non-destructively:
    - Validates all hard constraints
    - Clones the source version into a new revision (e.g. 'v1.0-rev1')
    - Updates the target assignment with is_manual_override=True
    - Resolves conflicts or records unassignments
    - Records an audit log entry
    """
    return ManualOverrideService.apply_override(
        db=db,
        version_id=version_id,
        session_id=payload.session_id,
        proposed_student_id=payload.proposed_student_id,
        reason=payload.reason,
        actor_id=current_user.id,
        custom_revision_tag=payload.revision_tag,
    )


@router.post(
    "/admin/timetable-versions/{version_id}/assignments/remove",
    response_model=ApplyOverrideResponse,
)
@router.post(
    "/admin/scheduling/versions/{version_id}/assignments/remove",
    response_model=ApplyOverrideResponse,
)
def remove_timetable_assignment(
    version_id: uuid.UUID,
    payload: RemoveAssignmentRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """
    Removes a TA assignment from a session non-destructively:
    - Clones the source version into a new revision
    - Removes the assignment from the new revision
    - Creates a diagnostic conflict record for the unassigned session
    - Records an audit log entry
    """
    return ManualOverrideService.apply_override(
        db=db,
        version_id=version_id,
        session_id=payload.session_id,
        proposed_student_id=None,
        reason=payload.reason,
        actor_id=current_user.id,
        custom_revision_tag=payload.revision_tag,
    )


@router.get(
    "/admin/timetable-versions/{version_id}/sessions/{session_id}/candidates",
    response_model=SessionCandidateListResponse,
)
@router.get(
    "/admin/scheduling/versions/{version_id}/sessions/{session_id}/candidates",
    response_model=SessionCandidateListResponse,
)
def list_session_candidates_for_override(
    version_id: uuid.UUID,
    session_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """
    Lists all potential candidate students for a specific lab session within a timetable version,
    evaluating hard eligibility, availability, overlap, and optimization hints.
    """
    return ManualOverrideService.get_session_candidates_for_override(
        db=db,
        version_id=version_id,
        session_id=session_id,
    )

