import time
import uuid
from datetime import datetime, timezone
from typing import List, Optional, Dict, Set, Any, Tuple
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.app.models.timetable import (
    TimetableVersion,
    TimetableAssignment,
    TimetableConflict,
    TimetableStatus,
    ConflictCategory,
)
from backend.app.models.session import BTechLabSession
from backend.app.models.student import Student
from backend.app.schemas.eligibility import CandidateStatus, SessionCandidateGraph
from backend.app.schemas.scheduling import (
    SchedulingParameters,
    SchedulingRunResponse,
    OptimizationPassResult,
    ModelStatistics,
    SchedulingAssignmentResult,
    SchedulingConflictResult,
    SolverStatusEnum,
)
from backend.app.scheduler.engine import CPSATSchedulerEngine
from backend.app.services.eligibility_service import EligibilityService


class SchedulingService:
    """
    High-level orchestration service for the CP-SAT timetable scheduler.
    Coordinates candidate graph retrieval, solver execution, transactional
    persistence into timetable tables, and comprehensive diagnostic categorization.
    """

    @classmethod
    def generate_timetable(
        cls,
        db: Session,
        params: Optional[SchedulingParameters] = None,
    ) -> SchedulingRunResponse:
        params = params or SchedulingParameters()
        start_time = time.perf_counter()

        # 1. Retrieve the authoritative candidate graph from Phase 2 EligibilityService
        session_graphs = EligibilityService.build_candidate_graph(
            db=db,
            session_ids=params.session_ids,
        )

        # 2. Invoke the CP-SAT Sequential Lexicographic Engine
        (
            solver_status,
            model_stats,
            pass_results,
            assignments_map,
            unassigned_set,
            assigned_candidate_evals,
        ) = CPSATSchedulerEngine.solve(session_graphs=session_graphs, params=params)

        # Verify solver status is OPTIMAL or FEASIBLE
        if solver_status not in (SolverStatusEnum.OPTIMAL, SolverStatusEnum.FEASIBLE):
            failed_name = pass_results[-1].name if pass_results else "Engine"
            raise RuntimeError(
                f"Scheduling operation halted: Pass '{failed_name}' ended with status {solver_status.value}."
            )

        # 3. Transactional Persistence
        base_tag = (params.version_tag or f"v_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}").strip()
        version_tag = base_tag
        collision_count = 1
        while db.execute(select(TimetableVersion).where(TimetableVersion.version_tag == version_tag)).scalar_one_or_none():
            version_tag = f"{base_tag}_{datetime.now(timezone.utc).strftime('%H%M%S')}_{collision_count}"
            collision_count += 1

        try:
            timetable_version = TimetableVersion(
                version_tag=version_tag,
                status=TimetableStatus.OPTIMIZED if solver_status in (SolverStatusEnum.OPTIMAL, SolverStatusEnum.FEASIBLE) else TimetableStatus.DRAFT,
                total_sessions=len(session_graphs),
                assigned_sessions=len(assignments_map),
                unassigned_sessions=len(unassigned_set),
                objective_score=pass_results[0].optimum_value if pass_results else 0.0,
                execution_time_ms=int((time.perf_counter() - start_time) * 1000),
            )
            db.add(timetable_version)
            db.flush()  # Populates timetable_version.id

            # Track which students are assigned at which time slot
            # student_id -> set of time_slot_ids
            session_graph_map = {sg.session_id: sg for sg in session_graphs}
            student_assigned_slots: Set[Tuple[uuid.UUID, uuid.UUID]] = set()

            for sess_id, stud_id in assignments_map.items():
                sg = session_graph_map[sess_id]
                student_assigned_slots.add((stud_id, sg.time_slot_id))

            # Persist Assignments
            persisted_assignments: List[TimetableAssignment] = []
            assignment_dto_results: List[SchedulingAssignmentResult] = []

            time_range_lookup = {1: "09:00 - 11:00", 2: "11:00 - 13:00", 3: "13:00 - 15:00", 4: "15:00 - 17:00"}

            for sess_id, stud_id in assignments_map.items():
                sg = session_graph_map[sess_id]
                cand_eval = assigned_candidate_evals[sess_id]

                assignment = TimetableAssignment(
                    id=uuid.uuid4(),
                    version_id=timetable_version.id,
                    session_id=sess_id,
                    student_id=stud_id,
                    is_manual_override=False,
                    score_contribution=float(CPSATSchedulerEngine._preference_score(cand_eval.metadata.preference_rank)),
                    student_reg_no=cand_eval.registration_number,
                    student_name=cand_eval.full_name,
                    degree_program=cand_eval.degree_program.value if hasattr(cand_eval.degree_program, 'value') else str(cand_eval.degree_program),
                    subject_code=sg.subject_code,
                    subject_name=sg.subject_name,
                    day_of_week=sg.day_of_week.value if hasattr(sg.day_of_week, 'value') else str(sg.day_of_week),
                    slot_index=sg.slot_index,
                    time_range=time_range_lookup.get(sg.slot_index, "09:00 - 11:00"),
                    laboratory_room=sg.laboratory_room,
                    faculty_name=sg.faculty_name,
                    section_name=sg.section_name,
                    btech_year=sg.canonical_btech_year,
                )
                db.add(assignment)
                persisted_assignments.append(assignment)

                assignment_dto_results.append(
                    SchedulingAssignmentResult(
                        assignment_id=assignment.id,
                        session_id=sess_id,
                        student_id=stud_id,
                        student_reg_no=cand_eval.registration_number,
                        student_name=cand_eval.full_name,
                        degree_program=cand_eval.degree_program,
                        subject_code=sg.subject_code,
                        subject_name=sg.subject_name,
                        day_of_week=sg.day_of_week,
                        slot_index=sg.slot_index,
                        laboratory_room=sg.laboratory_room,
                        faculty_name=sg.faculty_name,
                        is_manual_override=False,
                        guide_matched=cand_eval.metadata.guide_match,
                        domain_matched=cand_eval.metadata.research_domain_match,
                        preference_rank=cand_eval.metadata.preference_rank,
                        years_handled=cand_eval.metadata.years_handled,
                        score_contribution=assignment.score_contribution,
                    )
                )

            # Persist Conflicts / Diagnostic Unassigned Sessions
            persisted_conflicts: List[TimetableConflict] = []
            conflict_dto_results: List[SchedulingConflictResult] = []

            for sess_id in unassigned_set:
                sg = session_graph_map[sess_id]

                # Diagnostic Categorization logic
                cat, msg = cls._categorize_unassigned_session(
                    session_graph=sg,
                    student_assigned_slots=student_assigned_slots,
                )

                candidate_details = {
                    "total_eligible_count": sg.total_eligible_count,
                    "available_eligible_count": sg.available_eligible_count,
                    "time_slot_id": str(sg.time_slot_id),
                    "day_of_week": sg.day_of_week.value,
                    "slot_index": sg.slot_index,
                    "candidates": [
                        {
                            "student_id": str(c.student_id),
                            "registration_number": c.registration_number,
                            "full_name": c.full_name,
                            "status": c.status.value,
                            "is_eligible": c.is_eligible,
                            "is_available": c.is_available,
                            "exclusion_reasons": [e.value for e in c.exclusion_reasons],
                            "is_assigned_elsewhere_at_slot": (c.student_id, sg.time_slot_id) in student_assigned_slots,
                        }
                        for c in sg.candidates
                    ],
                }

                conflict = TimetableConflict(
                    id=uuid.uuid4(),
                    version_id=timetable_version.id,
                    session_id=sess_id,
                    conflict_category=cat,
                    diagnostic_message=msg,
                    evaluated_candidate_details=candidate_details,
                    subject_code=sg.subject_code,
                    subject_name=sg.subject_name,
                    laboratory_room=sg.laboratory_room,
                    faculty_name=sg.faculty_name,
                    day_of_week=sg.day_of_week.value if hasattr(sg.day_of_week, 'value') else str(sg.day_of_week),
                    slot_index=sg.slot_index,
                    section_name=sg.section_name,
                )
                db.add(conflict)
                persisted_conflicts.append(conflict)

                conflict_dto_results.append(
                    SchedulingConflictResult(
                        conflict_id=conflict.id,
                        session_id=sess_id,
                        subject_code=sg.subject_code,
                        day_of_week=sg.day_of_week,
                        slot_index=sg.slot_index,
                        laboratory_room=sg.laboratory_room,
                        conflict_category=cat,
                        diagnostic_message=msg,
                        evaluated_candidate_details=candidate_details,
                    )
                )

            db.commit()

            total_elapsed_ms = int((time.perf_counter() - start_time) * 1000)
            timetable_version.execution_time_ms = total_elapsed_ms
            db.commit()

            return SchedulingRunResponse(
                version_id=timetable_version.id,
                version_tag=timetable_version.version_tag,
                status=timetable_version.status,
                solver_status=solver_status,
                total_sessions=timetable_version.total_sessions,
                assigned_sessions=timetable_version.assigned_sessions,
                unassigned_sessions=timetable_version.unassigned_sessions,
                total_execution_time_ms=total_elapsed_ms,
                model_statistics=model_stats,
                pass_results=pass_results,
                assignments=assignment_dto_results,
                conflicts=conflict_dto_results,
            )

        except Exception:
            db.rollback()
            raise

    @classmethod
    def _categorize_unassigned_session(
        cls,
        session_graph: SessionCandidateGraph,
        student_assigned_slots: Set[Tuple[uuid.UUID, uuid.UUID]],
    ) -> Tuple[ConflictCategory, str]:
        """
        Determines the exact diagnostic conflict category for an unassigned session.
          Category F: Invalid session or inactive base data.
          Category A: No academically eligible students exist.
          Category B: Eligible students exist, but all are unavailable at session slot.
          Category C: Eligible and available candidates exist, but all were assigned to concurrent sessions at slot.
          Category E: Optimization tradeoff: at least one candidate was available and not busy at slot, but unassigned.
          Category D: Reserved strictly for future approved hard constraints (never a workload cap).
        """
        if not session_graph.is_active:
            return (
                ConflictCategory.F,
                "Category F: Session is marked inactive or invalid in base schedule."
            )

        if session_graph.total_eligible_count == 0:
            return (
                ConflictCategory.A,
                "Category A: No students satisfy academic eligibility rules for this session."
            )

        if session_graph.available_eligible_count == 0:
            return (
                ConflictCategory.B,
                f"Category B: All {session_graph.total_eligible_count} academically eligible student(s) are declared unavailable during this time slot."
            )

        # Candidates that are ELIGIBLE_AND_AVAILABLE
        avail_cands = [
            c for c in session_graph.candidates
            if c.status == CandidateStatus.ELIGIBLE_AND_AVAILABLE
        ]

        # Check concurrency: are all available candidates assigned to another session at the same time slot?
        busy_cands = [
            c for c in avail_cands
            if (c.student_id, session_graph.time_slot_id) in student_assigned_slots
        ]

        if len(busy_cands) == len(avail_cands) and len(avail_cands) > 0:
            return (
                ConflictCategory.C,
                f"Category C: All {len(avail_cands)} eligible and available candidate(s) were assigned to other concurrent sessions at time slot {session_graph.day_of_week.value} Slot {session_graph.slot_index}."
            )

        # Otherwise, candidate was theoretically available, but solver left session unassigned
        # due to higher-tier optimization objectives
        return (
            ConflictCategory.E,
            "Category E: Optimization tradeoff: Session left unassigned to preserve higher-tier objectives (staffing/guide/domain/workload) across the timetable."
        )

    @classmethod
    def get_timetable_version(
        cls,
        db: Session,
        version_id: uuid.UUID,
    ) -> Optional[SchedulingRunResponse]:
        """Retrieves an existing timetable version with all assignments and diagnostic conflicts."""
        stmt = (
            select(TimetableVersion)
            .options(
                joinedload(TimetableVersion.assignments).joinedload(TimetableAssignment.session).joinedload(BTechLabSession.subject),
                joinedload(TimetableVersion.assignments).joinedload(TimetableAssignment.session).joinedload(BTechLabSession.laboratory),
                joinedload(TimetableVersion.assignments).joinedload(TimetableAssignment.session).joinedload(BTechLabSession.faculty),
                joinedload(TimetableVersion.assignments).joinedload(TimetableAssignment.session).joinedload(BTechLabSession.time_slot),
                joinedload(TimetableVersion.assignments).joinedload(TimetableAssignment.student),
                joinedload(TimetableVersion.conflicts).joinedload(TimetableConflict.session).joinedload(BTechLabSession.subject),
                joinedload(TimetableVersion.conflicts).joinedload(TimetableConflict.session).joinedload(BTechLabSession.laboratory),
                joinedload(TimetableVersion.conflicts).joinedload(TimetableConflict.session).joinedload(BTechLabSession.time_slot),
            )
            .where(TimetableVersion.id == version_id)
        )
        version = db.execute(stmt).unique().scalar_one_or_none()
        if not version:
            return None

        assignment_dtos = [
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
            for a in version.assignments
        ]

        conflict_dtos = [
            SchedulingConflictResult(
                conflict_id=c.id,
                session_id=c.session_id,
                subject_code=c.session.subject.code,
                day_of_week=c.session.time_slot.day_of_week,
                slot_index=c.session.time_slot.slot_index,
                laboratory_room=c.session.laboratory.room_number,
                conflict_category=c.conflict_category,
                diagnostic_message=c.diagnostic_message,
                evaluated_candidate_details=c.evaluated_candidate_details,
            )
            for c in version.conflicts
        ]

        return SchedulingRunResponse(
            version_id=version.id,
            version_tag=version.version_tag,
            status=version.status,
            solver_status=SolverStatusEnum.OPTIMAL if version.status == TimetableStatus.OPTIMIZED else SolverStatusEnum.UNKNOWN,
            total_sessions=version.total_sessions,
            assigned_sessions=version.assigned_sessions,
            unassigned_sessions=version.unassigned_sessions,
            total_execution_time_ms=version.execution_time_ms or 0,
            model_statistics=ModelStatistics(total_sessions=version.total_sessions),
            pass_results=[],
            assignments=assignment_dtos,
            conflicts=conflict_dtos,
        )
