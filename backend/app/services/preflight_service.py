from typing import Optional, Dict, Any, List
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.config import settings, CurricularYearPolicy
from backend.app.models.student import Student, DegreeProgram
from backend.app.models.session import BTechLabSession
from backend.app.models.timetable import ConflictCategory
from backend.app.schemas.eligibility import (
    PreflightReport,
    SessionCandidateGraph,
)
from backend.app.services.eligibility_service import EligibilityService
from backend.app.services.upstream_validation_service import UpstreamValidationService


class PreflightService:
    @classmethod
    def analyze(
        cls,
        db: Session,
        policy: Optional[CurricularYearPolicy] = None
    ) -> PreflightReport:
        """
        Executes a deterministic pre-flight feasibility analysis on the imported B.Tech dataset
        and TA candidate pool prior to mathematical optimization.
        """
        active_policy = policy or settings.CURRICULAR_YEAR_POLICY

        # 1. Evaluate Upstream Timetable Health
        upstream_res = UpstreamValidationService.validate_btech_schedule_sync(db, policy=active_policy)
        invalid_session_ids = set()
        if not upstream_res.success:
            # Collect sessions with violations
            for err in upstream_res.errors:
                # Upstream error flagged
                pass

        # 2. Build complete candidate graph
        candidate_graphs: List[SessionCandidateGraph] = EligibilityService.build_candidate_graph(db)

        # 3. Categorize sessions
        total_sessions = len(candidate_graphs)
        valid_sessions = 0
        invalid_sessions = 0
        sessions_with_available = 0
        cat_a_count = 0
        cat_b_count = 0
        cat_f_count = 0

        avail_candidate_counts: List[int] = []
        degree_distribution = {
            "mtech_eligible_1st_year_c_prog_sessions": 0,
            "phd_eligible_2nd_year_sessions": 0,
            "phd_eligible_3rd_year_sessions": 0,
            "phd_eligible_4th_year_sessions": 0,
            "other_unstaffable_sessions": 0,
        }

        for graph in candidate_graphs:
            avail_candidate_counts.append(graph.available_eligible_count)

            # Degree scope distribution
            if graph.canonical_btech_year == 1:
                degree_distribution["mtech_eligible_1st_year_c_prog_sessions"] += 1
            elif graph.canonical_btech_year == 2:
                degree_distribution["phd_eligible_2nd_year_sessions"] += 1
            elif graph.canonical_btech_year == 3:
                degree_distribution["phd_eligible_3rd_year_sessions"] += 1
            elif graph.canonical_btech_year == 4:
                degree_distribution["phd_eligible_4th_year_sessions"] += 1
            else:
                degree_distribution["other_unstaffable_sessions"] += 1

            # Diagnostic counting
            if not graph.is_active or graph.diagnostic_category == ConflictCategory.F:
                invalid_sessions += 1
                cat_f_count += 1
            else:
                valid_sessions += 1
                if graph.diagnostic_category == ConflictCategory.A:
                    cat_a_count += 1
                elif graph.diagnostic_category == ConflictCategory.B:
                    cat_b_count += 1
                elif graph.available_eligible_count > 0:
                    sessions_with_available += 1

        # 4. Student pool breakdown
        all_students = list(db.execute(select(Student)).scalars().all())
        total_students = len(all_students)
        mtech_students = sum(1 for s in all_students if s.degree_program == DegreeProgram.MTECH)
        phd_students = sum(1 for s in all_students if s.degree_program == DegreeProgram.PHD)
        active_students = sum(1 for s in all_students if s.is_eligible)
        inactive_students = total_students - active_students

        candidate_pool_summary = {
            "total_students": total_students,
            "mtech_students": mtech_students,
            "phd_students": phd_students,
            "active_students": active_students,
            "inactive_students": inactive_students,
            "min_available_candidates_per_session": min(avail_candidate_counts) if avail_candidate_counts else 0,
            "max_available_candidates_per_session": max(avail_candidate_counts) if avail_candidate_counts else 0,
            "avg_available_candidates_per_session": round(sum(avail_candidate_counts) / len(avail_candidate_counts), 2) if avail_candidate_counts else 0.0,
        }

        return PreflightReport(
            total_sessions=total_sessions,
            valid_sessions=valid_sessions,
            invalid_sessions=invalid_sessions,
            sessions_with_available_candidates=sessions_with_available,
            category_a_sessions=cat_a_count,
            category_b_sessions=cat_b_count,
            category_f_sessions=cat_f_count,
            candidate_pool_summary=candidate_pool_summary,
            degree_scope_distribution=degree_distribution,
            session_candidate_summaries=candidate_graphs,
        )

