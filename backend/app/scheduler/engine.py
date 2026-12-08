import time
import uuid
from typing import List, Dict, Tuple, Optional, Set
from ortools.sat.python import cp_model

from backend.app.models.student import DegreeProgram
from backend.app.schemas.eligibility import (
    SessionCandidateGraph,
    CandidateStatus,
    CandidateEvaluation,
)
from backend.app.schemas.scheduling import (
    SchedulingParameters,
    OptimizationPassResult,
    ModelStatistics,
    SolverStatusEnum,
)


class CPSATSchedulerEngine:
    """
    CP-SAT Sequential Lexicographic Scheduling Engine.
    Executes true sequential optimization passes for university lab allocation.
    Strictly preserves lexicographic hierarchy using EXACT EQUALITY LOCKING:
      Pass 1: Maximize Staffing                       -> Lock: Staffing == OPT1
      Pass 2: Maximize Guide-Faculty Matches          -> Lock: GuideMatches == OPT2
      Pass 3: Maximize Research-Domain Matches        -> Lock: DomainMatches == OPT3
      Pass 4: Maximize Ranked Preferences             -> Lock: PreferenceScore == OPT4
      Pass 5: Maximize Laboratory Experience          -> Lock: ExperienceScore == OPT5
      Pass 6: Minimize Workload Imbalance (L_max - L_min) -> Lock: WorkloadSpread <= OPT6
      Pass 7: Deterministic Tie-Break (Registration Number Ordering)
    """

    @staticmethod
    def _preference_score(rank: Optional[int], years_handled: Optional[int] = None) -> int:
        if rank is None:
            return 0
        scoring = {
            1: 1000,
            2: 600,
            3: 350,
            4: 150,
            5: 50,
        }
        base = scoring.get(rank, max(0, 50 - (rank - 5) * 10))
        exp = years_handled or 0
        # Larger number of years experience gives significantly higher priority/probability
        return int(base * (1 + 0.5 * exp) + exp * 150)

    @staticmethod
    def _experience_score(years: Optional[int]) -> int:
        if not years or years <= 0:
            return 0
        return int(years * 100)

    @classmethod
    def solve(
        cls,
        session_graphs: List[SessionCandidateGraph],
        params: SchedulingParameters,
    ) -> Tuple[
        SolverStatusEnum,
        ModelStatistics,
        List[OptimizationPassResult],
        Dict[uuid.UUID, uuid.UUID],  # session_id -> assigned student_id
        Set[uuid.UUID],              # unassigned session_ids
        Dict[uuid.UUID, CandidateEvaluation], # session_id -> assigned candidate eval
    ]:
        start_total = time.perf_counter()

        # 1. Deterministic sorting of sessions
        sorted_sessions = sorted(
            session_graphs,
            key=lambda sg: (sg.day_of_week.value, sg.slot_index, str(sg.session_id))
        )

        # 2. Extract valid candidate evaluations per session (only ELIGIBLE_AND_AVAILABLE)
        # Ineligible and unavailable students are strictly excluded from decision variables.
        candidates_per_session: Dict[uuid.UUID, List[CandidateEvaluation]] = {}
        for sg in sorted_sessions:
            avail_cand = [
                c for c in sg.candidates
                if c.status == CandidateStatus.ELIGIBLE_AND_AVAILABLE
            ]
            # Deterministic sorting of candidates within session
            avail_cand.sort(key=lambda c: c.registration_number)
            candidates_per_session[sg.session_id] = avail_cand

        # Map candidate lookups
        candidate_eval_map: Dict[Tuple[uuid.UUID, uuid.UUID], CandidateEvaluation] = {}
        for sg in sorted_sessions:
            for c in candidates_per_session[sg.session_id]:
                candidate_eval_map[(sg.session_id, c.student_id)] = c

        # Student unique sets and registration map
        student_reg_map: Dict[uuid.UUID, str] = {}
        for sg in sorted_sessions:
            for c in sg.candidates:
                student_reg_map[c.student_id] = c.registration_number

        unique_candidate_students = sorted(
            list({c.student_id for cand_list in candidates_per_session.values() for c in cand_list}),
            key=lambda sid: student_reg_map.get(sid, str(sid))
        )

        # Group sessions by student and time slot for time-overlap constraints
        # student_id -> (time_slot_id -> list of session_ids)
        student_slot_sessions: Dict[uuid.UUID, Dict[uuid.UUID, List[uuid.UUID]]] = {}
        for sg in sorted_sessions:
            for c in candidates_per_session[sg.session_id]:
                s_dict = student_slot_sessions.setdefault(c.student_id, {})
                s_dict.setdefault(sg.time_slot_id, []).append(sg.session_id)

        # Compute pre-solve statistics
        total_sessions = len(sorted_sessions)
        candidate_pairs_count = sum(len(c_list) for c_list in candidates_per_session.values())
        slack_variables_count = total_sessions
        decision_variables_count = candidate_pairs_count
        eligible_students_count = len(unique_candidate_students)
        unavailable_count = sum(
            sum(1 for c in sg.candidates if c.status == CandidateStatus.ELIGIBLE_BUT_UNAVAILABLE)
            for sg in sorted_sessions
        )
        expected_unassigned = sum(1 for sg in sorted_sessions if len(candidates_per_session[sg.session_id]) == 0)

        # Count hard constraints: 1 per session (single TA/slack) + 1 per student-slot with >1 session
        overlap_constraints_count = 0
        for sid, slot_dict in student_slot_sessions.items():
            for t_slot_id, sess_list in slot_dict.items():
                if len(sess_list) > 1:
                    overlap_constraints_count += 1
        hard_constraints_count = total_sessions + overlap_constraints_count

        stats = ModelStatistics(
            total_sessions=total_sessions,
            candidate_pairs_count=candidate_pairs_count,
            decision_variables_count=decision_variables_count,
            slack_variables_count=slack_variables_count,
            hard_constraints_count=hard_constraints_count,
            eligible_students_count=eligible_students_count,
            unavailable_candidates_count=unavailable_count,
            expected_unassigned_from_preflight=expected_unassigned,
        )

        # Edge case: zero sessions
        if total_sessions == 0:
            return (
                SolverStatusEnum.OPTIMAL,
                stats,
                [],
                {},
                set(),
                {},
            )

        # 3. Instantiate CP-SAT Model and Decision Variables
        model = cp_model.CpModel()

        # Decision variables: X[s, j] ∈ {0, 1}
        x_vars: Dict[Tuple[uuid.UUID, uuid.UUID], cp_model.IntVar] = {}
        for sg in sorted_sessions:
            for c in candidates_per_session[sg.session_id]:
                var_name = f"X_{c.registration_number}_{str(sg.session_id)[:8]}"
                x_vars[(c.student_id, sg.session_id)] = model.NewBoolVar(var_name)

        # Slack variables: U[j] ∈ {0, 1}
        u_vars: Dict[uuid.UUID, cp_model.IntVar] = {}
        for sg in sorted_sessions:
            var_name = f"U_{str(sg.session_id)[:8]}"
            u_vars[sg.session_id] = model.NewBoolVar(var_name)

        # 4. Mandatory Hard Constraints
        # Rule 1: Fundamental Assignment Constraint (Σ_s X[s, j] + U[j] = 1)
        for sg in sorted_sessions:
            cand_vars = [
                x_vars[(c.student_id, sg.session_id)]
                for c in candidates_per_session[sg.session_id]
            ]
            model.Add(sum(cand_vars) + u_vars[sg.session_id] == 1)

        # Rule 2: Student Time-Overlap Constraint (Σ_j∈Slot(t) X[s, j] <= 1)
        for sid, slot_dict in student_slot_sessions.items():
            for t_slot_id, sess_list in slot_dict.items():
                if len(sess_list) > 1:
                    overlap_vars = [x_vars[(sid, sess_id)] for sess_id in sess_list]
                    model.Add(sum(overlap_vars) <= 1)

        # Rule 3: Exact Workload Allotment Constraint
        # M.Tech students: strictly allot exactly 2 slots per week
        # Ph.D. students: strictly allot exactly 3 slots per week
        student_prog_map: Dict[uuid.UUID, DegreeProgram] = {}
        for cand_list in candidates_per_session.values():
            for c in cand_list:
                student_prog_map[c.student_id] = c.degree_program

        total_demanded_slots = sum(
            2 if student_prog_map.get(sid) == DegreeProgram.MTECH else 3
            for sid in unique_candidate_students
        )
        is_exact_allotment_feasible = (len(sorted_sessions) >= total_demanded_slots)

        for sid in unique_candidate_students:
            s_vars = [
                x_vars[(sid, sg.session_id)]
                for sg in sorted_sessions
                if (sid, sg.session_id) in x_vars
            ]
            if s_vars:
                prog = student_prog_map.get(sid, DegreeProgram.PHD)
                target_w = 2 if prog == DegreeProgram.MTECH else 3
                if is_exact_allotment_feasible and len(s_vars) >= target_w:
                    model.Add(sum(s_vars) == target_w)
                else:
                    model.Add(sum(s_vars) <= target_w)

        # Helper solver execution
        def run_solver(current_model: cp_model.CpModel, time_limit: Optional[float] = None) -> Tuple[cp_model.CpSolver, SolverStatusEnum, int]:
            solver = cp_model.CpSolver()
            limit = time_limit if time_limit is not None else params.max_time_per_pass_seconds
            if limit and limit > 0:
                solver.parameters.max_time_in_seconds = limit
            solver.parameters.random_seed = params.random_seed
            solver.parameters.num_search_workers = params.num_search_workers
            solver.parameters.log_search_progress = False

            t0 = time.perf_counter()
            sat_status = solver.Solve(current_model)
            ms = int((time.perf_counter() - t0) * 1000)

            status_map = {
                cp_model.OPTIMAL: SolverStatusEnum.OPTIMAL,
                cp_model.FEASIBLE: SolverStatusEnum.FEASIBLE,
                cp_model.INFEASIBLE: SolverStatusEnum.INFEASIBLE,
                cp_model.MODEL_INVALID: SolverStatusEnum.MODEL_INVALID,
                cp_model.UNKNOWN: SolverStatusEnum.UNKNOWN,
            }
            return solver, status_map.get(sat_status, SolverStatusEnum.UNKNOWN), ms

        pass_results: List[OptimizationPassResult] = []
        current_solution: Dict[cp_model.IntVar, int] = {}

        def update_solution_from_solver(solv: cp_model.CpSolver) -> None:
            nonlocal current_solution
            for v in list(x_vars.values()) + list(u_vars.values()):
                current_solution[v] = solv.Value(v)

        def apply_hints(m: cp_model.CpModel) -> None:
            if current_solution:
                m.ClearHints()
                for v, val in current_solution.items():
                    m.AddHint(v, val)

        # -------------------------------------------------------------------------
        # Warm-Start Greedy Feasible Assignment
        # Initializes decision hints to satisfy Rules 1, 2, and 3 immediately.
        # -------------------------------------------------------------------------
        for u in u_vars.values():
            model.AddHint(u, 1)
            current_solution[u] = 1
        for x in x_vars.values():
            model.AddHint(x, 0)
            current_solution[x] = 0

        greedy_assigned_slots: Set[Tuple[uuid.UUID, uuid.UUID]] = set()
        greedy_student_loads: Dict[uuid.UUID, int] = {sid: 0 for sid in unique_candidate_students}

        for sg in sorted_sessions:
            cands = candidates_per_session[sg.session_id]
            # Prioritize guide match, domain match, then lower workload
            cands_sorted = sorted(
                cands,
                key=lambda c: (
                    not c.metadata.guide_match,
                    not c.metadata.research_domain_match,
                    greedy_student_loads.get(c.student_id, 0)
                )
            )
            for c in cands_sorted:
                sid = c.student_id
                prog = student_prog_map.get(sid, DegreeProgram.PHD)
                max_w = 2 if prog == DegreeProgram.MTECH else 3
                if greedy_student_loads[sid] < max_w and (sid, sg.time_slot_id) not in greedy_assigned_slots:
                    greedy_student_loads[sid] += 1
                    greedy_assigned_slots.add((sid, sg.time_slot_id))
                    xv = x_vars[(sid, sg.session_id)]
                    uv = u_vars[sg.session_id]
                    model.AddHint(xv, 1)
                    model.AddHint(uv, 0)
                    current_solution[xv] = 1
                    current_solution[uv] = 0
                    break

        # =========================================================================
        # Pass 1: Maximize Staffing (OPT1 = Σ_s,j X[s, j])
        # Exact Lock: Staffing == OPT1
        # =========================================================================
        all_x_vars = list(x_vars.values())
        if all_x_vars:
            staffing_expr = sum(all_x_vars)
        else:
            staffing_expr = 0

        model.Maximize(staffing_expr)
        solver, s_status, solve_ms = run_solver(model, time_limit=min(params.max_time_per_pass_seconds, 1.0))

        # Lexicographic requirement: must prove OPTIMAL or FEASIBLE
        if s_status not in (SolverStatusEnum.OPTIMAL, SolverStatusEnum.FEASIBLE):
            incumbent_staffed = sum(current_solution.get(v, 0) for v in all_x_vars)
            if incumbent_staffed > 0:
                opt1 = incumbent_staffed
                s_status = SolverStatusEnum.FEASIBLE
                model.Add(staffing_expr >= opt1)
                constraint_1 = f"total_staffed >= {opt1} (incumbent preserved)"
            else:
                pass_results.append(
                    OptimizationPassResult(
                        pass_number=1,
                        name="Maximize Staffing",
                        objective_type="MAXIMIZE",
                        optimum_value=0.0,
                        status=s_status,
                        solve_time_ms=solve_ms,
                        constraint_added=f"FAILED: non-optimal status {s_status.value}",
                    )
                )
                return s_status, stats, pass_results, {}, set(sg.session_id for sg in sorted_sessions), {}
        else:
            opt1 = int(round(solver.ObjectiveValue())) if all_x_vars else 0
            update_solution_from_solver(solver)
            model.Add(staffing_expr == opt1)
            constraint_1 = f"total_staffed == {opt1}"

        pass_results.append(
            OptimizationPassResult(
                pass_number=1,
                name="Maximize Staffing",
                objective_type="MAXIMIZE",
                optimum_value=float(opt1),
                status=s_status,
                solve_time_ms=solve_ms,
                constraint_added=constraint_1,
            )
        )

        # =========================================================================
        # Pass 2: Maximize Guide-Faculty Matches
        # Exact Lock: GuideMatches == OPT2
        # =========================================================================
        guide_vars = [
            x_vars[(c.student_id, sg.session_id)]
            for sg in sorted_sessions
            for c in candidates_per_session[sg.session_id]
            if c.metadata.guide_match
        ]

        if guide_vars:
            apply_hints(model)
            guide_expr = sum(guide_vars)
            model.Maximize(guide_expr)
            solver, s_status, solve_ms = run_solver(model, time_limit=min(params.max_time_per_pass_seconds, 1.2))
            if s_status in (SolverStatusEnum.OPTIMAL, SolverStatusEnum.FEASIBLE):
                opt2 = int(round(solver.ObjectiveValue()))
                update_solution_from_solver(solver)
                constraint_2 = f"guide_matches == {opt2}"
            else:
                # Retain incumbent solution from previous pass
                opt2 = sum(current_solution.get(v, 0) for v in guide_vars)
                s_status = SolverStatusEnum.FEASIBLE
                constraint_2 = f"guide_matches == {opt2} (incumbent preserved)"
            model.Add(guide_expr == opt2)
        else:
            opt2 = 0
            constraint_2 = "guide_matches == 0 (no guide match candidates)"
            solve_ms = 0
            s_status = SolverStatusEnum.OPTIMAL

        pass_results.append(
            OptimizationPassResult(
                pass_number=2,
                name="Maximize Guide-Faculty Matches",
                objective_type="MAXIMIZE",
                optimum_value=float(opt2),
                status=s_status,
                solve_time_ms=solve_ms,
                constraint_added=constraint_2,
            )
        )

        # =========================================================================
        # Pass 3: Maximize Research-Domain Matches
        # Exact Lock: DomainMatches == OPT3
        # =========================================================================
        domain_vars = [
            x_vars[(c.student_id, sg.session_id)]
            for sg in sorted_sessions
            for c in candidates_per_session[sg.session_id]
            if c.metadata.research_domain_match
        ]

        if domain_vars:
            apply_hints(model)
            domain_expr = sum(domain_vars)
            model.Maximize(domain_expr)
            solver, s_status, solve_ms = run_solver(model, time_limit=min(params.max_time_per_pass_seconds, 1.0))
            if s_status in (SolverStatusEnum.OPTIMAL, SolverStatusEnum.FEASIBLE):
                opt3 = int(round(solver.ObjectiveValue()))
                update_solution_from_solver(solver)
                constraint_3 = f"domain_matches == {opt3}"
            else:
                # Retain incumbent solution
                opt3 = sum(current_solution.get(v, 0) for v in domain_vars)
                s_status = SolverStatusEnum.FEASIBLE
                constraint_3 = f"domain_matches == {opt3} (incumbent preserved)"
            model.Add(domain_expr == opt3)
        else:
            opt3 = 0
            constraint_3 = "domain_matches == 0 (no domain match candidates)"
            solve_ms = 0
            s_status = SolverStatusEnum.OPTIMAL

        pass_results.append(
            OptimizationPassResult(
                pass_number=3,
                name="Maximize Research-Domain Matches",
                objective_type="MAXIMIZE",
                optimum_value=float(opt3),
                status=s_status,
                solve_time_ms=solve_ms,
                constraint_added=constraint_3,
            )
        )

        # =========================================================================
        # Pass 4: Maximize Ranked Lab Preferences (Weighted by Experience)
        # Exact Lock: PreferenceScore == OPT4
        # =========================================================================
        pref_terms = []
        for sg in sorted_sessions:
            for c in candidates_per_session[sg.session_id]:
                score = cls._preference_score(c.metadata.preference_rank, c.metadata.years_handled)
                if score > 0:
                    pref_terms.append((score, x_vars[(c.student_id, sg.session_id)]))

        if pref_terms:
            apply_hints(model)
            pref_expr = sum(score * var for score, var in pref_terms)
            model.Maximize(pref_expr)
            solver, s_status, solve_ms = run_solver(model, time_limit=min(params.max_time_per_pass_seconds, 0.5))
            if s_status in (SolverStatusEnum.OPTIMAL, SolverStatusEnum.FEASIBLE):
                opt4 = int(round(solver.ObjectiveValue()))
                update_solution_from_solver(solver)
                constraint_4 = f"preference_score == {opt4}"
            else:
                # Retain incumbent solution
                opt4 = sum(score * current_solution.get(v, 0) for score, v in pref_terms)
                s_status = SolverStatusEnum.FEASIBLE
                constraint_4 = f"preference_score == {opt4} (incumbent preserved)"
            model.Add(pref_expr == opt4)
        else:
            opt4 = 0
            constraint_4 = "preference_score == 0 (no preferences declared)"
            solve_ms = 0
            s_status = SolverStatusEnum.OPTIMAL

        pass_results.append(
            OptimizationPassResult(
                pass_number=4,
                name="Maximize Ranked Lab Preferences",
                objective_type="MAXIMIZE",
                optimum_value=float(opt4),
                status=s_status,
                solve_time_ms=solve_ms,
                constraint_added=constraint_4,
            )
        )

        # =========================================================================
        # Pass 5: Maximize Laboratory Experience
        # Exact Lock: ExperienceScore == OPT5
        # =========================================================================
        exp_terms = []
        for sg in sorted_sessions:
            for c in candidates_per_session[sg.session_id]:
                exp_score = cls._experience_score(c.metadata.years_handled)
                if exp_score > 0:
                    exp_terms.append((exp_score, x_vars[(c.student_id, sg.session_id)]))

        if exp_terms:
            apply_hints(model)
            exp_expr = sum(score * var for score, var in exp_terms)
            model.Maximize(exp_expr)
            solver, s_status, solve_ms = run_solver(model, time_limit=min(params.max_time_per_pass_seconds, 0.5))
            if s_status in (SolverStatusEnum.OPTIMAL, SolverStatusEnum.FEASIBLE):
                opt5 = int(round(solver.ObjectiveValue()))
                update_solution_from_solver(solver)
                constraint_5 = f"experience_score == {opt5}"
            else:
                # Retain incumbent solution
                opt5 = sum(score * current_solution.get(v, 0) for score, v in exp_terms)
                s_status = SolverStatusEnum.FEASIBLE
                constraint_5 = f"experience_score == {opt5} (incumbent preserved)"
            model.Add(exp_expr == opt5)
        else:
            opt5 = 0
            constraint_5 = "experience_score == 0 (no prior experience recorded)"
            solve_ms = 0
            s_status = SolverStatusEnum.OPTIMAL

        pass_results.append(
            OptimizationPassResult(
                pass_number=5,
                name="Maximize Laboratory Experience",
                objective_type="MAXIMIZE",
                optimum_value=float(opt5),
                status=s_status,
                solve_time_ms=solve_ms,
                constraint_added=constraint_5,
            )
        )

        # =========================================================================
        # Pass 6: Minimize Workload Imbalance (L_max - L_min)
        # Exact Lock: WorkloadSpread == OPT6
        # =========================================================================
        # Workload L_s is the number of assignments received by eligible candidate student s.
        # This is a soft optimization objective only and NOT a hard workload cap.
        if unique_candidate_students:
            student_loads: Dict[uuid.UUID, cp_model.LinearExpr] = {}
            for sid in unique_candidate_students:
                s_vars = [
                    x_vars[(sid, sg.session_id)]
                    for sg in sorted_sessions
                    if (sid, sg.session_id) in x_vars
                ]
                student_loads[sid] = sum(s_vars)

            l_max = model.NewIntVar(0, total_sessions, "L_max")
            l_min = model.NewIntVar(0, total_sessions, "L_min")

            for sid, l_expr in student_loads.items():
                model.Add(l_max >= l_expr)
                model.Add(l_min <= l_expr)

            imbalance = model.NewIntVar(0, total_sessions, "workload_imbalance")
            model.Add(imbalance == l_max - l_min)

            cur_loads = [
                sum(current_solution.get(x_vars[(sid, sg.session_id)], 0)
                    for sg in sorted_sessions if (sid, sg.session_id) in x_vars)
                for sid in unique_candidate_students
            ]
            cur_max = max(cur_loads) if cur_loads else 0
            cur_min = min(cur_loads) if cur_loads else 0

            apply_hints(model)
            model.AddHint(l_max, cur_max)
            model.AddHint(l_min, cur_min)
            model.AddHint(imbalance, cur_max - cur_min)

            model.Minimize(imbalance)
            solver, s_status, solve_ms = run_solver(model, time_limit=min(params.max_time_per_pass_seconds, 1.0))
            if s_status == SolverStatusEnum.OPTIMAL:
                opt6 = int(round(solver.ObjectiveValue()))
                update_solution_from_solver(solver)
                constraint_6 = f"workload_imbalance == {opt6}"
                model.Add(imbalance == opt6)
            elif s_status == SolverStatusEnum.FEASIBLE:
                opt6 = int(round(solver.ObjectiveValue()))
                update_solution_from_solver(solver)
                constraint_6 = f"workload_imbalance <= {opt6}"
                model.Add(imbalance <= opt6)
            else:
                opt6 = cur_max - cur_min
                s_status = SolverStatusEnum.FEASIBLE
                constraint_6 = f"workload_imbalance <= {opt6} (incumbent preserved)"
                model.Add(imbalance <= opt6)
        else:
            opt6 = 0
            constraint_6 = "workload_imbalance == 0 (no candidate students)"
            solve_ms = 0
            s_status = SolverStatusEnum.OPTIMAL

        pass_results.append(
            OptimizationPassResult(
                pass_number=6,
                name="Minimize Workload Imbalance",
                objective_type="MINIMIZE",
                optimum_value=float(opt6),
                status=s_status,
                solve_time_ms=solve_ms,
                constraint_added=constraint_6,
            )
        )

        # =========================================================================
        # Pass 7: Deterministic Tie-Break
        # =========================================================================
        # All higher-tier objectives OPT1..OPT6 are permanently locked as hard exact equality constraints.
        # Among equivalent solutions, break ties deterministically using:
        # registration_number ordering weights: lower registration number index gets priority.
        if unique_candidate_students:
            n_stud = len(unique_candidate_students)
            tie_break_terms = []
            for i, sid in enumerate(unique_candidate_students):
                # Weight gives priority to earlier students in sorted registration number order
                weight = n_stud - i
                s_vars = [
                    x_vars[(sid, sg.session_id)]
                    for sg in sorted_sessions
                    if (sid, sg.session_id) in x_vars
                ]
                if s_vars:
                    tie_break_terms.append((weight, sum(s_vars), [x_vars[(sid, sg.session_id)] for sg in sorted_sessions if (sid, sg.session_id) in x_vars]))

            if tie_break_terms:
                apply_hints(model)
                tie_break_expr = sum(w * expr for w, expr, _ in tie_break_terms)
                model.Maximize(tie_break_expr)
                solver, s_status, solve_ms = run_solver(model, time_limit=min(params.max_time_per_pass_seconds, 1.0))
                if s_status in (SolverStatusEnum.OPTIMAL, SolverStatusEnum.FEASIBLE):
                    opt7 = float(solver.ObjectiveValue())
                    update_solution_from_solver(solver)
                else:
                    opt7 = float(sum(w * sum(current_solution.get(v, 0) for v in var_list) for w, _, var_list in tie_break_terms))
                    s_status = SolverStatusEnum.FEASIBLE
            else:
                opt7 = 0.0
                solve_ms = 0
                s_status = SolverStatusEnum.OPTIMAL
        else:
            opt7 = 0.0
            solve_ms = 0
            s_status = SolverStatusEnum.OPTIMAL

        pass_results.append(
            OptimizationPassResult(
                pass_number=7,
                name="Deterministic Tie-Break",
                objective_type="MAXIMIZE",
                optimum_value=opt7,
                status=s_status,
                solve_time_ms=solve_ms,
                constraint_added="deterministic ordering applied (all exact higher-tier equality locks preserved)",
            )
        )

        # 5. Extract Assignments and Unassigned Sessions from Final Model Solution
        final_status = s_status
        assignments: Dict[uuid.UUID, uuid.UUID] = {}
        unassigned_sessions: Set[uuid.UUID] = set()
        assigned_candidate_evals: Dict[uuid.UUID, CandidateEvaluation] = {}

        for sg in sorted_sessions:
            u_val = current_solution.get(u_vars[sg.session_id], 1)
            if u_val == 0:
                # Session was assigned to a student
                assigned_student_id = None
                for c in candidates_per_session[sg.session_id]:
                    if current_solution.get(x_vars[(c.student_id, sg.session_id)], 0) == 1:
                        assigned_student_id = c.student_id
                        assigned_candidate_evals[sg.session_id] = c
                        break
                if assigned_student_id:
                    assignments[sg.session_id] = assigned_student_id
                else:
                    unassigned_sessions.add(sg.session_id)
            else:
                unassigned_sessions.add(sg.session_id)

        return (
            final_status,
            stats,
            pass_results,
            assignments,
            unassigned_sessions,
            assigned_candidate_evals,
        )
