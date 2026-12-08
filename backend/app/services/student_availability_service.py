import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session
from backend.app.models.preference import StudentAvailability


async def is_student_available(
    db: AsyncSession,
    student_id: uuid.UUID,
    time_slot_id: uuid.UUID
) -> bool:
    """
    Evaluates student availability using the approved exception-based semantics:
      1. If NO record exists for (student_id, time_slot_id) -> Return TRUE (Default Available).
      2. If record exists with is_available = FALSE -> Return FALSE (Declared Exception).
      3. If record exists with is_available = TRUE -> Return TRUE (Affirmed Available).
    """
    stmt = select(StudentAvailability.is_available).where(
        StudentAvailability.student_id == student_id,
        StudentAvailability.time_slot_id == time_slot_id
    )
    result = await db.execute(stmt)
    is_avail = result.scalar_one_or_none()

    if is_avail is None:
        return True  # Default Rule: Absence of row means student is AVAILABLE
    return is_avail


def is_student_available_sync(
    db: Session,
    student_id: uuid.UUID,
    time_slot_id: uuid.UUID
) -> bool:
    """Synchronous implementation of the exception-based availability evaluation."""
    stmt = select(StudentAvailability.is_available).where(
        StudentAvailability.student_id == student_id,
        StudentAvailability.time_slot_id == time_slot_id
    )
    is_avail = db.execute(stmt).scalar_one_or_none()

    if is_avail is None:
        return True  # Default Rule: Absence of row means student is AVAILABLE
    return is_avail

