import io
import uuid
from typing import List, Optional, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from sqlalchemy import select, func
from sqlalchemy.orm import Session, joinedload

from backend.app.api.deps import get_sync_db, require_admin, get_current_user
from backend.app.core.config import CurricularYearPolicy
from backend.app.core.security import hash_password
from backend.app.models.user import User, UserRole
from backend.app.models.academic import (
    Department, Faculty, FacultyResearchArea, Subject, Laboratory,
    BTechSection, TimeSlot
)
from backend.app.models.student import Student, DegreeProgram
from backend.app.models.preference import StudentPreference, StudentLabExperience
from backend.app.models.session import BTechLabSession
from backend.app.models.timetable import (
    TimetableVersion, TimetableAssignment, TimetableConflict, TimetableStatus
)
from backend.app.models.system import SystemSetting, AuditLog
from backend.app.schemas.auth import AuditLogResponse
from backend.app.schemas.management import (
    DepartmentCreateRequest, DepartmentUpdateRequest, DepartmentResponse,
    SubjectCreateRequest, SubjectUpdateRequest, SubjectResponse,
    LaboratoryCreateRequest, LaboratoryUpdateRequest, LaboratoryResponse,
    TimeSlotResponse,
    BTechSectionCreateRequest, BTechSectionUpdateRequest, BTechSectionResponse,
    BTechLabSessionResponse,
    FacultyCreateRequest, FacultyUpdateRequest, FacultyResponse,
    StudentCreateRequest, StudentUpdateRequest, StudentResponse,
    SystemSettingResponse, SystemSettingUpdateRequest,
)
from backend.app.schemas.scheduling import (
    SchedulingParameters, SchedulingRunResponse,
)
from backend.app.schemas.eligibility import PreflightReport
from backend.app.services.audit_service import AuditService
from backend.app.services.scheduling_service import SchedulingService
from backend.app.services.preflight_service import PreflightService

router = APIRouter(prefix="/admin", tags=["Admin Portal & Management"])


# =============================================================================
# 1. STUDENTS MANAGEMENT
# =============================================================================

@router.get("/students", response_model=List[StudentResponse])
def list_students(
    degree_program: Optional[DegreeProgram] = None,
    is_eligible: Optional[bool] = None,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Lists all students with filtering options."""
    stmt = (
        select(Student)
        .options(
            joinedload(Student.user),
            joinedload(Student.department),
            joinedload(Student.guide_faculty),
        )
        .order_by(Student.registration_number.asc())
    )
    if degree_program:
        stmt = stmt.where(Student.degree_program == degree_program)
    if is_eligible is not None:
        stmt = stmt.where(Student.is_eligible == is_eligible)

    students = db.execute(stmt).scalars().all()
    return [
        StudentResponse(
            id=s.id,
            user_id=s.user_id,
            email=s.user.email,
            registration_number=s.registration_number,
            full_name=s.full_name,
            department_id=s.department_id,
            department_code=s.department.code,
            degree_program=s.degree_program,
            enrollment_year=s.enrollment_year,
            guide_faculty_id=s.guide_faculty_id,
            guide_faculty_name=s.guide_faculty.full_name if s.guide_faculty else None,
            research_area=s.research_area,
            is_eligible=s.is_eligible,
            is_active=s.user.is_active,
            created_at=s.created_at,
        )
        for s in students
    ]


@router.post("/students", response_model=StudentResponse, status_code=status.HTTP_201_CREATED)
def create_student(
    payload: StudentCreateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Creates a new student and associated student user account with secure password hashing."""
    # Check registration number uniqueness
    existing_reg = db.execute(select(Student).where(Student.registration_number == payload.registration_number.strip().upper())).scalar_one_or_none()
    if existing_reg:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Student with this registration number already exists.")

    # Check email uniqueness
    existing_user = db.execute(select(User).where(User.email == payload.email.strip().lower())).scalar_one_or_none()
    if existing_user:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User account with this email already exists.")

    # Create User
    pwd_hash = hash_password(payload.initial_password or "Student@123")
    user = User(
        id=uuid.uuid4(),
        email=payload.email.strip().lower(),
        password_hash=pwd_hash,
        role=UserRole.STUDENT,
        is_active=True,
    )
    db.add(user)
    db.flush()

    student = Student(
        id=uuid.uuid4(),
        user_id=user.id,
        registration_number=payload.registration_number.strip().upper(),
        full_name=payload.full_name.strip(),
        department_id=payload.department_id,
        degree_program=payload.degree_program,
        enrollment_year=payload.enrollment_year,
        guide_faculty_id=payload.guide_faculty_id,
        research_area=payload.research_area,
        is_eligible=payload.is_eligible,
    )
    db.add(student)
    db.commit()

    AuditService.log(
        db=db,
        actor_id=current_user.id,
        actor_role="ADMIN",
        action="STUDENT_CREATED",
        entity_name="students",
        entity_id=student.id,
        changes={"registration_number": student.registration_number, "email": user.email}
    )

    return get_student_by_id(student_id=student.id, current_user=current_user, db=db)


@router.get("/students/{student_id}", response_model=StudentResponse)
def get_student_by_id(
    student_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Retrieves detailed information for a specific student."""
    stmt = (
        select(Student)
        .options(
            joinedload(Student.user),
            joinedload(Student.department),
            joinedload(Student.guide_faculty),
        )
        .where(Student.id == student_id)
    )
    st = db.execute(stmt).scalar_one_or_none()
    if not st:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")

    return StudentResponse(
        id=st.id,
        user_id=st.user_id,
        email=st.user.email,
        registration_number=st.registration_number,
        full_name=st.full_name,
        department_id=st.department_id,
        department_code=st.department.code,
        degree_program=st.degree_program,
        enrollment_year=st.enrollment_year,
        guide_faculty_id=st.guide_faculty_id,
        guide_faculty_name=st.guide_faculty.full_name if st.guide_faculty else None,
        research_area=st.research_area,
        is_eligible=st.is_eligible,
        is_active=st.user.is_active,
        created_at=st.created_at,
    )


@router.patch("/students/{student_id}", response_model=StudentResponse)
def update_student(
    student_id: uuid.UUID,
    payload: StudentUpdateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Updates student profile fields."""
    st = db.get(Student, student_id)
    if not st:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")

    changes = {}
    if payload.full_name is not None:
        st.full_name = payload.full_name.strip()
        changes["full_name"] = st.full_name
    if payload.department_id is not None:
        st.department_id = payload.department_id
        changes["department_id"] = str(st.department_id)
    if payload.degree_program is not None:
        st.degree_program = payload.degree_program
        changes["degree_program"] = st.degree_program.value
    if payload.enrollment_year is not None:
        st.enrollment_year = payload.enrollment_year
        changes["enrollment_year"] = st.enrollment_year
    if payload.guide_faculty_id is not None:
        st.guide_faculty_id = payload.guide_faculty_id
        changes["guide_faculty_id"] = str(st.guide_faculty_id)
    if payload.research_area is not None:
        st.research_area = payload.research_area
        changes["research_area"] = st.research_area
    if payload.is_eligible is not None:
        st.is_eligible = payload.is_eligible
        changes["is_eligible"] = st.is_eligible
    if payload.is_active is not None and st.user:
        st.user.is_active = payload.is_active
        changes["is_active"] = st.user.is_active

    db.commit()

    AuditService.log(
        db=db,
        actor_id=current_user.id,
        actor_role="ADMIN",
        action="STUDENT_UPDATED",
        entity_name="students",
        entity_id=student_id,
        changes=changes
    )
    return get_student_by_id(student_id=student_id, current_user=current_user, db=db)


@router.delete("/students/{student_id}")
def deactivate_student(
    student_id: uuid.UUID,
    hard_delete: bool = False,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """
    Deactivates or permanently deletes a student account.
    If hard_delete=True and student has no assignments, permanently removes record.
    Otherwise sets is_eligible=False on Student and is_active=False on User.
    """
    st = db.get(Student, student_id)
    if not st:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")

    from backend.app.models.timetable import TimetableAssignment
    has_assignments = db.query(TimetableAssignment).filter_by(student_id=student_id).first() is not None

    if hard_delete and not has_assignments:
        reg = st.registration_number
        user = st.user
        db.delete(st)
        if user:
            db.delete(user)
        db.commit()
        AuditService.log(
            db=db,
            actor_id=current_user.id,
            actor_role="ADMIN",
            action="STUDENT_DELETED",
            entity_name="students",
            entity_id=student_id,
        )
        return {"message": f"Student {reg} deleted permanently."}
    else:
        st.is_eligible = False
        if st.user:
            st.user.is_active = False
        db.commit()

        AuditService.log(
            db=db,
            actor_id=current_user.id,
            actor_role="ADMIN",
            action="STUDENT_DEACTIVATED",
            entity_name="students",
            entity_id=student_id,
        )
        msg = f"Student {st.registration_number} has historical timetable records; account blocked and marked inactive." if (hard_delete and has_assignments) else f"Student {st.registration_number} deactivated successfully."
        return {"message": msg}


# =============================================================================
# 2. FACULTY MANAGEMENT
# =============================================================================

@router.get("/faculty", response_model=List[FacultyResponse])
def list_faculty(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Lists all faculty members and their research areas."""
    stmt = (
        select(Faculty)
        .options(
            joinedload(Faculty.department),
            joinedload(Faculty.research_areas),
        )
        .order_by(Faculty.employee_id.asc())
    )
    faculties = db.execute(stmt).unique().scalars().all()
    faculty_emails = [f.email for f in faculties]
    user_status = {
        u.email: u.is_active
        for u in db.query(User).filter(User.email.in_(faculty_emails)).all()
    } if faculty_emails else {}

    return [
        FacultyResponse(
            id=f.id,
            employee_id=f.employee_id,
            full_name=f.full_name,
            email=f.email,
            department_id=f.department_id,
            department_code=f.department.code,
            designation=getattr(f, "designation", None),
            is_active=user_status.get(f.email, True),
            research_areas=[ra.research_area for ra in f.research_areas],
        )
        for f in faculties
    ]


@router.post("/faculty", response_model=FacultyResponse, status_code=status.HTTP_201_CREATED)
def create_faculty(
    payload: FacultyCreateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Creates a faculty member with research areas."""
    existing_emp = db.execute(select(Faculty).where(Faculty.employee_id == payload.employee_id.strip().upper())).scalar_one_or_none()
    if existing_emp:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Faculty with this employee ID already exists.")

    fac = Faculty(
        id=uuid.uuid4(),
        employee_id=payload.employee_id.strip().upper(),
        full_name=payload.full_name.strip(),
        email=payload.email.strip().lower(),
        department_id=payload.department_id,
    )
    db.add(fac)
    db.flush()

    for area in payload.research_areas:
        db.add(FacultyResearchArea(id=uuid.uuid4(), faculty_id=fac.id, research_area=area.strip()))

    db.commit()

    AuditService.log(
        db=db,
        actor_id=current_user.id,
        actor_role="ADMIN",
        action="FACULTY_CREATED",
        entity_name="faculties",
        entity_id=fac.id,
        changes={"employee_id": fac.employee_id, "email": fac.email}
    )
    return get_faculty_by_id(faculty_id=fac.id, current_user=current_user, db=db)


@router.get("/faculty/{faculty_id}", response_model=FacultyResponse)
def get_faculty_by_id(
    faculty_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Retrieves faculty details."""
    stmt = (
        select(Faculty)
        .options(
            joinedload(Faculty.department),
            joinedload(Faculty.research_areas),
        )
        .where(Faculty.id == faculty_id)
    )
    f = db.execute(stmt).unique().scalar_one_or_none()
    if not f:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Faculty member not found.")

    u = db.query(User).filter_by(email=f.email).first()
    is_active = u.is_active if u else True

    return FacultyResponse(
        id=f.id,
        employee_id=f.employee_id,
        full_name=f.full_name,
        email=f.email,
        department_id=f.department_id,
        department_code=f.department.code,
        designation=None,
        is_active=is_active,
        research_areas=[ra.research_area for ra in f.research_areas],
    )


@router.patch("/faculty/{faculty_id}", response_model=FacultyResponse)
def update_faculty(
    faculty_id: uuid.UUID,
    payload: FacultyUpdateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Updates faculty details and research areas."""
    f = db.get(Faculty, faculty_id)
    if not f:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Faculty member not found.")

    changes = {}
    if payload.full_name is not None:
        f.full_name = payload.full_name.strip()
        changes["full_name"] = f.full_name
    if payload.email is not None:
        f.email = payload.email.strip().lower()
        changes["email"] = f.email
    if payload.department_id is not None:
        f.department_id = payload.department_id
        changes["department_id"] = str(f.department_id)

    if payload.research_areas is not None:
        # Replace research areas
        db.query(FacultyResearchArea).filter_by(faculty_id=f.id).delete()
        for area in payload.research_areas:
            db.add(FacultyResearchArea(id=uuid.uuid4(), faculty_id=f.id, research_area=area.strip()))
        changes["research_areas"] = payload.research_areas

    if payload.is_active is not None:
        u = db.query(User).filter_by(email=f.email).first()
        if not u:
            u = User(
                id=uuid.uuid4(),
                email=f.email,
                role=UserRole.STUDENT,
                is_active=payload.is_active,
            )
            db.add(u)
        else:
            u.is_active = payload.is_active
        changes["is_active"] = payload.is_active

    db.commit()

    AuditService.log(
        db=db,
        actor_id=current_user.id,
        actor_role="ADMIN",
        action="FACULTY_UPDATED",
        entity_name="faculties",
        entity_id=faculty_id,
        changes=changes
    )
    return get_faculty_by_id(faculty_id=faculty_id, current_user=current_user, db=db)


@router.delete("/faculty/{faculty_id}")
def deactivate_faculty(
    faculty_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """
    Deactivates or deletes a faculty member.
    If faculty has linked sessions or advised students, blocks them safely.
    Otherwise permanently deletes the faculty member record.
    """
    f = db.get(Faculty, faculty_id)
    if not f:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Faculty member not found.")

    emp_id = f.employee_id
    from backend.app.models.session import BTechLabSession
    has_sessions = db.query(BTechLabSession).filter_by(faculty_id=faculty_id).first() is not None
    has_students = db.query(Student).filter_by(guide_faculty_id=faculty_id).first() is not None

    if has_sessions or has_students:
        u = db.query(User).filter_by(email=f.email).first()
        if not u:
            u = User(id=uuid.uuid4(), email=f.email, role=UserRole.STUDENT, is_active=False)
            db.add(u)
        else:
            u.is_active = False
        db.commit()

        AuditService.log(
            db=db,
            actor_id=current_user.id,
            actor_role="ADMIN",
            action="FACULTY_BLOCKED",
            entity_name="faculties",
            entity_id=faculty_id,
        )
        return {"message": f"Faculty {emp_id} has active timetable sessions or advised students; account blocked and marked inactive."}

    AuditService.log(
        db=db,
        actor_id=current_user.id,
        actor_role="ADMIN",
        action="FACULTY_DEACTIVATED",
        entity_name="faculties",
        entity_id=faculty_id,
    )
    db.delete(f)
    u = db.query(User).filter_by(email=f.email).first()
    if u:
        db.delete(u)
    db.commit()
    return {"message": f"Faculty {emp_id} deactivated successfully."}


# =============================================================================
# 3. ACADEMIC ENTITIES
# =============================================================================

# --- Departments ---

@router.get("/departments", response_model=List[DepartmentResponse])
def list_departments(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Lists all academic departments."""
    depts = db.execute(select(Department).order_by(Department.code.asc())).scalars().all()
    return depts


@router.post("/departments", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
def create_department(
    payload: DepartmentCreateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Creates a new academic department."""
    existing = db.execute(select(Department).where(Department.code == payload.code.strip().upper())).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Department with this code already exists.")

    dept = Department(id=uuid.uuid4(), code=payload.code.strip().upper(), name=payload.name.strip())
    db.add(dept)
    db.commit()
    db.refresh(dept)

    AuditService.log(
        db=db,
        actor_id=current_user.id,
        actor_role="ADMIN",
        action="DEPARTMENT_CREATED",
        entity_name="departments",
        entity_id=dept.id,
        changes={"code": dept.code, "name": dept.name},
    )
    return dept


@router.get("/departments/{department_id}", response_model=DepartmentResponse)
def get_department_by_id(
    department_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Retrieves an academic department by ID."""
    dept = db.get(Department, department_id)
    if not dept:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found.")
    return dept


@router.patch("/departments/{department_id}", response_model=DepartmentResponse)
def update_department(
    department_id: uuid.UUID,
    payload: DepartmentUpdateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Updates an academic department."""
    dept = db.get(Department, department_id)
    if not dept:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found.")

    changes = {}
    if payload.code is not None:
        new_code = payload.code.strip().upper()
        if new_code != dept.code:
            existing = db.execute(select(Department).where(Department.code == new_code)).scalar_one_or_none()
            if existing:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Department with this code already exists.")
            dept.code = new_code
            changes["code"] = dept.code
    if payload.name is not None:
        dept.name = payload.name.strip()
        changes["name"] = dept.name

    db.commit()
    db.refresh(dept)

    AuditService.log(
        db=db,
        actor_id=current_user.id,
        actor_role="ADMIN",
        action="DEPARTMENT_UPDATED",
        entity_name="departments",
        entity_id=department_id,
        changes=changes,
    )
    return dept


@router.delete("/departments/{department_id}")
def delete_department(
    department_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """
    Safely deletes a department if unreferenced.
    Returns 409 Conflict if dependent students, faculty, subjects, or sections exist.
    """
    dept = db.get(Department, department_id)
    if not dept:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found.")

    stu_count = db.execute(select(func.count(Student.id)).where(Student.department_id == department_id)).scalar() or 0
    fac_count = db.execute(select(func.count(Faculty.id)).where(Faculty.department_id == department_id)).scalar() or 0
    sub_count = db.execute(select(func.count(Subject.id)).where(Subject.department_id == department_id)).scalar() or 0
    sec_count = db.execute(select(func.count(BTechSection.id)).where(BTechSection.department_id == department_id)).scalar() or 0

    if (stu_count + fac_count + sub_count + sec_count) > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Cannot delete department '{dept.code}': referenced by "
                f"{stu_count} students, {fac_count} faculty, {sub_count} subjects, and {sec_count} sections."
            )
        )

    dept_code = dept.code
    db.delete(dept)
    db.commit()
    AuditService.log(
        db=db,
        actor_id=current_user.id,
        actor_role="ADMIN",
        action="DEPARTMENT_DELETED",
        entity_name="departments",
        entity_id=department_id,
        changes={"code": dept_code},
    )
    return {"message": f"Department '{dept_code}' deleted successfully."}


# --- Subjects ---

@router.get("/subjects", response_model=List[SubjectResponse])
def list_subjects(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """Lists all subjects."""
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


@router.post("/subjects", response_model=SubjectResponse, status_code=status.HTTP_201_CREATED)
def create_subject(
    payload: SubjectCreateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Creates a new subject."""
    existing = db.execute(select(Subject).where(Subject.code == payload.code.strip().upper())).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Subject with this code already exists.")

    dept = db.get(Department, payload.department_id)
    if not dept:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Referenced department does not exist.")

    subj = Subject(
        id=uuid.uuid4(),
        code=payload.code.strip().upper(),
        name=payload.name.strip(),
        department_id=payload.department_id,
        btech_year=payload.btech_year,
        is_c_programming=payload.is_c_programming,
    )
    db.add(subj)
    db.commit()
    db.refresh(subj)

    AuditService.log(
        db=db,
        actor_id=current_user.id,
        actor_role="ADMIN",
        action="SUBJECT_CREATED",
        entity_name="subjects",
        entity_id=subj.id,
        changes={"code": subj.code, "name": subj.name},
    )

    return SubjectResponse(
        id=subj.id,
        code=subj.code,
        name=subj.name,
        department_id=subj.department_id,
        department_code=dept.code,
        btech_year=subj.btech_year,
        is_c_programming=subj.is_c_programming,
        is_active=True,
    )


@router.get("/subjects/{subject_id}", response_model=SubjectResponse)
def get_subject_by_id(
    subject_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Retrieves a subject by ID."""
    stmt = select(Subject).options(joinedload(Subject.department)).where(Subject.id == subject_id)
    subj = db.execute(stmt).scalar_one_or_none()
    if not subj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")

    return SubjectResponse(
        id=subj.id,
        code=subj.code,
        name=subj.name,
        department_id=subj.department_id,
        department_code=subj.department.code if subj.department else "",
        btech_year=subj.btech_year,
        is_c_programming=subj.is_c_programming,
        is_active=True,
    )


@router.patch("/subjects/{subject_id}", response_model=SubjectResponse)
def update_subject(
    subject_id: uuid.UUID,
    payload: SubjectUpdateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Updates subject details."""
    subj = db.get(Subject, subject_id)
    if not subj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")

    changes = {}
    if payload.name is not None:
        subj.name = payload.name.strip()
        changes["name"] = subj.name
    if payload.department_id is not None:
        dept = db.get(Department, payload.department_id)
        if not dept:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found.")
        subj.department_id = payload.department_id
        changes["department_id"] = str(subj.department_id)
    if payload.btech_year is not None:
        subj.btech_year = payload.btech_year
        changes["btech_year"] = subj.btech_year
    if payload.is_c_programming is not None:
        subj.is_c_programming = payload.is_c_programming
        changes["is_c_programming"] = subj.is_c_programming

    db.commit()
    db.refresh(subj)

    AuditService.log(
        db=db,
        actor_id=current_user.id,
        actor_role="ADMIN",
        action="SUBJECT_UPDATED",
        entity_name="subjects",
        entity_id=subject_id,
        changes=changes,
    )
    return get_subject_by_id(subject_id=subject_id, current_user=current_user, db=db)


@router.delete("/subjects/{subject_id}")
def delete_subject(
    subject_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """
    Safely deletes a subject if unreferenced.
    Returns 409 Conflict if dependent lab sessions, preferences, or experience records exist.
    """
    subj = db.get(Subject, subject_id)
    if not subj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")

    sess_count = db.execute(select(func.count(BTechLabSession.id)).where(BTechLabSession.subject_id == subject_id)).scalar() or 0
    pref_count = db.execute(select(func.count(StudentPreference.id)).where(StudentPreference.subject_id == subject_id)).scalar() or 0
    exp_count = db.execute(select(func.count(StudentLabExperience.id)).where(StudentLabExperience.subject_id == subject_id)).scalar() or 0

    if (sess_count + pref_count + exp_count) > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Cannot delete subject '{subj.code}': referenced by "
                f"{sess_count} lab sessions, {pref_count} student preferences, and {exp_count} student experience records."
            )
        )

    code = subj.code
    db.delete(subj)
    db.commit()
    AuditService.log(
        db=db,
        actor_id=current_user.id,
        actor_role="ADMIN",
        action="SUBJECT_DELETED",
        entity_name="subjects",
        entity_id=subject_id,
        changes={"code": code},
    )
    return {"message": f"Subject '{code}' deleted successfully."}


# --- Laboratories ---

@router.get("/laboratories", response_model=List[LaboratoryResponse])
def list_laboratories(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Lists all laboratories."""
    labs = db.execute(select(Laboratory).order_by(Laboratory.room_number.asc())).scalars().all()
    return [
        LaboratoryResponse(
            id=l.id,
            room_number=l.room_number,
            building=l.building,
            workstation_capacity=l.workstation_capacity,
            is_operational=l.is_operational,
            is_active=True,
        )
        for l in labs
    ]


@router.post("/laboratories", response_model=LaboratoryResponse, status_code=status.HTTP_201_CREATED)
def create_laboratory(
    payload: LaboratoryCreateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Creates a new laboratory room."""
    existing = db.execute(select(Laboratory).where(Laboratory.room_number == payload.room_number.strip().upper())).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Laboratory room already exists.")

    lab = Laboratory(
        id=uuid.uuid4(),
        room_number=payload.room_number.strip().upper(),
        building=payload.building.strip(),
        workstation_capacity=payload.workstation_capacity,
        is_operational=True,
    )
    db.add(lab)
    db.commit()
    db.refresh(lab)

    AuditService.log(
        db=db,
        actor_id=current_user.id,
        actor_role="ADMIN",
        action="LABORATORY_CREATED",
        entity_name="laboratories",
        entity_id=lab.id,
        changes={"room_number": lab.room_number, "building": lab.building},
    )

    return LaboratoryResponse(
        id=lab.id,
        room_number=lab.room_number,
        building=lab.building,
        workstation_capacity=lab.workstation_capacity,
        is_operational=lab.is_operational,
        is_active=True,
    )


@router.get("/laboratories/{laboratory_id}", response_model=LaboratoryResponse)
def get_laboratory_by_id(
    laboratory_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Retrieves laboratory details by ID."""
    lab = db.get(Laboratory, laboratory_id)
    if not lab:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Laboratory not found.")
    return LaboratoryResponse(
        id=lab.id,
        room_number=lab.room_number,
        building=lab.building,
        workstation_capacity=lab.workstation_capacity,
        is_operational=lab.is_operational,
        is_active=True,
    )


@router.patch("/laboratories/{laboratory_id}", response_model=LaboratoryResponse)
def update_laboratory(
    laboratory_id: uuid.UUID,
    payload: LaboratoryUpdateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Updates laboratory room details."""
    lab = db.get(Laboratory, laboratory_id)
    if not lab:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Laboratory not found.")

    changes = {}
    if payload.room_number is not None:
        new_room = payload.room_number.strip().upper()
        if new_room != lab.room_number:
            existing = db.execute(select(Laboratory).where(Laboratory.room_number == new_room)).scalar_one_or_none()
            if existing:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Laboratory room already exists.")
            lab.room_number = new_room
            changes["room_number"] = lab.room_number
    if payload.building is not None:
        lab.building = payload.building.strip()
        changes["building"] = lab.building
    if payload.workstation_capacity is not None:
        lab.workstation_capacity = payload.workstation_capacity
        changes["workstation_capacity"] = lab.workstation_capacity
    if payload.is_operational is not None:
        lab.is_operational = payload.is_operational
        changes["is_operational"] = lab.is_operational

    db.commit()
    db.refresh(lab)

    AuditService.log(
        db=db,
        actor_id=current_user.id,
        actor_role="ADMIN",
        action="LABORATORY_UPDATED",
        entity_name="laboratories",
        entity_id=laboratory_id,
        changes=changes,
    )
    return get_laboratory_by_id(laboratory_id=laboratory_id, current_user=current_user, db=db)


@router.delete("/laboratories/{laboratory_id}")
def delete_laboratory(
    laboratory_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """
    Safely deletes a laboratory room if unreferenced.
    Returns 409 Conflict if dependent lab sessions exist.
    """
    lab = db.get(Laboratory, laboratory_id)
    if not lab:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Laboratory not found.")

    sess_count = db.execute(select(func.count(BTechLabSession.id)).where(BTechLabSession.laboratory_id == laboratory_id)).scalar() or 0
    if sess_count > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot delete laboratory '{lab.room_number}': referenced by {sess_count} lab sessions."
        )

    room = lab.room_number
    db.delete(lab)
    db.commit()
    AuditService.log(
        db=db,
        actor_id=current_user.id,
        actor_role="ADMIN",
        action="LABORATORY_DELETED",
        entity_name="laboratories",
        entity_id=laboratory_id,
        changes={"room_number": room},
    )
    return {"message": f"Laboratory '{room}' deleted successfully."}


# --- B.Tech Sections ---

@router.get("/sections", response_model=List[BTechSectionResponse])
def list_sections(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Lists all B.Tech sections."""
    stmt = select(BTechSection).options(joinedload(BTechSection.department)).order_by(BTechSection.section_name.asc())
    sections = db.execute(stmt).scalars().all()
    return [
        BTechSectionResponse(
            id=sec.id,
            academic_year=sec.academic_year,
            department_id=sec.department_id,
            department_code=sec.department.code if sec.department else "",
            btech_year=sec.btech_year,
            section_name=sec.section_name,
        )
        for sec in sections
    ]


@router.post("/sections", response_model=BTechSectionResponse, status_code=status.HTTP_201_CREATED)
def create_section(
    payload: BTechSectionCreateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Creates a new B.Tech section."""
    dept = db.get(Department, payload.department_id)
    if not dept:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Referenced department does not exist.")

    sec = BTechSection(
        id=uuid.uuid4(),
        academic_year=payload.academic_year,
        department_id=payload.department_id,
        btech_year=payload.btech_year,
        section_name=payload.section_name.strip().upper(),
    )
    db.add(sec)
    db.commit()
    db.refresh(sec)

    AuditService.log(
        db=db,
        actor_id=current_user.id,
        actor_role="ADMIN",
        action="SECTION_CREATED",
        entity_name="btech_sections",
        entity_id=sec.id,
        changes={"section_name": sec.section_name, "academic_year": sec.academic_year},
    )

    stmt = select(BTechSection).options(joinedload(BTechSection.department)).where(BTechSection.id == sec.id)
    sec_loaded = db.execute(stmt).scalar_one()
    return BTechSectionResponse(
        id=sec_loaded.id,
        academic_year=sec_loaded.academic_year,
        department_id=sec_loaded.department_id,
        department_code=sec_loaded.department.code,
        btech_year=sec_loaded.btech_year,
        section_name=sec_loaded.section_name,
    )


@router.get("/sections/{section_id}", response_model=BTechSectionResponse)
def get_section_by_id(
    section_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Retrieves a B.Tech section by ID."""
    stmt = select(BTechSection).options(joinedload(BTechSection.department)).where(BTechSection.id == section_id)
    sec = db.execute(stmt).scalar_one_or_none()
    if not sec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Section not found.")
    return BTechSectionResponse(
        id=sec.id,
        academic_year=sec.academic_year,
        department_id=sec.department_id,
        department_code=sec.department.code if sec.department else "",
        btech_year=sec.btech_year,
        section_name=sec.section_name,
    )


@router.patch("/sections/{section_id}", response_model=BTechSectionResponse)
def update_section(
    section_id: uuid.UUID,
    payload: BTechSectionUpdateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Updates a B.Tech section."""
    sec = db.get(BTechSection, section_id)
    if not sec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Section not found.")

    changes = {}
    if payload.academic_year is not None:
        sec.academic_year = payload.academic_year
        changes["academic_year"] = sec.academic_year
    if payload.department_id is not None:
        dept = db.get(Department, payload.department_id)
        if not dept:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found.")
        sec.department_id = payload.department_id
        changes["department_id"] = str(sec.department_id)
    if payload.btech_year is not None:
        sec.btech_year = payload.btech_year
        changes["btech_year"] = sec.btech_year
    if payload.section_name is not None:
        sec.section_name = payload.section_name.strip().upper()
        changes["section_name"] = sec.section_name

    db.commit()
    db.refresh(sec)

    AuditService.log(
        db=db,
        actor_id=current_user.id,
        actor_role="ADMIN",
        action="SECTION_UPDATED",
        entity_name="btech_sections",
        entity_id=section_id,
        changes=changes,
    )
    return get_section_by_id(section_id=section_id, current_user=current_user, db=db)


@router.delete("/sections/{section_id}")
def delete_section(
    section_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """
    Safely deletes a B.Tech section if unreferenced.
    Returns 409 Conflict if dependent lab sessions exist.
    """
    sec = db.get(BTechSection, section_id)
    if not sec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Section not found.")

    sess_count = db.execute(select(func.count(BTechLabSession.id)).where(BTechLabSession.section_id == section_id)).scalar() or 0
    if sess_count > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot delete section '{sec.section_name}': referenced by {sess_count} lab sessions."
        )

    sec_name = sec.section_name
    db.delete(sec)
    db.commit()
    AuditService.log(
        db=db,
        actor_id=current_user.id,
        actor_role="ADMIN",
        action="SECTION_DELETED",
        entity_name="btech_sections",
        entity_id=section_id,
        changes={"section_name": sec_name},
    )
    return {"message": f"Section '{sec_name}' deleted successfully."}


# --- Time Slots ---

@router.get("/time-slots", response_model=List[TimeSlotResponse])
def list_time_slots(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_sync_db),
):
    """
    Lists all weekly time slots.
    Time slots represent foundational institutional reference data and are intentionally read-only.
    """
    slots = db.execute(select(TimeSlot).order_by(TimeSlot.day_of_week.asc(), TimeSlot.slot_index.asc())).scalars().all()
    return slots


@router.get("/time-slots/{time_slot_id}", response_model=TimeSlotResponse)
def get_time_slot_by_id(
    time_slot_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """
    Retrieves a specific time slot.
    Time slots are foundational institutional reference data and are intentionally read-only.
    """
    slot = db.get(TimeSlot, time_slot_id)
    if not slot:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Time slot not found.")
    return slot


# --- Research Areas ---

@router.get("/research-areas", response_model=List[str])
def list_research_areas(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """
    Lists all distinct research areas registered across faculty profiles.
    Note: In the approved relational schema, research areas are bound to faculty members
    via faculty_research_areas (and student profiles) rather than an isolated standalone entity.
    """
    stmt = select(FacultyResearchArea.research_area).distinct().order_by(FacultyResearchArea.research_area.asc())
    areas = db.execute(stmt).scalars().all()
    return list(areas)


@router.get("/btech-sessions", response_model=List[BTechLabSessionResponse])
def list_btech_sessions(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """
    Lists the fixed upstream B.Tech lab sessions.
    Note: To preserve upstream timetable immutability, modifications must go through ingestion.
    """
    stmt = (
        select(BTechLabSession)
        .options(
            joinedload(BTechLabSession.subject),
            joinedload(BTechLabSession.section),
            joinedload(BTechLabSession.faculty),
            joinedload(BTechLabSession.laboratory),
            joinedload(BTechLabSession.time_slot),
        )
        .order_by(BTechLabSession.academic_year.desc(), BTechLabSession.id.asc())
    )
    sessions = db.execute(stmt).scalars().all()
    return [
        BTechLabSessionResponse(
            id=s.id,
            academic_year=s.academic_year,
            semester=s.semester,
            subject_code=s.subject.code,
            subject_name=s.subject.name,
            section_name=s.section.section_name,
            btech_year=s.subject.btech_year,
            faculty_employee_id=s.faculty.employee_id,
            faculty_name=s.faculty.full_name,
            laboratory_room=s.laboratory.room_number,
            day_of_week=s.time_slot.day_of_week,
            slot_index=s.time_slot.slot_index,
            time_slot_id=s.time_slot_id,
            source_type=s.source_type,
            is_active=s.is_active,
        )
        for s in sessions
    ]


# =============================================================================
# 4. SCHEDULING & TIMETABLE RETRIEVAL (ADMIN ONLY)
# =============================================================================

@router.get("/scheduling/preflight", response_model=PreflightReport)
def run_admin_preflight(
    policy: CurricularYearPolicy = CurricularYearPolicy.STRICT,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Executes pre-flight feasibility analysis on active sessions."""
    return PreflightService.analyze(db=db, policy=policy)


@router.post("/scheduling/generate", response_model=SchedulingRunResponse)
def generate_schedule(
    params: Optional[SchedulingParameters] = None,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """
    Executes CP-SAT Sequential Lexicographic Scheduling Engine.
    Persists timetable version transactionally. Strictly requires ADMIN role.
    """
    try:
        AuditService.log(
            db=db,
            actor_id=current_user.id,
            actor_role="ADMIN",
            action="SCHEDULING_GENERATION_REQUESTED",
            entity_name="timetable_versions",
            entity_id=uuid.uuid4(),
            changes={"params": params.model_dump() if params else {}}
        )
        res = SchedulingService.generate_timetable(db=db, params=params)

        AuditService.log(
            db=db,
            actor_id=current_user.id,
            actor_role="ADMIN",
            action="SCHEDULING_GENERATION_COMPLETED",
            entity_name="timetable_versions",
            entity_id=res.version_id,
            changes={
                "version_tag": res.version_tag,
                "assigned_sessions": res.assigned_sessions,
                "unassigned_sessions": res.unassigned_sessions,
            }
        )
        return res
    except Exception as e:
        AuditService.log(
            db=db,
            actor_id=current_user.id,
            actor_role="ADMIN",
            action="SCHEDULING_GENERATION_FAILED",
            entity_name="timetable_versions",
            entity_id=uuid.uuid4(),
            changes={"error": str(e)}
        )
        raise


@router.get("/scheduling/versions", response_model=List[dict])
def list_timetable_versions(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Lists all timetable versions generated."""
    stmt = select(TimetableVersion).order_by(TimetableVersion.created_at.desc())
    versions = db.execute(stmt).scalars().all()
    return [
        {
            "id": v.id,
            "version_tag": v.version_tag,
            "status": v.status.value,
            "total_sessions": v.total_sessions,
            "assigned_sessions": v.assigned_sessions,
            "unassigned_sessions": v.unassigned_sessions,
            "objective_score": v.objective_score,
            "execution_time_ms": v.execution_time_ms,
            "created_at": v.created_at.isoformat(),
        }
        for v in versions
    ]


@router.get("/scheduling/versions/{version_id}", response_model=SchedulingRunResponse)
def get_admin_timetable_version(
    version_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Retrieves full details of a specific timetable version with all assignments and diagnostic conflicts."""
    result = SchedulingService.get_timetable_version(db=db, version_id=version_id)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Timetable version '{version_id}' not found."
        )
    return result


# =============================================================================
# 5. AUDIT LOGS & SETTINGS
# =============================================================================

@router.get("/audit-logs", response_model=List[AuditLogResponse])
def get_audit_logs(
    entity_name: Optional[str] = None,
    action: Optional[str] = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Queries audit logs in reverse chronological order."""
    resolved_limit = limit if isinstance(limit, int) else int(getattr(limit, "default", 50) or 50)
    resolved_offset = offset if isinstance(offset, int) else int(getattr(offset, "default", 0) or 0)
    logs = AuditService.get_logs(
        db=db,
        entity_name=entity_name,
        action=action,
        limit=resolved_limit,
        offset=resolved_offset,
    )
    return logs


@router.get("/settings", response_model=List[SystemSettingResponse])
def get_system_settings(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Retrieves all system settings."""
    settings_list = db.execute(select(SystemSetting).order_by(SystemSetting.key.asc())).scalars().all()
    return settings_list


@router.put("/settings/{key}", response_model=SystemSettingResponse)
def update_system_setting(
    key: str,
    payload: SystemSettingUpdateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """Updates or sets a system setting."""
    setting = db.get(SystemSetting, key)
    if not setting:
        setting = SystemSetting(key=key, value=payload.value, description=payload.description)
        db.add(setting)
    else:
        setting.value = payload.value
        if payload.description is not None:
            setting.description = payload.description

    db.commit()
    db.refresh(setting)

    AuditService.log(
        db=db,
        actor_id=current_user.id,
        actor_role="ADMIN",
        action="SYSTEM_SETTING_UPDATED",
        entity_name="system_settings",
        entity_id=uuid.uuid4(),
        changes={"key": key, "value": payload.value}
    )
    return setting


# =============================================================================
# 6. DATASET EXCEL IMPORT & TEMPLATE EXPORT
# =============================================================================

@router.post("/dataset/import")
def import_excel_dataset(
    file: UploadFile = File(...),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_sync_db),
):
    """
    Ingests a complete university dataset from an Excel workbook (.xlsx).
    Automatically processes sheets for:
    - Students (M.Tech & Ph.D. TAs)
    - Faculty Members & Research Domains
    - Laboratories & Capacities
    - Subjects & Curriculum Years
    - B.Tech Sections
    - B.Tech Timetable Laboratory Sessions
    """
    if not file.filename.endswith((".xlsx", ".xls")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file format. Please upload an Excel workbook (.xlsx)."
        )

    try:
        from backend.app.services.dataset_import_service import DatasetImportService
        file_bytes = file.file.read()
        report = DatasetImportService.import_excel_dataset(
            db=db,
            file_bytes=file_bytes,
            filename=file.filename
        )

        AuditService.log(
            db=db,
            actor_id=current_user.id,
            actor_role="ADMIN",
            action="DATASET_IMPORTED",
            entity_name="dataset",
            entity_id=uuid.uuid4(),
            changes=report
        )

        return {
            "success": True,
            "message": "Dataset successfully processed and synchronized with database.",
            "data": report
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to process dataset file: {str(e)}"
        )


@router.get("/dataset/template")
def download_excel_dataset_template(
    current_user: User = Depends(require_admin),
):
    """
    Generates and downloads a clean, multi-sheet Excel dataset template (.xlsx)
    with pre-filled headers and sample rows for Students, Faculty, Laboratories,
    Subjects, Sections, and B.Tech Lab Sessions.
    """
    from fastapi.responses import StreamingResponse
    from backend.app.services.dataset_import_service import DatasetImportService

    template_bytes = DatasetImportService.generate_excel_template()
    return StreamingResponse(
        io.BytesIO(template_bytes),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": 'attachment; filename="university_dataset_complete.xlsx"'
        }
    )

