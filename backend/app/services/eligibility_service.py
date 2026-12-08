import uuid
from collections import defaultdict
from typing import List, Optional, Dict, Set, Tuple
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.app.models.student import Student, DegreeProgram
from backend.app.models.academic import FacultyResearchArea, BTechSection, DayOfWeek
from backend.app.models.session import BTechLabSession
from backend.app.models.preference import (
    StudentAvailability, StudentPreference, StudentLabExperience
)
from backend.app.models.timetable import ConflictCategory
from backend.app.schemas.eligibility import (
    ExclusionReason,
    CandidateStatus,
    CandidateMetadata,
    CandidateEvaluation,
    SessionCandidateGraph,
)


class EligibilityService:
    @staticmethod
    def _normalize_string(val: Optional[str]) -> str:
        return val.strip().lower() if val else ""

    @classmethod
    def evaluate_student_for_session(
        cls,
        student: Student,
        session: BTechLabSession,
        faculty_research_areas: Set[str],
        preference_rank: Optional[int] = None,
        years_handled: Optional[int] = None,
        availability_record: Optional[StudentAvailability] = None,
    ) -> CandidateEvaluation:
        """
        Evaluates a single student against a single B.Tech lab session:
          1. Evaluates strict hard eligibility rules (Degree, Year, C-Prog, Active status).
          2. Evaluates exception-based availability.
          3. Extracts informational optimization metadata (Guide match, Domain match, Preferences, Experience).
        """
        exclusion_reasons: List[ExclusionReason] = []

        # 1. Base Validity Checks
        if not student.is_eligible:
            exclusion_reasons.append(ExclusionReason.STUDENT_INACTIVE)

        if not session.is_active:
            exclusion_reasons.append(ExclusionReason.INVALID_SESSION_DATA)

        # 2. Degree & Curricular Year Scope Rules
        canonical_year = session.subject.btech_year
        is_c_prog = session.subject.is_c_programming

        if student.degree_program == DegreeProgram.MTECH:
            # M.Tech is ONLY eligible for 1st Year C Programming
            if canonical_year != 1:
                exclusion_reasons.append(ExclusionReason.WRONG_BTECH_YEAR)
            if not is_c_prog:
                exclusion_reasons.append(ExclusionReason.NOT_C_PROGRAMMING)
        elif student.degree_program == DegreeProgram.PHD:
            # Ph.D. is ONLY eligible for 2nd, 3rd, 4th Year labs
            if canonical_year not in (2, 3, 4):
                exclusion_reasons.append(ExclusionReason.WRONG_BTECH_YEAR)
        else:
            exclusion_reasons.append(ExclusionReason.WRONG_DEGREE)

        is_eligible = len(exclusion_reasons) == 0

        # 3. Availability Evaluation (Exception-Based)
        # Missing record -> Available; Explicit False -> Unavailable; Explicit True -> Available
        is_available = True
        avail_reason = None
        if availability_record is not None:
            is_available = availability_record.is_available
            avail_reason = availability_record.reason

        # 4. Candidate Status
        if is_eligible:
            if is_available:
                status = CandidateStatus.ELIGIBLE_AND_AVAILABLE
            else:
                status = CandidateStatus.ELIGIBLE_BUT_UNAVAILABLE
        else:
            status = CandidateStatus.INELIGIBLE

        # 5. Informational Optimization Metadata (Does NOT affect hard eligibility)
        guide_match = (
            student.guide_faculty_id is not None and
            student.guide_faculty_id == session.faculty_id
        )

        # Domain Match (normalized string overlap)
        domain_match = False
        if student.research_area and faculty_research_areas:
            student_area_norm = cls._normalize_string(student.research_area)
            for fac_area in faculty_research_areas:
                fac_area_norm = cls._normalize_string(fac_area)
                if (student_area_norm in fac_area_norm) or (fac_area_norm in student_area_norm):
                    domain_match = True
                    break

        metadata = CandidateMetadata(
            guide_match=guide_match,
            research_domain_match=domain_match,
            preference_rank=preference_rank,
            years_handled=years_handled,
        )

        return CandidateEvaluation(
            student_id=student.id,
            registration_number=student.registration_number,
            full_name=student.full_name,
            degree_program=student.degree_program,
            department_code=student.department.code,
            status=status,
            is_eligible=is_eligible,
            is_available=is_available,
            exclusion_reasons=exclusion_reasons,
            availability_reason=avail_reason,
            metadata=metadata,
        )

    @classmethod
    def get_candidates_for_session(
        cls,
        db: Session,
        session_id: uuid.UUID
    ) -> SessionCandidateGraph:
        """
        Constructs the candidate evaluation graph for a single B.Tech laboratory session.
        Applies deterministic sorting (status, then registration number).
        """
        stmt = (
            select(BTechLabSession)
            .options(
                joinedload(BTechLabSession.section),
                joinedload(BTechLabSession.subject),
                joinedload(BTechLabSession.faculty),
                joinedload(BTechLabSession.laboratory),
                joinedload(BTechLabSession.time_slot),
            )
            .where(BTechLabSession.id == session_id)
        )
        session = db.execute(stmt).scalar_one_or_none()
        if not session:
            raise ValueError(f"Session with ID '{session_id}' not found.")

        # Pre-fetch faculty research areas
        fa_stmt = select(FacultyResearchArea.research_area).where(
            FacultyResearchArea.faculty_id == session.faculty_id
        )
        faculty_areas = set(db.execute(fa_stmt).scalars().all())

        # Pre-fetch all students with department
        students_stmt = (
            select(Student)
            .options(joinedload(Student.department))
            .order_by(Student.registration_number.asc())
        )
        all_students = list(db.execute(students_stmt).scalars().all())

        # Pre-fetch preferences, experience, and availability for this session's subject & slot
        pref_stmt = select(StudentPreference).where(
            StudentPreference.subject_id == session.subject_id
        )
        prefs_map = {p.student_id: p.preference_rank for p in db.execute(pref_stmt).scalars().all()}

        exp_stmt = select(StudentLabExperience).where(
            StudentLabExperience.subject_id == session.subject_id
        )
        exp_map = {e.student_id: e.years_handled for e in db.execute(exp_stmt).scalars().all()}

        avail_stmt = select(StudentAvailability).where(
            StudentAvailability.time_slot_id == session.time_slot_id
        )
        avail_map = {a.student_id: a for a in db.execute(avail_stmt).scalars().all()}

        candidate_evaluations: List[CandidateEvaluation] = []
        for stud in all_students:
            eval_res = cls.evaluate_student_for_session(
                student=stud,
                session=session,
                faculty_research_areas=faculty_areas,
                preference_rank=prefs_map.get(stud.id),
                years_handled=exp_map.get(stud.id),
                availability_record=avail_map.get(stud.id),
            )
            candidate_evaluations.append(eval_res)

        # Deterministic Sorting:
        # 1. ELIGIBLE_AND_AVAILABLE (0)
        # 2. ELIGIBLE_BUT_UNAVAILABLE (1)
        # 3. INELIGIBLE (2)
        # Tie-breaker: registration_number ascending
        status_order = {
            CandidateStatus.ELIGIBLE_AND_AVAILABLE: 0,
            CandidateStatus.ELIGIBLE_BUT_UNAVAILABLE: 1,
            CandidateStatus.INELIGIBLE: 2,
        }
        candidate_evaluations.sort(
            key=lambda c: (status_order[c.status], c.registration_number)
        )

        eligible_count = sum(1 for c in candidate_evaluations if c.is_eligible)
        available_count = sum(1 for c in candidate_evaluations if c.status == CandidateStatus.ELIGIBLE_AND_AVAILABLE)

        # Diagnostic Categorization
        diagnostic_category = None
        diagnostic_message = None

        if not session.is_active:
            diagnostic_category = ConflictCategory.F
            diagnostic_message = "Session is marked inactive or invalid in base schedule."
        elif eligible_count == 0:
            diagnostic_category = ConflictCategory.A
            diagnostic_message = "Category A: No students satisfy the academic eligibility rules for this session."
        elif eligible_count > 0 and available_count == 0:
            diagnostic_category = ConflictCategory.B
            diagnostic_message = f"Category B: All {eligible_count} academically eligible student(s) are declared unavailable during this time slot."

        return SessionCandidateGraph(
            session_id=session.id,
            academic_year=session.academic_year,
            subject_code=session.subject.code,
            subject_name=session.subject.name,
            canonical_btech_year=session.subject.btech_year,
            section_btech_year=session.section.btech_year,
            section_name=session.section.section_name,
            department_code=session.section.department.code,
            faculty_employee_id=session.faculty.employee_id,
            faculty_name=session.faculty.full_name,
            laboratory_room=session.laboratory.room_number,
            day_of_week=session.time_slot.day_of_week,
            slot_index=session.time_slot.slot_index,
            time_slot_id=session.time_slot.id,
            is_active=session.is_active,
            diagnostic_category=diagnostic_category,
            diagnostic_message=diagnostic_message,
            total_eligible_count=eligible_count,
            available_eligible_count=available_count,
            candidates=candidate_evaluations,
        )

    @classmethod
    def build_candidate_graph(
        cls,
        db: Session,
        session_ids: Optional[List[uuid.UUID]] = None
    ) -> List[SessionCandidateGraph]:
        """
        Builds the candidate graph across all (or specified) B.Tech lab sessions.
        Output is deterministically sorted by day_of_week, slot_index, and session_id.
        Uses batch pre-fetching and candidate target pooling for high performance.
        """
        query = (
            select(BTechLabSession)
            .options(
                joinedload(BTechLabSession.section).joinedload(BTechSection.department),
                joinedload(BTechLabSession.subject),
                joinedload(BTechLabSession.faculty),
                joinedload(BTechLabSession.laboratory),
                joinedload(BTechLabSession.time_slot),
            )
        )
        if session_ids:
            query = query.where(BTechLabSession.id.in_(session_ids))

        sessions = list(db.execute(query).scalars().all())
        if not sessions:
            return []

        # Sort sessions deterministically
        sessions.sort(
            key=lambda s: (s.time_slot.day_of_week.value, s.time_slot.slot_index, str(s.id))
        )

        # Batch pre-fetch all students with department in one query
        all_students = list(
            db.execute(
                select(Student)
                .options(joinedload(Student.department))
                .order_by(Student.registration_number.asc())
            ).scalars().all()
        )
        mtech_students = [s for s in all_students if s.degree_program == DegreeProgram.MTECH]
        phd_students = [s for s in all_students if s.degree_program == DegreeProgram.PHD]

        # Batch pre-fetch faculty research areas
        faculty_ids = {s.faculty_id for s in sessions if s.faculty_id}
        faculty_areas_map: Dict[uuid.UUID, Set[str]] = defaultdict(set)
        if faculty_ids:
            fa_stmt = select(FacultyResearchArea).where(FacultyResearchArea.faculty_id.in_(faculty_ids))
            for fa in db.execute(fa_stmt).scalars().all():
                faculty_areas_map[fa.faculty_id].add(fa.research_area)

        # Batch pre-fetch student preferences
        subject_ids = {s.subject_id for s in sessions if s.subject_id}
        prefs_map: Dict[Tuple[uuid.UUID, uuid.UUID], int] = {}
        if subject_ids:
            pref_stmt = select(StudentPreference).where(StudentPreference.subject_id.in_(subject_ids))
            for p in db.execute(pref_stmt).scalars().all():
                prefs_map[(p.student_id, p.subject_id)] = p.preference_rank

        # Batch pre-fetch student experience
        exp_map: Dict[Tuple[uuid.UUID, uuid.UUID], int] = {}
        if subject_ids:
            exp_stmt = select(StudentLabExperience).where(StudentLabExperience.subject_id.in_(subject_ids))
            for e in db.execute(exp_stmt).scalars().all():
                exp_map[(e.student_id, e.subject_id)] = e.years_handled

        # Batch pre-fetch student availability
        time_slot_ids = {s.time_slot_id for s in sessions if s.time_slot_id}
        avail_map: Dict[Tuple[uuid.UUID, uuid.UUID], StudentAvailability] = {}
        if time_slot_ids:
            avail_stmt = select(StudentAvailability).where(StudentAvailability.time_slot_id.in_(time_slot_ids))
            for a in db.execute(avail_stmt).scalars().all():
                avail_map[(a.student_id, a.time_slot_id)] = a

        status_order = {
            CandidateStatus.ELIGIBLE_AND_AVAILABLE: 0,
            CandidateStatus.ELIGIBLE_BUT_UNAVAILABLE: 1,
            CandidateStatus.INELIGIBLE: 2,
        }

        graph_results: List[SessionCandidateGraph] = []
        for session in sessions:
            faculty_areas = faculty_areas_map.get(session.faculty_id, set())
            canonical_year = session.subject.btech_year if session.subject else 0
            # Target pool optimization: 1st yr -> MTech only; 2nd/3rd/4th yr -> PhD only
            target_pool = mtech_students if canonical_year == 1 else (phd_students if canonical_year in (2, 3, 4) else all_students)

            candidate_evaluations: List[CandidateEvaluation] = []
            for stud in target_pool:
                eval_res = cls.evaluate_student_for_session(
                    student=stud,
                    session=session,
                    faculty_research_areas=faculty_areas,
                    preference_rank=prefs_map.get((stud.id, session.subject_id)),
                    years_handled=exp_map.get((stud.id, session.subject_id)),
                    availability_record=avail_map.get((stud.id, session.time_slot_id)),
                )
                candidate_evaluations.append(eval_res)

            candidate_evaluations.sort(
                key=lambda c: (status_order[c.status], c.registration_number)
            )

            eligible_count = sum(1 for c in candidate_evaluations if c.is_eligible)
            available_count = sum(1 for c in candidate_evaluations if c.status == CandidateStatus.ELIGIBLE_AND_AVAILABLE)

            diagnostic_category = None
            diagnostic_message = None

            if not session.is_active:
                diagnostic_category = ConflictCategory.F
                diagnostic_message = "Session is marked inactive or invalid in base schedule."
            elif eligible_count == 0:
                diagnostic_category = ConflictCategory.A
                diagnostic_message = "Category A: No students satisfy the academic eligibility rules for this session."
            elif eligible_count > 0 and available_count == 0:
                diagnostic_category = ConflictCategory.B
                diagnostic_message = f"Category B: All {eligible_count} academically eligible student(s) are declared unavailable during this time slot."

            dept_code = session.section.department.code if (session.section and session.section.department) else ""

            graph_results.append(
                SessionCandidateGraph(
                    session_id=session.id,
                    academic_year=session.academic_year,
                    subject_code=session.subject.code if session.subject else "",
                    subject_name=session.subject.name if session.subject else "",
                    canonical_btech_year=canonical_year,
                    section_btech_year=session.section.btech_year if session.section else 0,
                    section_name=session.section.section_name if session.section else "",
                    department_code=dept_code,
                    faculty_employee_id=session.faculty.employee_id if session.faculty else "",
                    faculty_name=session.faculty.full_name if session.faculty else "",
                    laboratory_room=session.laboratory.room_number if session.laboratory else "",
                    day_of_week=session.time_slot.day_of_week if session.time_slot else DayOfWeek.MONDAY,
                    slot_index=session.time_slot.slot_index if session.time_slot else 1,
                    time_slot_id=session.time_slot.id if session.time_slot else uuid.uuid4(),
                    is_active=session.is_active,
                    diagnostic_category=diagnostic_category,
                    diagnostic_message=diagnostic_message,
                    total_eligible_count=eligible_count,
                    available_eligible_count=available_count,
                    candidates=candidate_evaluations,
                )
            )

        return graph_results

