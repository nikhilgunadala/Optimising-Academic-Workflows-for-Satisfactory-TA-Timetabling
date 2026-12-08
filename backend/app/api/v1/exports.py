import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Response, Query
from sqlalchemy.orm import Session

from backend.app.api.deps import get_sync_db, require_admin, require_student
from backend.app.models.user import User
from backend.app.models.timetable import TimetableVersion
from backend.app.services.export_service import ExportService

router = APIRouter(prefix="/exports", tags=["Reporting & Document Exports"])


# =============================================================================
# 1. TIMETABLE EXPORTS (ADMIN / ACADEMIC)
# =============================================================================

@router.get("/timetables/{version_id}/pdf")
def export_timetable_pdf(
    version_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Generates official university PDF document for a complete timetable version."""
    version = db.get(TimetableVersion, version_id)
    if not version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Timetable version '{version_id}' not found."
        )

    pdf_bytes = ExportService.generate_timetable_pdf(db=db, version_id=version_id)
    filename = f"timetable_{version.version_tag.replace(' ', '_').lower()}.pdf"

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@router.get("/timetables/{version_id}/excel")
def export_timetable_excel(
    version_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Generates multi-sheet Excel workbook for a complete timetable version."""
    version = db.get(TimetableVersion, version_id)
    if not version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Timetable version '{version_id}' not found."
        )

    excel_bytes = ExportService.generate_timetable_excel(db=db, version_id=version_id)
    filename = f"timetable_{version.version_tag.replace(' ', '_').lower()}.xlsx"

    return Response(
        content=excel_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


# =============================================================================
# 2. DIAGNOSTICS EXPORTS (ADMIN)
# =============================================================================

@router.get("/timetables/{version_id}/diagnostics/pdf")
def export_timetable_diagnostics_pdf(
    version_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Generates official PDF report of feasibility conflicts strictly bound to version_id in path."""
    return export_diagnostics_pdf(version_id=version_id, current_user=current_user, db=db)


@router.get("/diagnostics/pdf")
def export_diagnostics_pdf(
    version_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """
    Generates official PDF report of feasibility conflicts and diagnostic failure breakdown
    strictly bound to an explicitly specified timetable version.
    """
    version = db.get(TimetableVersion, version_id)
    if not version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Timetable version '{version_id}' not found."
        )
    pdf_bytes = ExportService.generate_diagnostics_pdf(db=db, version_id=version_id)
    filename = f"timetable_diagnostics_{version.version_tag.replace(' ', '_').lower()}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@router.get("/timetables/{version_id}/diagnostics/excel")
def export_timetable_diagnostics_excel(
    version_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Generates Excel workbook of feasibility conflicts strictly bound to version_id in path."""
    return export_diagnostics_excel(version_id=version_id, current_user=current_user, db=db)


@router.get("/diagnostics/excel")
def export_diagnostics_excel(
    version_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """
    Generates Excel workbook of feasibility conflicts with Category breakdown sheet
    strictly bound to an explicitly specified timetable version.
    """
    version = db.get(TimetableVersion, version_id)
    if not version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Timetable version '{version_id}' not found."
        )
    excel_bytes = ExportService.generate_diagnostics_excel(db=db, version_id=version_id)
    filename = f"timetable_diagnostics_{version.version_tag.replace(' ', '_').lower()}.xlsx"
    return Response(
        content=excel_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


# =============================================================================
# 3. STUDENT PERSONAL TIMETABLE EXPORTS (STUDENT SELF-SERVICE)
# =============================================================================

@router.get("/my-timetable/pdf")
def export_my_timetable_pdf(
    version_id: Optional[uuid.UUID] = Query(default=None),
    auth: tuple = Depends(require_student),
    db: Session = Depends(get_sync_db),
):
    """
    Exports authenticated student's personalized lab schedule as PDF.
    Strictly isolated: student identity is derived exclusively from auth token.
    """
    user, student = auth
    if version_id:
        version = db.get(TimetableVersion, version_id)
        if not version:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Timetable version '{version_id}' not found."
            )
    pdf_bytes = ExportService.generate_student_timetable_pdf(
        db=db,
        student=student,
        version_id=version_id
    )
    filename = f"my_timetable_{student.registration_number.lower()}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@router.get("/my-timetable/excel")
def export_my_timetable_excel(
    version_id: Optional[uuid.UUID] = Query(default=None),
    auth: tuple = Depends(require_student),
    db: Session = Depends(get_sync_db),
):
    """
    Exports authenticated student's personalized lab schedule as Excel workbook.
    Strictly isolated: student identity is derived exclusively from auth token.
    """
    user, student = auth
    if version_id:
        version = db.get(TimetableVersion, version_id)
        if not version:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Timetable version '{version_id}' not found."
            )
    excel_bytes = ExportService.generate_student_timetable_excel(
        db=db,
        student=student,
        version_id=version_id
    )
    filename = f"my_timetable_{student.registration_number.lower()}.xlsx"
    return Response(
        content=excel_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )

