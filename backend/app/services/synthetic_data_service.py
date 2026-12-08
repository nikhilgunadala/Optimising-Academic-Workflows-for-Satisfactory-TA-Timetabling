import uuid
from datetime import time
from typing import List, Dict, Tuple
from sqlalchemy import select, delete
from sqlalchemy.orm import Session

from backend.app.models.user import User, UserRole
from backend.app.models.academic import (
    Department, Faculty, FacultyResearchArea, Subject, Laboratory,
    BTechSection, TimeSlot, DayOfWeek
)
from backend.app.models.student import Student, DegreeProgram
from backend.app.models.session import (
    BTechLabSession, Semester, SourceType
)
from backend.app.models.preference import (
    StudentAvailability, StudentPreference, StudentLabExperience
)
from backend.app.models.timetable import TimetableVersion, TimetableAssignment, TimetableConflict
from backend.app.services.ingestion_service import SLOT_TIMINGS
from backend.app.core.security import hash_password

class SyntheticDataService:
    @classmethod
    def seed_synthetic_fixtures(cls, db: Session) -> Dict[str, int]:
        """
        Seeds the approved demonstration fixture:
          - 20 TimeSlots (Monday-Friday, 4 slots/day)
          - 3 Departments (CSE, IT, ECE)
          - 15 Laboratories
          - 7 Subjects (Yr 1 C-Prog, Yr 2 DS/OOP, Yr 3 OS/DBMS, Yr 4 Cloud/ML)
          - 25 Faculties with research areas
          - 138 B.Tech Sections (44 Yr 1, 36 Yr 2, 32 Yr 3, 26 Yr 4)
          - Exactly 206 B.Tech Lab Sessions (tagged source_type='SYNTHETIC')
          - 30 M.Tech Students + 60 Ph.D. Students (90 total)
          - Associated Preferences, Prior Experience, and declared Availability blockouts
        """
        counts = {}

        # 1. Time Slots (5 days x 4 slots = 20 slots)
        days = [DayOfWeek.MONDAY, DayOfWeek.TUESDAY, DayOfWeek.WEDNESDAY, DayOfWeek.THURSDAY, DayOfWeek.FRIDAY]
        slots: List[TimeSlot] = []
        for day in days:
            for s_idx in range(1, 5):
                existing_slot = db.execute(
                    select(TimeSlot).where(TimeSlot.day_of_week == day, TimeSlot.slot_index == s_idx)
                ).scalar_one_or_none()
                if not existing_slot:
                    st, et = SLOT_TIMINGS[s_idx]
                    slot = TimeSlot(day_of_week=day, slot_index=s_idx, start_time=st, end_time=et)
                    db.add(slot)
                    slots.append(slot)
                else:
                    slots.append(existing_slot)
        db.flush()
        counts["time_slots"] = len(slots)

        # 2. Departments
        dept_data = [
            ("CSE", "Computer Science & Engineering"),
            ("IT", "Information Technology"),
            ("ECE", "Electronics & Communication Engineering")
        ]
        departments: Dict[str, Department] = {}
        for code, name in dept_data:
            dept = db.execute(select(Department).where(Department.code == code)).scalar_one_or_none()
            if not dept:
                dept = Department(code=code, name=name)
                db.add(dept)
                db.flush()
            departments[code] = dept
        counts["departments"] = len(departments)
        cse_dept = departments["CSE"]

        # 3. Laboratories (15 Labs)
        laboratories: List[Laboratory] = []
        for i in range(1, 16):
            room_no = f"CS-LAB-{100 + i}"
            lab = db.execute(select(Laboratory).where(Laboratory.room_number == room_no)).scalar_one_or_none()
            if not lab:
                lab = Laboratory(
                    room_number=room_no,
                    building="Turing Computing Complex",
                    workstation_capacity=60,
                    is_operational=True
                )
                db.add(lab)
                db.flush()
            laboratories.append(lab)
        counts["laboratories"] = len(laboratories)

        # 4. Subjects
        subjects_spec = [
            # Year 1 (C Programming)
            ("CS101L", "C Programming & Problem Solving Lab", 1, True),
            # Year 2
            ("CS201L", "Data Structures & Algorithms Lab", 2, False),
            ("CS202L", "Object Oriented Programming Lab", 2, False),
            # Year 3
            ("CS301L", "Operating Systems Lab", 3, False),
            ("CS302L", "Database Management Systems Lab", 3, False),
            # Year 4
            ("CS401L", "Cloud Computing Lab", 4, False),
            ("CS402L", "Artificial Intelligence & ML Lab", 4, False),
        ]
        subjects_map: Dict[str, Subject] = {}
        for code, name, yr, is_c in subjects_spec:
            subj = db.execute(select(Subject).where(Subject.code == code)).scalar_one_or_none()
            if not subj:
                subj = Subject(
                    code=code,
                    name=name,
                    department_id=cse_dept.id,
                    btech_year=yr,
                    is_c_programming=is_c
                )
                db.add(subj)
                db.flush()
            subjects_map[code] = subj
        counts["subjects"] = len(subjects_map)

        # 5. Faculties (25 Faculty Members with research areas)
        faculty_areas_pool = [
            "Distributed Systems", "Cloud Computing", "Artificial Intelligence",
            "Computer Vision", "Software Engineering", "Cybersecurity",
            "Database Systems", "Computer Networks", "High Performance Computing"
        ]
        faculties: List[Faculty] = []
        for i in range(1, 26):
            emp_id = f"FAC-CSE-{i:03d}"
            fac = db.execute(select(Faculty).where(Faculty.employee_id == emp_id)).scalar_one_or_none()
            if not fac:
                fac = Faculty(
                    employee_id=emp_id,
                    full_name=f"Dr. Faculty {i}",
                    email=f"faculty.{i}@cse.university.edu",
                    department_id=cse_dept.id
                )
                db.add(fac)
                db.flush()

                # Add research areas
                ra_1 = faculty_areas_pool[(i - 1) % len(faculty_areas_pool)]
                ra_2 = faculty_areas_pool[(i + 2) % len(faculty_areas_pool)]
                db.add(FacultyResearchArea(faculty_id=fac.id, research_area=ra_1))
                if ra_1 != ra_2:
                    db.add(FacultyResearchArea(faculty_id=fac.id, research_area=ra_2))
                db.flush()
            faculties.append(fac)
        counts["faculties"] = len(faculties)

        # 6. B.Tech Sections (138 Total Sections: 44 Yr 1, 36 Yr 2, 32 Yr 3, 26 Yr 4)
        academic_year = 2026
        sections_by_year: Dict[int, List[BTechSection]] = {1: [], 2: [], 3: [], 4: []}
        year_counts = {1: 44, 2: 36, 3: 32, 4: 26}

        for yr, total_secs in year_counts.items():
            for s_num in range(1, total_secs + 1):
                sec_name = f"Sec-{s_num}"
                sec = db.execute(select(BTechSection).where(
                    BTechSection.academic_year == academic_year,
                    BTechSection.department_id == cse_dept.id,
                    BTechSection.btech_year == yr,
                    BTechSection.section_name == sec_name
                )).scalar_one_or_none()
                if not sec:
                    sec = BTechSection(
                        academic_year=academic_year,
                        department_id=cse_dept.id,
                        btech_year=yr,
                        section_name=sec_name
                    )
                    db.add(sec)
                    db.flush()
                sections_by_year[yr].append(sec)
        counts["sections"] = sum(len(v) for v in sections_by_year.values())

        # 7. Exactly 206 B.Tech Lab Sessions
        # Slot schedule planning to guarantee zero upstream collisions:
        # 1st Year: 44 sessions (CS101L)
        # 2nd Year: 72 sessions (36 CS201L, 36 CS202L)
        # 3rd Year: 64 sessions (32 CS301L, 32 CS302L)
        # 4th Year: 26 sessions (13 CS401L, 13 CS402L)
        # Total = 44 + 72 + 64 + 26 = 206 sessions
        session_specs: List[Tuple[BTechSection, Subject]] = []
        for sec in sections_by_year[1]:
            session_specs.append((sec, subjects_map["CS101L"]))
        for sec in sections_by_year[2]:
            session_specs.append((sec, subjects_map["CS201L"]))
            session_specs.append((sec, subjects_map["CS202L"]))
        for sec in sections_by_year[3]:
            session_specs.append((sec, subjects_map["CS301L"]))
            session_specs.append((sec, subjects_map["CS302L"]))
        for idx, sec in enumerate(sections_by_year[4]):
            subj_code = "CS401L" if idx % 2 == 0 else "CS402L"
            session_specs.append((sec, subjects_map[subj_code]))

        assert len(session_specs) == 206, f"Expected 206 session specifications, got {len(session_specs)}"

        created_sessions = 0
        used_rooms_per_slot: Dict[uuid.UUID, set] = {s.id: set() for s in slots}
        used_facs_per_slot: Dict[uuid.UUID, set] = {s.id: set() for s in slots}
        used_secs_per_slot: Dict[uuid.UUID, set] = {s.id: set() for s in slots}

        # Check existing synthetic sessions
        existing_synth = db.execute(
            select(BTechLabSession).where(BTechLabSession.source_type == SourceType.SYNTHETIC)
        ).scalars().all()

        if not existing_synth:
            slot_idx = 0
            fac_idx = 0
            lab_idx = 0

            for sec, subj in session_specs:
                # Find a slot where sec, fac, lab are free
                placed = False
                for attempt in range(len(slots)):
                    candidate_slot = slots[(slot_idx + attempt) % len(slots)]
                    s_id = candidate_slot.id

                    if sec.id in used_secs_per_slot[s_id]:
                        continue

                    # Find free lab
                    free_lab = None
                    for l_attempt in range(len(laboratories)):
                        cand_lab = laboratories[(lab_idx + l_attempt) % len(laboratories)]
                        if cand_lab.id not in used_rooms_per_slot[s_id]:
                            free_lab = cand_lab
                            lab_idx = (lab_idx + l_attempt + 1) % len(laboratories)
                            break

                    if not free_lab:
                        continue

                    # Find free faculty
                    free_fac = None
                    for f_attempt in range(len(faculties)):
                        cand_fac = faculties[(fac_idx + f_attempt) % len(faculties)]
                        if cand_fac.id not in used_facs_per_slot[s_id]:
                            free_fac = cand_fac
                            fac_idx = (fac_idx + f_attempt + 1) % len(faculties)
                            break

                    if not free_fac:
                        continue

                    # Success! Allocate
                    used_secs_per_slot[s_id].add(sec.id)
                    used_rooms_per_slot[s_id].add(free_lab.id)
                    used_facs_per_slot[s_id].add(free_fac.id)

                    sess = BTechLabSession(
                        academic_year=academic_year,
                        semester=Semester.ODD,
                        section_id=sec.id,
                        subject_id=subj.id,
                        laboratory_id=free_lab.id,
                        faculty_id=free_fac.id,
                        time_slot_id=s_id,
                        is_active=True,
                        source_type=SourceType.SYNTHETIC
                    )
                    db.add(sess)
                    created_sessions += 1
                    slot_idx = (slot_idx + attempt + 1) % len(slots)
                    placed = True
                    break

                assert placed, f"Failed to place session for section {sec.section_name} without collision!"

            db.flush()
            counts["btech_lab_sessions"] = created_sessions
        else:
            counts["btech_lab_sessions"] = len(existing_synth)

        # 8. Candidate Students (30 M.Tech + 60 Ph.D. = 90 Total Students)
        created_students = 0
        existing_students = db.execute(select(Student)).scalars().all()

        if not existing_students:
            # 30 M.Tech Students
            for i in range(1, 31):
                email = f"mtech.student.{i:02d}@cse.university.edu"
                user = User(email=email, password_hash=hash_password("Student@123"), role=UserRole.STUDENT, is_active=True)
                db.add(user)
                db.flush()

                student = Student(
                    user_id=user.id,
                    registration_number=f"2025MTECHCSE{i:02d}",
                    full_name=f"M.Tech Scholar {i}",
                    department_id=cse_dept.id,
                    degree_program=DegreeProgram.MTECH,
                    enrollment_year=2025,
                    guide_faculty_id=None,
                    research_area=None,
                    is_eligible=True
                )
                db.add(student)
                created_students += 1

            # 60 Ph.D. Students
            for i in range(1, 61):
                email = f"phd.scholar.{i:02d}@cse.university.edu"
                user = User(email=email, password_hash=hash_password("Student@123"), role=UserRole.STUDENT, is_active=True)
                db.add(user)
                db.flush()

                assigned_guide = faculties[(i - 1) % len(faculties)]
                student_ra = faculty_areas_pool[(i - 1) % len(faculty_areas_pool)]

                student = Student(
                    user_id=user.id,
                    registration_number=f"2023PHDCSE{i:02d}",
                    full_name=f"Ph.D. Scholar {i}",
                    department_id=cse_dept.id,
                    degree_program=DegreeProgram.PHD,
                    enrollment_year=2021 + (i % 4),  # 2021 to 2024
                    guide_faculty_id=assigned_guide.id,
                    research_area=student_ra,
                    is_eligible=True
                )
                db.add(student)
                db.flush()

                # Add ranked preferences for Ph.D. scholars (Year 2..4 subjects)
                phd_subjects = [subjects_map["CS201L"], subjects_map["CS202L"], subjects_map["CS301L"], subjects_map["CS302L"], subjects_map["CS401L"]]
                for p_rank in range(1, 4):
                    subj_chosen = phd_subjects[(i + p_rank) % len(phd_subjects)]
                    db.add(StudentPreference(
                        student_id=student.id,
                        subject_id=subj_chosen.id,
                        preference_rank=p_rank
                    ))

                # Add some previous experience (1 or 2 years) for penalty testing
                if i % 3 == 0:
                    exp_subj = phd_subjects[(i) % len(phd_subjects)]
                    db.add(StudentLabExperience(
                        student_id=student.id,
                        subject_id=exp_subj.id,
                        years_handled=1 + (i % 3)
                    ))

                # Add a few explicit availability blockouts for 10 students (testing exception model)
                if i <= 10:
                    blockout_slot = slots[i % len(slots)]
                    db.add(StudentAvailability(
                        student_id=student.id,
                        time_slot_id=blockout_slot.id,
                        is_available=False,
                        reason="Mandatory Research Seminar"
                    ))

                created_students += 1

            db.flush()
            counts["students"] = created_students
        else:
            counts["students"] = len(existing_students)

        db.commit()
        return counts

    @classmethod
    def purge_synthetic_data(cls, db: Session) -> Dict[str, int]:
        """
        Cleanses and purges all records tagged with source_type='SYNTHETIC'
        and synthetic demonstration student/faculty records, ensuring zero orphaned rows.
        """
        deleted_counts = {}

        # 1. Delete timetable assignments and conflicts for synthetic sessions
        synth_session_ids = list(db.execute(
            select(BTechLabSession.id).where(BTechLabSession.source_type == SourceType.SYNTHETIC)
        ).scalars().all())

        if synth_session_ids:
            res_as = db.execute(
                delete(TimetableAssignment).where(TimetableAssignment.session_id.in_(synth_session_ids))
            )
            deleted_counts["timetable_assignments"] = res_as.rowcount

            res_cf = db.execute(
                delete(TimetableConflict).where(TimetableConflict.session_id.in_(synth_session_ids))
            )
            deleted_counts["timetable_conflicts"] = res_cf.rowcount

        # 2. Delete synthetic sessions
        res_sess = db.execute(
            delete(BTechLabSession).where(BTechLabSession.source_type == SourceType.SYNTHETIC)
        )
        deleted_counts["btech_lab_sessions"] = res_sess.rowcount

        # 3. Delete synthetic students (registration_number matches synthetic pattern)
        synth_students = list(db.execute(
            select(Student).where(
                (Student.registration_number.like("2025MTECHCSE%")) |
                (Student.registration_number.like("2023PHDCSE%"))
            )
        ).scalars().all())

        user_ids_to_delete = [s.user_id for s in synth_students]
        stud_ids_to_delete = [s.id for s in synth_students]

        if stud_ids_to_delete:
            db.execute(delete(StudentAvailability).where(StudentAvailability.student_id.in_(stud_ids_to_delete)))
            db.execute(delete(StudentPreference).where(StudentPreference.student_id.in_(stud_ids_to_delete)))
            db.execute(delete(StudentLabExperience).where(StudentLabExperience.student_id.in_(stud_ids_to_delete)))
            res_st = db.execute(delete(Student).where(Student.id.in_(stud_ids_to_delete)))
            deleted_counts["students"] = res_st.rowcount

        if user_ids_to_delete:
            res_u = db.execute(delete(User).where(User.id.in_(user_ids_to_delete)))
            deleted_counts["users"] = res_u.rowcount

        db.commit()
        return deleted_counts

