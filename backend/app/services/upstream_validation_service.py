import uuid
from typing import List, Optional, Set, Tuple
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.config import settings, CurricularYearPolicy
from backend.app.models.academic import BTechSection, Faculty, Laboratory, Subject, TimeSlot
from backend.app.models.session import (
    BTechLabSession, FacultyAvailability, LaboratoryAvailability
)
from backend.app.models.timetable import ConflictCategory
from backend.app.schemas.common import DiagnosticError, ServiceResult


class UpstreamValidationService:
    @classmethod
    def validate_btech_schedule_sync(
        cls,
        db: Session,
        sessions: Optional[List[BTechLabSession]] = None,
        policy: Optional[CurricularYearPolicy] = None
    ) -> ServiceResult[bool]:
        """
        Validates the fixed upstream B.Tech timetable against hard invariants:
          1. Laboratory single-booking in the same slot.
          2. Faculty single-booking in the same slot.
          3. Section single-booking in the same slot.
          4. Curricular-year consistency (STRICT vs PERMISSIVE_AUDIT).
          5. Optional faculty availability exceptions.
          6. Optional laboratory availability exceptions.
        """
        active_policy = policy or settings.CURRICULAR_YEAR_POLICY
        errors: List[DiagnosticError] = []

        if sessions is None:
            stmt = select(BTechLabSession).where(BTechLabSession.is_active == True)
            sessions = list(db.execute(stmt).scalars().all())

        # Track collisions per time slot
        room_slot_seen: Set[Tuple[uuid.UUID, uuid.UUID]] = set()
        faculty_slot_seen: Set[Tuple[uuid.UUID, uuid.UUID]] = set()
        section_slot_seen: Set[Tuple[uuid.UUID, uuid.UUID]] = set()

        for idx, sess in enumerate(sessions):
            row_id = getattr(sess, "id", None)
            time_slot_id = sess.time_slot_id
            room_id = sess.laboratory_id
            faculty_id = sess.faculty_id
            section_id = sess.section_id

            # 1. Room collision
            room_key = (room_id, time_slot_id)
            if room_key in room_slot_seen:
                errors.append(DiagnosticError(
                    row_number=idx + 1,
                    field="laboratory_id",
                    category=ConflictCategory.F,
                    message=f"Upstream Collision: Laboratory '{room_id}' is double-booked at time slot '{time_slot_id}'."
                ))
            else:
                room_slot_seen.add(room_key)

            # 2. Faculty collision
            faculty_key = (faculty_id, time_slot_id)
            if faculty_key in faculty_slot_seen:
                errors.append(DiagnosticError(
                    row_number=idx + 1,
                    field="faculty_id",
                    category=ConflictCategory.F,
                    message=f"Upstream Collision: Faculty '{faculty_id}' is scheduled for multiple concurrent sessions at time slot '{time_slot_id}'."
                ))
            else:
                faculty_slot_seen.add(faculty_key)

            # 3. Section collision
            section_key = (section_id, time_slot_id)
            if section_key in section_slot_seen:
                errors.append(DiagnosticError(
                    row_number=idx + 1,
                    field="section_id",
                    category=ConflictCategory.F,
                    message=f"Upstream Collision: Section '{section_id}' is scheduled for multiple concurrent labs at time slot '{time_slot_id}'."
                ))
            else:
                section_slot_seen.add(section_key)

            # 4. Curricular-year consistency
            # Query section and subject btech_year
            section = db.get(BTechSection, section_id)
            subject = db.get(Subject, sess.subject_id)

            if section and subject:
                if section.btech_year != subject.btech_year:
                    if active_policy == CurricularYearPolicy.STRICT:
                        errors.append(DiagnosticError(
                            row_number=idx + 1,
                            field="btech_year",
                            category=ConflictCategory.F,
                            message=f"Curricular Mismatch (STRICT): Section '{section.section_name}' year ({section.btech_year}) does not match subject '{subject.code}' curriculum year ({subject.btech_year})."
                        ))
                    else:
                        # PERMISSIVE_AUDIT policy logs warning but allows
                        pass

            # 5. Optional Faculty Availability
            fac_avail = db.execute(
                select(FacultyAvailability.is_available).where(
                    FacultyAvailability.faculty_id == faculty_id,
                    FacultyAvailability.time_slot_id == time_slot_id
                )
            ).scalar_one_or_none()
            if fac_avail is False:
                errors.append(DiagnosticError(
                    row_number=idx + 1,
                    field="faculty_id",
                    category=ConflictCategory.F,
                    message=f"Faculty Unavailability: Faculty '{faculty_id}' is marked unavailable at slot '{time_slot_id}'."
                ))

            # 6. Optional Laboratory Availability
            lab_avail = db.execute(
                select(LaboratoryAvailability.is_available).where(
                    LaboratoryAvailability.laboratory_id == room_id,
                    LaboratoryAvailability.time_slot_id == time_slot_id
                )
            ).scalar_one_or_none()
            if lab_avail is False:
                errors.append(DiagnosticError(
                    row_number=idx + 1,
                    field="laboratory_id",
                    category=ConflictCategory.F,
                    message=f"Laboratory Unavailability: Laboratory '{room_id}' is marked unavailable/under maintenance at slot '{time_slot_id}'."
                ))

        is_valid = len(errors) == 0
        return ServiceResult(
            success=is_valid,
            data=is_valid,
            errors=errors,
            metadata={
                "total_sessions_checked": len(sessions),
                "policy": active_policy.value,
                "violation_count": len(errors)
            }
        )

