import uuid
import re
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from sqlalchemy import select, func, and_, or_
from sqlalchemy.orm import Session, joinedload
from fastapi import HTTPException, status

from backend.app.models.user import User
from backend.app.models.academic import Subject, FacultyResearchArea, TimeSlot
from backend.app.models.student import Student, DegreeProgram
from backend.app.models.preference import StudentAvailability
from backend.app.models.session import BTechLabSession
from backend.app.models.timetable import (
    TimetableVersion, TimetableAssignment, TimetableConflict,
    TimetableStatus, ConflictCategory
)
from backend.app.services.audit_service import AuditService
from backend.app.schemas.manual_override import (
    OverrideValidationResponse,
    ApplyOverrideResponse,
    CandidateOption,
    SessionCandidateListResponse,
)


class ManualOverrideService:
    """
    Controlled Manual Timetable Adjustment Service:
    - Enforces strict hard constraints (Degree/Year/C-Prog scope, Exception-based availability, Time-slot overlap, Session validity).
    - Guarantees single TA per session.
    - Post-scheduling adjustment without solver rerun.
    - Non-destructive revisioning (creates new revision version, preserves historical version).
    - Immutable B.Tech lab sessions (read-only base schedule).
    - Strict administrative audit logging.
    """

    @classmethod
    def _parse_version_tag(cls, tag: str) -> tuple[str, int]:
        """
        Parses a version tag into its lineage base tag and sequential revision number.
        e.g.:
          'v1.0' -> ('v1.0', 0)
          'v1.0-rev1' -> ('v1.0', 1)
          'v1.0-rev5' -> ('v1.0', 5)
        """
        match = re.search(r"^(.*?)-rev(\d+)$", tag)
        if match:
            return match.group(1), int(match.group(2))
        return tag, 0

    @classmethod
    def is_latest_revision_head(cls, db: Session, version: TimetableVersion) -> tuple[bool, Optional[str]]:
        """
        Determines whether the given version is the current head of its revision lineage.
        Returns (is_head, latest_version_tag).
        A version is stale if it is ARCHIVED or if a newer revision exists in its lineage.
        """
        if version.status == TimetableStatus.ARCHIVED:
            return False, None

        clean_base, cur_rev = cls._parse_version_tag(version.version_tag)
        prefix = f"{clean_base}-rev"

        stmt = select(TimetableVersion.version_tag).where(
            or_(
                TimetableVersion.version_tag == clean_base,
                TimetableVersion.version_tag.like(f"{prefix}%"),
            )
        )
        existing_tags = db.execute(stmt).scalars().all()

        highest_rev = cur_rev
        highest_tag = version.version_tag
        for tag in existing_tags:
            b, rev = cls._parse_version_tag(tag)
            if b == clean_base and rev > highest_rev:
                highest_rev = rev
                highest_tag = tag

        if highest_rev > cur_rev:
            return False, highest_tag
        return True, highest_tag

    @classmethod
    def _generate_next_revision_tag(cls, db: Session, base_tag: str) -> str:
        """
        Determines the next sequential revision tag for a given base version tag.
        E.g., if base is 'v1.0' or 'v1.0-rev1', generates 'v1.0-rev1', 'v1.0-rev2', etc.
        """
        # Strip existing -rev\d+ suffix if present
        clean_base, _ = cls._parse_version_tag(base_tag)
        prefix = f"{clean_base}-rev"

        stmt = select(TimetableVersion.version_tag).where(
            TimetableVersion.version_tag.like(f"{prefix}%")
        )
        existing_tags = db.execute(stmt).scalars().all()

        highest_num = 0
        for tag in existing_tags:
            b, num = cls._parse_version_tag(tag)
            if b == clean_base and num > highest_num:
                highest_num = num

        return f"{clean_base}-rev{highest_num + 1}"

    @classmethod
    def validate_override(
        cls,
        db: Session,
        version_id: uuid.UUID,
        session_id: uuid.UUID,
        proposed_student_id: Optional[uuid.UUID],
    ) -> OverrideValidationResponse:
        """
        Validates a proposed TA reassignment or unassignment against all hard constraints
        and verifies that the target version is the current head of its revision lineage.
        Does NOT modify the database.
        """
        # 1. Verify TimetableVersion exists and is the current head of its revision lineage
        version = db.get(TimetableVersion, version_id)
        if not version:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Timetable version '{version_id}' not found."
            )

        is_head, latest_tag = cls.is_latest_revision_head(db, version)
        if not is_head:
            return OverrideValidationResponse(
                valid=False,
                conflict_category=ConflictCategory.E,
                message="The timetable version is stale; a newer revision already exists. Refresh and use the latest revision.",
                exclusion_reasons=["STALE_TIMETABLE_VERSION"],
                session_details=None,
            )

        # 2. Verify Session exists and is active
        session_stmt = (
            select(BTechLabSession)
            .options(
                joinedload(BTechLabSession.subject),
                joinedload(BTechLabSession.time_slot),
                joinedload(BTechLabSession.section),
                joinedload(BTechLabSession.laboratory),
                joinedload(BTechLabSession.faculty),
            )
            .where(BTechLabSession.id == session_id)
        )
        session = db.execute(session_stmt).unique().scalar_one_or_none()
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"B.Tech lab session '{session_id}' not found."
            )

        session_details = {
            "session_id": str(session.id),
            "subject_code": session.subject.code,
            "subject_name": session.subject.name,
            "canonical_btech_year": session.subject.btech_year,
            "is_c_programming": session.subject.is_c_programming,
            "section_name": session.section.section_name,
            "day_of_week": session.time_slot.day_of_week.value,
            "slot_index": session.time_slot.slot_index,
            "time_slot_id": str(session.time_slot_id),
            "laboratory_room": session.laboratory.room_number,
            "faculty_name": session.faculty.full_name,
            "is_active": session.is_active,
        }

        if not session.is_active:
            return OverrideValidationResponse(
                valid=False,
                conflict_category=ConflictCategory.F,
                message=f"Session {session.subject.code} is inactive in the base schedule.",
                exclusion_reasons=["SESSION_INACTIVE"],
                session_details=session_details,
            )

        # 3. If proposed_student_id is None -> Valid Unassignment / Removal
        if proposed_student_id is None:
            return OverrideValidationResponse(
                valid=True,
                conflict_category=None,
                message="Valid unassignment: Session assignment will be removed and marked unassigned.",
                exclusion_reasons=[],
                session_details=session_details,
                student_details=None,
                conflicting_assignment=None,
            )

        # 4. Verify Student exists and is active
        student_stmt = (
            select(Student)
            .options(
                joinedload(Student.guide_faculty),
                joinedload(Student.user),
            )
            .where(Student.id == proposed_student_id)
        )
        student = db.execute(student_stmt).unique().scalar_one_or_none()
        if not student:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Student '{proposed_student_id}' not found."
            )

        student_details = {
            "student_id": str(student.id),
            "registration_number": student.registration_number,
            "full_name": student.full_name,
            "degree_program": student.degree_program.value,
            "is_eligible": student.is_eligible,
            "research_area": student.research_area,
            "guide_faculty_name": student.guide_faculty.full_name if student.guide_faculty else None,
        }

        if not student.is_eligible:
            return OverrideValidationResponse(
                valid=False,
                conflict_category=ConflictCategory.A,
                message=f"Student {student.full_name} ({student.registration_number}) is inactive or marked ineligible.",
                exclusion_reasons=["STUDENT_INACTIVE"],
                session_details=session_details,
                student_details=student_details,
            )

        # 5. Strict Degree & Curricular Year Scope Rules
        canonical_year = session.subject.btech_year
        is_c_prog = session.subject.is_c_programming

        if student.degree_program == DegreeProgram.MTECH:
            # M.Tech is ONLY eligible for 1st Year C Programming
            if canonical_year != 1 or not is_c_prog:
                reason = (
                    f"M.Tech students are strictly restricted to 1st-Year C Programming labs. "
                    f"Session is Year {canonical_year} ({session.subject.code}), is_c_prog={is_c_prog}."
                )
                return OverrideValidationResponse(
                    valid=False,
                    conflict_category=ConflictCategory.A,
                    message=reason,
                    exclusion_reasons=["WRONG_DEGREE_OR_YEAR"],
                    session_details=session_details,
                    student_details=student_details,
                )
        elif student.degree_program == DegreeProgram.PHD:
            # Ph.D. is ONLY eligible for 2nd, 3rd, 4th Year labs
            if canonical_year not in (2, 3, 4):
                reason = (
                    f"Ph.D. students are strictly restricted to 2nd, 3rd, and 4th-Year labs. "
                    f"Session is Year {canonical_year} ({session.subject.code})."
                )
                return OverrideValidationResponse(
                    valid=False,
                    conflict_category=ConflictCategory.A,
                    message=reason,
                    exclusion_reasons=["WRONG_DEGREE_OR_YEAR"],
                    session_details=session_details,
                    student_details=student_details,
                )
        else:
            return OverrideValidationResponse(
                valid=False,
                conflict_category=ConflictCategory.A,
                message=f"Unrecognized degree program '{student.degree_program}'.",
                exclusion_reasons=["WRONG_DEGREE"],
                session_details=session_details,
                student_details=student_details,
            )

        # 6. Exception-Based Availability
        # Missing record -> Available; Explicit False -> Unavailable; Explicit True -> Available
        avail_stmt = select(StudentAvailability).where(
            and_(
                StudentAvailability.student_id == student.id,
                StudentAvailability.time_slot_id == session.time_slot_id,
            )
        )
        avail_record = db.execute(avail_stmt).scalar_one_or_none()
        if avail_record is not None and not avail_record.is_available:
            avail_msg = (
                f"Student {student.full_name} is explicitly marked unavailable for "
                f"{session.time_slot.day_of_week.value} Slot {session.time_slot.slot_index}"
                f"{': ' + avail_record.reason if avail_record.reason else ''}."
            )
            return OverrideValidationResponse(
                valid=False,
                conflict_category=ConflictCategory.B,
                message=avail_msg,
                exclusion_reasons=["STUDENT_UNAVAILABLE"],
                session_details=session_details,
                student_details=student_details,
            )

        # 7. Time-Slot Overlap Hard Constraint within this Timetable Version
        # Replacement student must not already be assigned to another session in this version at the same (day_of_week, slot_index)
        overlap_stmt = (
            select(TimetableAssignment)
            .join(TimetableAssignment.session)
            .join(BTechLabSession.time_slot)
            .options(
                joinedload(TimetableAssignment.session).joinedload(BTechLabSession.subject),
                joinedload(TimetableAssignment.session).joinedload(BTechLabSession.section),
                joinedload(TimetableAssignment.session).joinedload(BTechLabSession.time_slot),
            )
            .where(
                and_(
                    TimetableAssignment.version_id == version_id,
                    TimetableAssignment.student_id == student.id,
                    TimetableAssignment.session_id != session.id,  # Exclude current session being modified
                    TimeSlot.day_of_week == session.time_slot.day_of_week,
                    TimeSlot.slot_index == session.time_slot.slot_index,
                )
            )
        )
        conflicting_assignment = db.execute(overlap_stmt).unique().scalar_one_or_none()
        if conflicting_assignment:
            conflict_info = {
                "assignment_id": str(conflicting_assignment.id),
                "session_id": str(conflicting_assignment.session_id),
                "subject_code": conflicting_assignment.session.subject.code,
                "subject_name": conflicting_assignment.session.subject.name,
                "section_name": conflicting_assignment.session.section.section_name,
                "day_of_week": conflicting_assignment.session.time_slot.day_of_week.value,
                "slot_index": conflicting_assignment.session.time_slot.slot_index,
            }
            overlap_msg = (
                f"Student {student.full_name} has an overlapping assignment with session "
                f"{conflicting_assignment.session.subject.code} ({conflicting_assignment.session.section.section_name}) "
                f"at {session.time_slot.day_of_week.value} Slot {session.time_slot.slot_index} in this timetable version."
            )
            return OverrideValidationResponse(
                valid=False,
                conflict_category=ConflictCategory.C,
                message=overlap_msg,
                exclusion_reasons=["TIME_SLOT_OVERLAP"],
                session_details=session_details,
                student_details=student_details,
                conflicting_assignment=conflict_info,
            )

        # 8. All Hard Constraints Satisfied
        return OverrideValidationResponse(
            valid=True,
            conflict_category=None,
            message="All hard constraints satisfied: Candidate is eligible, available, and non-overlapping.",
            exclusion_reasons=[],
            session_details=session_details,
            student_details=student_details,
            conflicting_assignment=None,
        )

    @classmethod
    def apply_override(
        cls,
        db: Session,
        version_id: uuid.UUID,
        session_id: uuid.UUID,
        proposed_student_id: Optional[uuid.UUID],
        reason: Optional[str],
        actor_id: Optional[uuid.UUID],
        custom_revision_tag: Optional[str] = None,
    ) -> ApplyOverrideResponse:
        """
        Applies manual override or removal non-destructively:
        1. Validates all hard constraints. If invalid, raises 400 Bad Request.
        2. Clones the source TimetableVersion into a new revision version.
        3. Clones all assignments, updating the overridden session (sets is_manual_override=True).
        4. Clones all conflicts, removing resolved ones or adding conflict on unassignment.
        5. Recalculates total, assigned, and unassigned session counts.
        6. Records comprehensive AuditLog entry with secret redaction.
        7. Commits the transaction atomically.
        """
        # Validate first
        validation = cls.validate_override(
            db=db,
            version_id=version_id,
            session_id=session_id,
            proposed_student_id=proposed_student_id,
        )
        if not validation.valid:
            if "STALE_TIMETABLE_VERSION" in validation.exclusion_reasons:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="The timetable version is stale; a newer revision already exists. Refresh and use the latest revision."
                )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Manual adjustment hard constraint violation: {validation.message}"
            )

        # Dialect-aware row-level lock where supported
        dialect_name = db.bind.dialect.name if db.bind else ""
        if dialect_name != "sqlite":
            stmt = (
                select(TimetableVersion)
                .where(TimetableVersion.id == version_id)
                .with_for_update()
            )
            source_version = db.execute(stmt).scalar_one_or_none()
        else:
            source_version = db.get(TimetableVersion, version_id)

        if not source_version:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Timetable version '{version_id}' not found."
            )

        # Stale-version concurrency guard: Re-verify under lock before persistence
        is_head, latest_tag = cls.is_latest_revision_head(db, source_version)
        if not is_head:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="The timetable version is stale; a newer revision already exists. Refresh and use the latest revision."
            )

        # Determine new version tag
        if custom_revision_tag:
            clean_tag = custom_revision_tag.strip()
            existing_check = db.execute(
                select(TimetableVersion).where(TimetableVersion.version_tag == clean_tag)
            ).scalar_one_or_none()
            if existing_check:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Timetable version tag '{clean_tag}' already exists."
                )
            new_version_tag = clean_tag
        else:
            new_version_tag = cls._generate_next_revision_tag(db, source_version.version_tag)

        # The revised version adopts the active operational status of the source version
        # (OPTIMIZED or PUBLISHED), making it immediately current and visible to the student portal
        target_status = source_version.status
        if target_status not in (TimetableStatus.OPTIMIZED, TimetableStatus.PUBLISHED):
            target_status = TimetableStatus.OPTIMIZED

        # Create new TimetableVersion
        new_version_id = uuid.uuid4()
        new_version = TimetableVersion(
            id=new_version_id,
            version_tag=new_version_tag,
            status=target_status,
            total_sessions=source_version.total_sessions,
            assigned_sessions=0,
            unassigned_sessions=0,
            objective_score=source_version.objective_score,
            execution_time_ms=source_version.execution_time_ms or 0,
            created_at=datetime.now(timezone.utc),
            published_at=datetime.now(timezone.utc) if target_status == TimetableStatus.PUBLISHED else None,
        )
        db.add(new_version)

        # Transition the superseded source version to ARCHIVED so it is preserved for history
        # and cleanly excluded from current timetable resolution
        source_version.status = TimetableStatus.ARCHIVED

        # Load all existing assignments of source version
        source_assignments = db.execute(
            select(TimetableAssignment).where(TimetableAssignment.version_id == version_id)
        ).scalars().all()

        target_found_in_source = False
        previous_student_id = None

        target_stud = db.get(Student, proposed_student_id) if proposed_student_id else None
        target_sess = db.get(BTechLabSession, session_id) if session_id else None

        for a in source_assignments:
            if a.session_id == session_id:
                target_found_in_source = True
                previous_student_id = a.student_id
                if proposed_student_id is not None:
                    # Replace student and mark manual override
                    new_a = TimetableAssignment(
                        id=uuid.uuid4(),
                        version_id=new_version_id,
                        session_id=session_id,
                        student_id=proposed_student_id,
                        is_manual_override=True,
                        score_contribution=None,
                        student_reg_no=target_stud.registration_number if target_stud else a.student_reg_no,
                        student_name=target_stud.full_name if target_stud else a.student_name,
                        degree_program=target_stud.degree_program.value if target_stud and hasattr(target_stud.degree_program, 'value') else a.degree_program,
                        subject_code=a.subject_code or (target_sess.subject_code if target_sess else None),
                        subject_name=a.subject_name or (target_sess.subject_name if target_sess else None),
                        day_of_week=a.day_of_week or (target_sess.day_of_week if target_sess else None),
                        slot_index=a.slot_index or (target_sess.slot_index if target_sess else None),
                        time_range=a.time_range or (target_sess.time_range if target_sess else None),
                        laboratory_room=a.laboratory_room or (target_sess.laboratory_room if target_sess else None),
                        faculty_name=a.faculty_name or (target_sess.faculty_name if target_sess else None),
                        section_name=a.section_name or (target_sess.section_name if target_sess else None),
                        btech_year=a.btech_year or (target_sess.btech_year if target_sess else None),
                        created_at=datetime.now(timezone.utc),
                    )
                    db.add(new_a)
                # Else: proposed_student_id is None -> omit assignment to unassign
            else:
                # Copy existing assignment untouched
                new_a = TimetableAssignment(
                    id=uuid.uuid4(),
                    version_id=new_version_id,
                    session_id=a.session_id,
                    student_id=a.student_id,
                    is_manual_override=a.is_manual_override,
                    score_contribution=a.score_contribution,
                    student_reg_no=a.student_reg_no,
                    student_name=a.student_name,
                    degree_program=a.degree_program,
                    subject_code=a.subject_code,
                    subject_name=a.subject_name,
                    day_of_week=a.day_of_week,
                    slot_index=a.slot_index,
                    time_range=a.time_range,
                    laboratory_room=a.laboratory_room,
                    faculty_name=a.faculty_name,
                    section_name=a.section_name,
                    btech_year=a.btech_year,
                    created_at=datetime.now(timezone.utc),
                )
                db.add(new_a)

        # If target session was previously unassigned in source version and now has a student
        if not target_found_in_source and proposed_student_id is not None:
            new_a = TimetableAssignment(
                id=uuid.uuid4(),
                version_id=new_version_id,
                session_id=session_id,
                student_id=proposed_student_id,
                is_manual_override=True,
                score_contribution=None,
                student_reg_no=target_stud.registration_number if target_stud else None,
                student_name=target_stud.full_name if target_stud else None,
                degree_program=target_stud.degree_program.value if target_stud and hasattr(target_stud.degree_program, 'value') else None,
                subject_code=target_sess.subject_code if target_sess else None,
                subject_name=target_sess.subject_name if target_sess else None,
                day_of_week=target_sess.day_of_week if target_sess else None,
                slot_index=target_sess.slot_index if target_sess else None,
                time_range=target_sess.time_range if target_sess else None,
                laboratory_room=target_sess.laboratory_room if target_sess else None,
                faculty_name=target_sess.faculty_name if target_sess else None,
                section_name=target_sess.section_name if target_sess else None,
                btech_year=target_sess.btech_year if target_sess else None,
                created_at=datetime.now(timezone.utc),
            )
            db.add(new_a)

        # Handle conflicts
        source_conflicts = db.execute(
            select(TimetableConflict).where(TimetableConflict.version_id == version_id)
        ).scalars().all()

        for c in source_conflicts:
            if c.session_id == session_id:
                if proposed_student_id is not None:
                    # Conflict resolved by manual assignment; do not copy
                    pass
                else:
                    # Still unassigned; copy conflict
                    new_c = TimetableConflict(
                        id=uuid.uuid4(),
                        version_id=new_version_id,
                        session_id=c.session_id,
                        conflict_category=c.conflict_category,
                        diagnostic_message=c.diagnostic_message,
                        evaluated_candidate_details=c.evaluated_candidate_details,
                        created_at=datetime.now(timezone.utc),
                    )
                    db.add(new_c)
            else:
                new_c = TimetableConflict(
                    id=uuid.uuid4(),
                    version_id=new_version_id,
                    session_id=c.session_id,
                    conflict_category=c.conflict_category,
                    diagnostic_message=c.diagnostic_message,
                    evaluated_candidate_details=c.evaluated_candidate_details,
                    created_at=datetime.now(timezone.utc),
                )
                db.add(new_c)

        # If proposed_student_id is None and session was assigned, add diagnostic conflict
        if proposed_student_id is None and target_found_in_source:
            conflict_msg = (
                f"Manual adjustment: TA removed by administrative override. "
                f"Reason: {reason or 'Administrative override unassigned TA'}"
            )
            new_c = TimetableConflict(
                id=uuid.uuid4(),
                version_id=new_version_id,
                session_id=session_id,
                conflict_category=ConflictCategory.E,
                diagnostic_message=conflict_msg,
                evaluated_candidate_details=None,
                created_at=datetime.now(timezone.utc),
            )
            db.add(new_c)

        db.flush()

        # Recalculate totals
        assigned_count = db.execute(
            select(func.count(TimetableAssignment.id)).where(
                TimetableAssignment.version_id == new_version_id
            )
        ).scalar_one()

        new_version.assigned_sessions = assigned_count
        new_version.unassigned_sessions = max(0, new_version.total_sessions - assigned_count)

        # Record AuditLog
        action_name = "MANUAL_TIMETABLE_OVERRIDE" if proposed_student_id else "MANUAL_TIMETABLE_REMOVAL"
        changes_payload = {
            "source_version_id": str(source_version.id),
            "source_version_tag": source_version.version_tag,
            "new_version_id": str(new_version.id),
            "new_version_tag": new_version.version_tag,
            "session_id": str(session_id),
            "previous_student_id": str(previous_student_id) if previous_student_id else None,
            "new_student_id": str(proposed_student_id) if proposed_student_id else None,
            "reason": reason or "",
            "is_manual_override": True,
        }

        AuditService.log(
            db=db,
            actor_id=actor_id,
            actor_role="ADMIN",
            action=action_name,
            entity_name="timetable_versions",
            entity_id=new_version.id,
            changes=changes_payload,
            commit=False,
        )

        db.commit()
        db.refresh(new_version)

        action_desc = "reassigned" if proposed_student_id else "unassigned"
        return ApplyOverrideResponse(
            success=True,
            new_version_id=new_version.id,
            new_version_tag=new_version.version_tag,
            source_version_id=source_version.id,
            session_id=session_id,
            student_id=proposed_student_id,
            is_manual_override=True,
            message=f"Session {action_desc} successfully in revised version '{new_version.version_tag}'.",
            total_sessions=new_version.total_sessions,
            assigned_sessions=new_version.assigned_sessions,
            unassigned_sessions=new_version.unassigned_sessions,
        )

    @classmethod
    def get_session_candidates_for_override(
        cls,
        db: Session,
        version_id: uuid.UUID,
        session_id: uuid.UUID,
    ) -> SessionCandidateListResponse:
        """
        Retrieves all candidate students for a session in the context of a timetable version,
        evaluating eligibility, exception-based availability, and time-slot overlap.
        """
        # Verify Version
        version = db.get(TimetableVersion, version_id)
        if not version:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Timetable version '{version_id}' not found."
            )

        # Verify Session
        session_stmt = (
            select(BTechLabSession)
            .options(
                joinedload(BTechLabSession.subject),
                joinedload(BTechLabSession.time_slot),
                joinedload(BTechLabSession.faculty),
            )
            .where(BTechLabSession.id == session_id)
        )
        session = db.execute(session_stmt).unique().scalar_one_or_none()
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session '{session_id}' not found."
            )

        # Find currently assigned student in this version (if any)
        curr_assignment_stmt = (
            select(TimetableAssignment)
            .options(joinedload(TimetableAssignment.student))
            .where(
                and_(
                    TimetableAssignment.version_id == version_id,
                    TimetableAssignment.session_id == session_id,
                )
            )
        )
        curr_assignment = db.execute(curr_assignment_stmt).unique().scalar_one_or_none()
        curr_student_id = curr_assignment.student_id if curr_assignment else None
        curr_student_name = curr_assignment.student.full_name if curr_assignment and curr_assignment.student else None

        # Fetch faculty research areas for domain match hint
        faculty_stmt = select(FacultyResearchArea.research_area).where(
            FacultyResearchArea.faculty_id == session.faculty_id
        )
        fac_areas = set(db.execute(faculty_stmt).scalars().all())

        # Fetch all assignments in this version for this time slot (to identify overlap)
        overlap_stmt = (
            select(TimetableAssignment.student_id, Subject.code)
            .join(TimetableAssignment.session)
            .join(BTechLabSession.subject)
            .where(
                and_(
                    TimetableAssignment.version_id == version_id,
                    TimetableAssignment.session_id != session_id,
                    BTechLabSession.time_slot_id == session.time_slot_id,
                )
            )
        )
        overlap_rows = db.execute(overlap_stmt).all()
        slot_assigned_students = {row[0]: row[1] for row in overlap_rows}

        # Fetch all availability exceptions for this time slot
        avail_stmt = select(StudentAvailability).where(
            StudentAvailability.time_slot_id == session.time_slot_id
        )
        avail_rows = db.execute(avail_stmt).scalars().all()
        avail_map = {a.student_id: a.is_available for a in avail_rows}

        # Fetch all active students
        students = db.execute(
            select(Student).where(Student.is_eligible == True)
        ).scalars().all()

        canonical_year = session.subject.btech_year
        is_c_prog = session.subject.is_c_programming

        candidates: List[CandidateOption] = []
        for s in students:
            exclusion_reasons: List[str] = []

            # 1. Degree & Year eligibility
            is_deg_eligible = False
            if s.degree_program == DegreeProgram.MTECH:
                if canonical_year == 1 and is_c_prog:
                    is_deg_eligible = True
                else:
                    exclusion_reasons.append("M.Tech restricted to 1st-Yr C Programming")
            elif s.degree_program == DegreeProgram.PHD:
                if canonical_year in (2, 3, 4):
                    is_deg_eligible = True
                else:
                    exclusion_reasons.append("Ph.D. restricted to 2nd-4th Yr labs")
            else:
                exclusion_reasons.append("Ineligible degree program")

            # 2. Availability (Exception-based)
            is_avail = avail_map.get(s.id, True)
            if not is_avail:
                exclusion_reasons.append("Explicitly unavailable at this time slot")

            # 3. Overlap
            has_overlap = s.id in slot_assigned_students
            overlap_session_code = slot_assigned_students.get(s.id)
            if has_overlap:
                exclusion_reasons.append(f"Overlapping assignment ({overlap_session_code})")

            # Can assign
            can_assign = is_deg_eligible and is_avail and not has_overlap

            # Metadata hints
            guide_matched = s.guide_faculty_id == session.faculty_id
            domain_matched = False
            if s.research_area and fac_areas:
                s_area = s.research_area.strip().lower()
                for fa in fac_areas:
                    fa_norm = fa.strip().lower()
                    if (s_area in fa_norm) or (fa_norm in s_area):
                        domain_matched = True
                        break

            candidates.append(
                CandidateOption(
                    student_id=s.id,
                    registration_number=s.registration_number,
                    full_name=s.full_name,
                    degree_program=s.degree_program,
                    research_area=s.research_area,
                    is_eligible=is_deg_eligible,
                    is_available=is_avail,
                    has_overlap=has_overlap,
                    overlap_session_info=f"Assigned to {overlap_session_code}" if has_overlap else None,
                    can_assign=can_assign,
                    guide_matched=guide_matched,
                    domain_matched=domain_matched,
                    exclusion_reasons=exclusion_reasons,
                )
            )

        # Sort: can_assign first, then guide match, domain match, then name
        candidates.sort(
            key=lambda c: (
                not c.can_assign,
                not c.guide_matched,
                not c.domain_matched,
                c.full_name
            )
        )

        return SessionCandidateListResponse(
            session_id=session.id,
            subject_code=session.subject.code,
            subject_name=session.subject.name,
            day_of_week=session.time_slot.day_of_week,
            slot_index=session.time_slot.slot_index,
            canonical_btech_year=canonical_year,
            current_assigned_student_id=curr_student_id,
            current_assigned_student_name=curr_student_name,
            candidates=candidates,
        )
