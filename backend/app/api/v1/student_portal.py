import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, delete
from sqlalchemy.orm import Session, joinedload

from backend.app.api.deps import get_sync_db, require_student
from backend.app.models.academic import TimeSlot, Subject
from backend.app.models.user import User
from backend.app.models.student import Student
from backend.app.models.preference import (
    StudentAvailability, StudentPreference, StudentLabExperience
)
from backend.app.models.timetable import (
    TimetableAssignment, TimetableVersion, TimetableStatus
)
from backend.app.models.session import BTechLabSession
from backend.app.schemas.auth import StudentProfileResponse
from backend.app.schemas.management import (
    StudentAvailabilityRequest,
    StudentAvailabilityResponse,
    StudentPreferenceRequest,
    StudentPreferenceResponse,
    StudentExperienceRequest,
    StudentExperienceResponse,
    TimeSlotResponse,
    SubjectResponse,
)
from backend.app.schemas.scheduling import SchedulingAssignmentResult
from backend.app.services.audit_service import AuditService

router = APIRouter(prefix="/students/me", tags=["Student Portal (Self-Service)"])


@router.get("", response_model=StudentProfileResponse)
def get_own_profile(
    auth: tuple = Depends(require_student),
    db: Session = Depends(get_sync_db),
):
    """Retrieves the authenticated student's profile. Strictly isolated by auth token."""
    user, student = auth
    stmt = (
        select(Student)
        .options(
            joinedload(Student.user),
            joinedload(Student.department),
            joinedload(Student.guide_faculty),
        )
        .where(Student.id == student.id)
    )
    st = db.execute(stmt).scalar_one()

    return StudentProfileResponse(
        student_id=st.id,
        user_id=st.user_id,
        email=st.user.email,
        registration_number=st.registration_number,
        full_name=st.full_name,
        department_code=st.department.code,
        degree_program=st.degree_program,
        enrollment_year=st.enrollment_year,
        guide_faculty_id=st.guide_faculty_id,
        guide_faculty_name=st.guide_faculty.full_name if st.guide_faculty else None,
        research_area=st.research_area,
        is_eligible=st.is_eligible,
        created_at=st.created_at,
    )


@router.get("/timetable", response_model=List[SchedulingAssignmentResult])
def get_own_timetable(
    version_id: Optional[uuid.UUID] = None,
    auth: tuple = Depends(require_student),
    db: Session = Depends(get_sync_db),
):
    """
    Retrieves the authenticated student's assigned lab sessions.
    If version_id is omitted, defaults to the latest OPTIMIZED or PUBLISHED version.
    Strictly isolated: student identity is derived from token.
    """
    user, student = auth

    # Determine target timetable version
    if not version_id:
        v_stmt = (
            select(TimetableVersion)
            .where(TimetableVersion.status.in_([TimetableStatus.OPTIMIZED, TimetableStatus.PUBLISHED]))
            .order_by(TimetableVersion.created_at.desc())
        )
        target_version = db.execute(v_stmt).scalars().first()
        if not target_version:
            return []
        target_version_id = target_version.id
    else:
        target_version_id = version_id

    stmt = (
        select(TimetableAssignment)
        .options(
            joinedload(TimetableAssignment.session).joinedload(BTechLabSession.subject),
            joinedload(TimetableAssignment.session).joinedload(BTechLabSession.laboratory),
            joinedload(TimetableAssignment.session).joinedload(BTechLabSession.faculty),
            joinedload(TimetableAssignment.session).joinedload(BTechLabSession.time_slot),
            joinedload(TimetableAssignment.student),
        )
        .where(
            TimetableAssignment.version_id == target_version_id,
            TimetableAssignment.student_id == student.id,
        )
    )
    assignments = db.execute(stmt).scalars().all()

    return [
        SchedulingAssignmentResult(
            assignment_id=a.id,
            session_id=a.session_id,
            student_id=a.student_id,
            student_reg_no=a.student.registration_number,
            student_name=a.student.full_name,
            degree_program=a.student.degree_program,
            subject_code=a.session.subject.code,
            subject_name=a.session.subject.name,
            day_of_week=a.session.time_slot.day_of_week,
            slot_index=a.session.time_slot.slot_index,
            laboratory_room=a.session.laboratory.room_number,
            faculty_name=a.session.faculty.full_name,
            is_manual_override=a.is_manual_override,
            score_contribution=a.score_contribution,
        )
        for a in assignments
    ]


@router.get("/assignments", response_model=List[SchedulingAssignmentResult])
def get_own_assignments(
    auth: tuple = Depends(require_student),
    db: Session = Depends(get_sync_db),
):
    """Retrieves all active assignments for the authenticated student across all active versions."""
    return get_own_timetable(version_id=None, auth=auth, db=db)


@router.get("/availability", response_model=List[StudentAvailabilityResponse])
def get_own_availability(
    auth: tuple = Depends(require_student),
    db: Session = Depends(get_sync_db),
):
    """Retrieves declared availability exceptions for the authenticated student."""
    user, student = auth
    stmt = (
        select(StudentAvailability)
        .options(joinedload(StudentAvailability.time_slot))
        .where(StudentAvailability.student_id == student.id)
    )
    records = db.execute(stmt).scalars().all()
    return [
        StudentAvailabilityResponse(
            id=r.id,
            student_id=r.student_id,
            time_slot_id=r.time_slot_id,
            day_of_week=r.time_slot.day_of_week,
            slot_index=r.time_slot.slot_index,
            is_available=r.is_available,
            reason=r.reason,
        )
        for r in records
    ]


@router.post("/availability", response_model=StudentAvailabilityResponse)
def declare_own_availability(
    payload: StudentAvailabilityRequest,
    auth: tuple = Depends(require_student),
    db: Session = Depends(get_sync_db),
):
    """Declares or updates an availability exception for a specific time slot."""
    user, student = auth
    stmt = select(StudentAvailability).where(
        StudentAvailability.student_id == student.id,
        StudentAvailability.time_slot_id == payload.time_slot_id,
    )
    existing = db.execute(stmt).scalar_one_or_none()

    slot = db.get(TimeSlot, payload.time_slot_id)
    day_str = slot.day_of_week.value if slot else None
    slot_idx = slot.slot_index if slot else None

    if existing:
        existing.is_available = payload.is_available
        existing.reason = payload.reason
        existing.student_reg_no = student.registration_number
        existing.student_name = student.full_name
        existing.day_of_week = day_str
        existing.slot_index = slot_idx
        record = existing
    else:
        record = StudentAvailability(
            id=uuid.uuid4(),
            student_id=student.id,
            time_slot_id=payload.time_slot_id,
            is_available=payload.is_available,
            reason=payload.reason,
            student_reg_no=student.registration_number,
            student_name=student.full_name,
            day_of_week=day_str,
            slot_index=slot_idx,
        )
        db.add(record)

    db.commit()
    db.refresh(record)

    AuditService.log(
        db=db,
        actor_id=user.id,
        actor_role="STUDENT",
        action="STUDENT_AVAILABILITY_DECLARED",
        entity_name="student_availability",
        entity_id=record.id,
        changes={"time_slot_id": str(payload.time_slot_id), "is_available": payload.is_available}
    )

    stmt_full = (
        select(StudentAvailability)
        .options(joinedload(StudentAvailability.time_slot))
        .where(StudentAvailability.id == record.id)
    )
    record_full = db.execute(stmt_full).scalar_one()

    return StudentAvailabilityResponse(
        id=record_full.id,
        student_id=record_full.student_id,
        time_slot_id=record_full.time_slot_id,
        day_of_week=record_full.time_slot.day_of_week,
        slot_index=record_full.time_slot.slot_index,
        is_available=record_full.is_available,
        reason=record_full.reason,
    )


@router.delete("/availability/{time_slot_id}")
def delete_own_availability(
    time_slot_id: uuid.UUID,
    auth: tuple = Depends(require_student),
    db: Session = Depends(get_sync_db),
):
    """Removes an availability exception, restoring default available semantics."""
    user, student = auth
    stmt = select(StudentAvailability).where(
        StudentAvailability.student_id == student.id,
        StudentAvailability.time_slot_id == time_slot_id,
    )
    record = db.execute(stmt).scalar_one_or_none()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Availability exception not found.")

    db.delete(record)
    db.commit()

    AuditService.log(
        db=db,
        actor_id=user.id,
        actor_role="STUDENT",
        action="STUDENT_AVAILABILITY_DELETED",
        entity_name="student_availability",
        entity_id=time_slot_id,
    )
    return {"message": "Availability exception removed. Default available status restored."}


@router.get("/preferences", response_model=List[StudentPreferenceResponse])
def get_own_preferences(
    auth: tuple = Depends(require_student),
    db: Session = Depends(get_sync_db),
):
    """Retrieves ranked subject preferences for the authenticated student."""
    user, student = auth
    stmt = (
        select(StudentPreference)
        .options(joinedload(StudentPreference.subject))
        .where(StudentPreference.student_id == student.id)
        .order_by(StudentPreference.preference_rank.asc())
    )
    prefs = db.execute(stmt).scalars().all()
    return [
        StudentPreferenceResponse(
            id=p.id,
            student_id=p.student_id,
            subject_id=p.subject_id,
            subject_code=p.subject.code if p.subject else (p.subject_code or ""),
            subject_name=p.subject.name if p.subject else (p.subject_name or ""),
            preference_rank=p.preference_rank,
            student_reg_no=student.registration_number,
            student_name=student.full_name,
            years_handled=p.years_handled or 1,
        )
        for p in prefs
    ]


@router.post("/preferences", response_model=StudentPreferenceResponse)
def set_own_preference(
    payload: StudentPreferenceRequest,
    auth: tuple = Depends(require_student),
    db: Session = Depends(get_sync_db),
):
    """Sets or updates a ranked preference for a lab subject."""
    user, student = auth
    subj = db.get(Subject, payload.subject_id)
    subject_code = subj.code if subj else None
    subject_name = subj.name if subj else None

    # Check if there is an existing experience record to preserve years_handled
    exp_stmt = select(StudentLabExperience).where(
        StudentLabExperience.student_id == student.id,
        StudentLabExperience.subject_id == payload.subject_id,
    )
    exp_rec = db.execute(exp_stmt).scalar_one_or_none()
    years = payload.years_handled if payload.years_handled is not None else (exp_rec.years_handled if exp_rec else 1)

    stmt = select(StudentPreference).where(
        StudentPreference.student_id == student.id,
        StudentPreference.subject_id == payload.subject_id,
    )
    existing = db.execute(stmt).scalar_one_or_none()

    if existing:
        existing.preference_rank = payload.preference_rank
        existing.student_reg_no = student.registration_number
        existing.student_name = student.full_name
        existing.subject_code = subject_code
        existing.subject_name = subject_name
        if years is not None:
            existing.years_handled = years
        record = existing
    else:
        record = StudentPreference(
            id=uuid.uuid4(),
            student_id=student.id,
            subject_id=payload.subject_id,
            preference_rank=payload.preference_rank,
            student_reg_no=student.registration_number,
            student_name=student.full_name,
            subject_code=subject_code,
            subject_name=subject_name,
            years_handled=years,
        )
        db.add(record)

    db.commit()
    db.refresh(record)

    stmt_full = (
        select(StudentPreference)
        .options(joinedload(StudentPreference.subject))
        .where(StudentPreference.id == record.id)
    )
    full_p = db.execute(stmt_full).scalar_one()

    return StudentPreferenceResponse(
        id=full_p.id,
        student_id=full_p.student_id,
        subject_id=full_p.subject_id,
        subject_code=full_p.subject.code if full_p.subject else (full_p.subject_code or ""),
        subject_name=full_p.subject.name if full_p.subject else (full_p.subject_name or ""),
        preference_rank=full_p.preference_rank,
        student_reg_no=student.registration_number,
        student_name=student.full_name,
        years_handled=full_p.years_handled or 1,
    )


@router.get("/experience", response_model=List[StudentExperienceResponse])
def get_own_experience(
    auth: tuple = Depends(require_student),
    db: Session = Depends(get_sync_db),
):
    """Retrieves previous lab experience records for the authenticated student."""
    user, student = auth
    stmt = (
        select(StudentLabExperience)
        .options(joinedload(StudentLabExperience.subject))
        .where(StudentLabExperience.student_id == student.id)
    )
    records = db.execute(stmt).scalars().all()
    return [
        StudentExperienceResponse(
            id=e.id,
            student_id=e.student_id,
            subject_id=e.subject_id,
            subject_code=e.subject.code if e.subject else (e.subject_code or ""),
            subject_name=e.subject.name if e.subject else (e.subject_name or ""),
            years_handled=e.years_handled,
            student_reg_no=student.registration_number,
            student_name=student.full_name,
        )
        for e in records
    ]


@router.post("/experience", response_model=StudentExperienceResponse)
def declare_own_experience(
    payload: StudentExperienceRequest,
    auth: tuple = Depends(require_student),
    db: Session = Depends(get_sync_db),
):
    """Declares or updates previous lab experience for a subject."""
    user, student = auth
    subj = db.get(Subject, payload.subject_id)
    subject_code = subj.code if subj else None
    subject_name = subj.name if subj else None

    stmt = select(StudentLabExperience).where(
        StudentLabExperience.student_id == student.id,
        StudentLabExperience.subject_id == payload.subject_id,
    )
    existing = db.execute(stmt).scalar_one_or_none()

    if existing:
        existing.years_handled = payload.years_handled
        existing.student_reg_no = student.registration_number
        existing.student_name = student.full_name
        existing.subject_code = subject_code
        existing.subject_name = subject_name
        record = existing
    else:
        record = StudentLabExperience(
            id=uuid.uuid4(),
            student_id=student.id,
            subject_id=payload.subject_id,
            years_handled=payload.years_handled,
            student_reg_no=student.registration_number,
            student_name=student.full_name,
            subject_code=subject_code,
            subject_name=subject_name,
        )
        db.add(record)

    # Sync years_handled to StudentPreference if one exists
    pref_stmt = select(StudentPreference).where(
        StudentPreference.student_id == student.id,
        StudentPreference.subject_id == payload.subject_id,
    )
    pref_rec = db.execute(pref_stmt).scalar_one_or_none()
    if pref_rec:
        pref_rec.years_handled = payload.years_handled
        pref_rec.student_reg_no = student.registration_number
        pref_rec.student_name = student.full_name
        pref_rec.subject_code = subject_code
        pref_rec.subject_name = subject_name

    db.commit()
    db.refresh(record)

    stmt_full = (
        select(StudentLabExperience)
        .options(joinedload(StudentLabExperience.subject))
        .where(StudentLabExperience.id == record.id)
    )
    full_e = db.execute(stmt_full).scalar_one()

    return StudentExperienceResponse(
        id=full_e.id,
        student_id=full_e.student_id,
        subject_id=full_e.subject_id,
        subject_code=full_e.subject.code if full_e.subject else (full_e.subject_code or ""),
        subject_name=full_e.subject.name if full_e.subject else (full_e.subject_name or ""),
        years_handled=full_e.years_handled,
        student_reg_no=student.registration_number,
        student_name=student.full_name,
    )


@router.delete("/preferences/{subject_id}")
def delete_own_preference(
    subject_id: uuid.UUID,
    auth: tuple = Depends(require_student),
    db: Session = Depends(get_sync_db),
):
    """Removes a previously declared subject preference."""
    user, student = auth
    stmt = select(StudentPreference).where(
        StudentPreference.student_id == student.id,
        StudentPreference.subject_id == subject_id,
    )
    pref = db.execute(stmt).scalar_one_or_none()
    if not pref:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Preference record not found.")
    db.delete(pref)
    db.commit()
    return {"message": "Preference removed successfully."}


@router.delete("/experience/{subject_id}")
def delete_own_experience(
    subject_id: uuid.UUID,
    auth: tuple = Depends(require_student),
    db: Session = Depends(get_sync_db),
):
    """Removes a previously declared lab experience record."""
    user, student = auth
    stmt = select(StudentLabExperience).where(
        StudentLabExperience.student_id == student.id,
        StudentLabExperience.subject_id == subject_id,
    )
    exp = db.execute(stmt).scalar_one_or_none()
    if not exp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Experience record not found.")
    db.delete(exp)
    db.commit()
    return {"message": "Experience record removed successfully."}


@router.get("/time-slots", response_model=List[TimeSlotResponse])
def get_student_time_slots(
    auth: tuple = Depends(require_student),
    db: Session = Depends(get_sync_db),
):
    """Retrieves all standard academic weekly time slots for student reference."""
    stmt = select(TimeSlot).order_by(TimeSlot.day_of_week.asc(), TimeSlot.slot_index.asc())
    return db.execute(stmt).scalars().all()


@router.get("/subjects", response_model=List[SubjectResponse])
def get_student_subjects(
    auth: tuple = Depends(require_student),
    db: Session = Depends(get_sync_db),
):
    """Retrieves all active laboratory subjects for preference ranking and experience history."""
    stmt = select(Subject).options(joinedload(Subject.department)).order_by(Subject.code.asc())
    subjects = db.execute(stmt).scalars().all()
    return [
        SubjectResponse(
            id=s.id,
            code=s.code,
            name=s.name,
            department_id=s.department_id,
            department_code=s.department.code if s.department else "",
            btech_year=s.btech_year,
            is_c_programming=s.is_c_programming,
            is_active=True,
        )
        for s in subjects
    ]

