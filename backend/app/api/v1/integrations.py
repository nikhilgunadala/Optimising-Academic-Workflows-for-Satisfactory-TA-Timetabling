import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.api.deps import get_sync_db, require_admin
from backend.app.models.user import User
from backend.app.schemas.integrations import (
    GoogleSheetsConfigStatus,
    GoogleSheetsPreviewRequest,
    GoogleSheetsPreviewResponse,
    GoogleSheetsSyncRequest,
    GoogleSheetsSyncResponse
)
from backend.app.services.google_sheets_service import GoogleSheetsService

router = APIRouter(prefix="/admin/integrations/google-sheets", tags=["Admin Google Sheets Integration"])


@router.get("/status", response_model=GoogleSheetsConfigStatus)
def get_google_sheets_status(
    current_user: User = Depends(require_admin),
):
    """Retrieves current Google Sheets configuration and readiness status."""
    return GoogleSheetsService.get_config_status()


@router.post("/preview", response_model=GoogleSheetsPreviewResponse)
def preview_google_sheets_sync(
    payload: Optional[GoogleSheetsPreviewRequest] = None,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """
    Performs a non-mutating dry-run preview of candidate responses from Google Sheets.
    Checks headers, detects additions, updates, duplicate roll numbers, and validation errors.
    """
    try:
        sheet_id = payload.spreadsheet_id if payload else None
        ws_name = payload.worksheet_name if payload else None
        return GoogleSheetsService.preview_sync(db, spreadsheet_id=sheet_id, worksheet_name=ws_name)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Preview failed: {str(e)}"
        )


@router.post("/sync", response_model=GoogleSheetsSyncResponse)
def execute_google_sheets_sync(
    payload: Optional[GoogleSheetsSyncRequest] = None,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """
    Executes transactional synchronization from Google Sheets.
    Aborts and rolls back if duplicates or validation errors are present.
    Audit log is created automatically.
    """
    try:
        sheet_id = payload.spreadsheet_id if payload else None
        ws_name = payload.worksheet_name if payload else None
        result = GoogleSheetsService.sync_google_sheet(
            db=db,
            actor_id=current_user.id,
            spreadsheet_id=sheet_id,
            worksheet_name=ws_name
        )
        if not result.success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result.message
            )
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Sync execution failed: {str(e)}"
        )

