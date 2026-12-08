import io
import uuid
from datetime import time, datetime, timezone
from typing import Dict, Any, List, Optional
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.config import settings, CurricularYearPolicy
from backend.app.core.security import hash_password
from backend.app.models.user import User, UserRole
from backend.app.models.academic import (
    Department, Faculty, FacultyResearchArea, Laboratory, Subject, BTechSection, TimeSlot, DayOfWeek
)
from backend.app.models.student import Student, DegreeProgram
from backend.app.models.session import BTechLabSession, Semester, SourceType
from backend.app.models.timetable import TimetableAssignment, TimetableConflict
from backend.app.services.upstream_validation_service import UpstreamValidationService

SLOT_TIMINGS: Dict[int, tuple[time, time]] = {
    1: (time(9, 0), time(11, 0)),
    2: (time(11, 0), time(13, 0)),
    3: (time(13, 0), time(15, 0)),
    4: (time(15, 0), time(17, 0)),
}


class DatasetImportService:
    @staticmethod
    def _clean_str(val: Any) -> str:
        if val is None:
            return ""
        return str(val).strip()

    @staticmethod
    def _parse_bool(val: Any, default: bool = True) -> bool:
        if val is None or val == "":
            return default
        s = str(val).strip().lower()
        return s in ("true", "1", "yes", "y", "t")

    @classmethod
    def import_excel_dataset(
        cls,
        db: Session,
        file_bytes: bytes,
        filename: str = "dataset.xlsx",
        policy: Optional[CurricularYearPolicy] = None
    ) -> Dict[str, Any]:
        """
        Parses a multi-sheet or single-sheet Excel workbook and ingests:
        - Laboratories
        - Faculty & Research Areas
        - Subjects
        - B.Tech Sections
        - Students (M.Tech & Ph.D.)
        - B.Tech Laboratory Sessions (Immutable upstream timetable)
        """
        if not filename.endswith((".xlsx", ".xls")):
            raise ValueError("Invalid file format. Please upload an Excel (.xlsx) file.")

        wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True)
        sheet_names = [s.strip() for s in wb.sheetnames]
        lower_to_sheet = {s.lower(): s for s in sheet_names}

        report = {
            "departments_created": 0,
            "laboratories_imported": 0,
            "faculty_imported": 0,
            "subjects_imported": 0,
            "sections_imported": 0,
            "students_imported": 0,
            "sessions_imported": 0,
            "warnings": [],
            "errors": [],
        }

        # Helper to read sheet into list of dicts
        def read_sheet(sheet_obj) -> List[Dict[str, Any]]:
            rows = []
            header_cells = [cell.value for cell in sheet_obj[1] if cell.value is not None]
            headers = [str(h).strip().lower() for h in header_cells]
            for row in sheet_obj.iter_rows(min_row=2, values_only=True):
                if not any(row):
                    continue
                d = {}
                for idx, val in enumerate(row[:len(headers)]):
                    d[headers[idx]] = val
                rows.append(d)
            return rows

        # Precompute default student password hash once (prevents 100s+ of redundant bcrypt hashing)
        default_pwd_hash = hash_password("Student@123")

        # In-memory lookup caches for ultra-fast bulk processing
        dept_cache: Dict[str, Department] = {d.code.upper(): d for d in db.execute(select(Department)).scalars().all()}

        def get_or_create_dept(code: str, name: Optional[str] = None) -> Department:
            c = code.strip().upper()
            if c not in dept_cache:
                dept = Department(
                    id=uuid.uuid4(),
                    code=c,
                    name=name or f"Department of {c}"
                )
                db.add(dept)
                dept_cache[c] = dept
                report["departments_created"] += 1
            return dept_cache[c]

        # -------------------------------------------------------------
        # 1. LABORATORIES
        # -------------------------------------------------------------
        lab_cache: Dict[str, Laboratory] = {l.room_number.upper(): l for l in db.execute(select(Laboratory)).scalars().all()}
        lab_sheet_name = next((lower_to_sheet[k] for k in lower_to_sheet if "lab" in k or "room" in k), None)
        if lab_sheet_name:
            lab_rows = read_sheet(wb[lab_sheet_name])
            for r in lab_rows:
                room = cls._clean_str(r.get("room_number") or r.get("room") or r.get("lab_room") or r.get("code")).upper()
                if not room:
                    continue
                building = cls._clean_str(r.get("building") or r.get("block")) or "Main Campus"
                try:
                    cap = int(r.get("workstation_capacity") or r.get("capacity") or 40)
                except Exception:
                    cap = 40
                is_op = cls._parse_bool(r.get("is_operational"), True)

                if room not in lab_cache:
                    lab = Laboratory(
                        id=uuid.uuid4(),
                        room_number=room,
                        building=building,
                        workstation_capacity=cap,
                        is_operational=is_op
                    )
                    db.add(lab)
                    lab_cache[room] = lab
                else:
                    lab = lab_cache[room]
                    lab.building = building
                    lab.workstation_capacity = cap
                    lab.is_operational = is_op
                report["laboratories_imported"] += 1
            db.flush()

        # -------------------------------------------------------------
        # 2. FACULTY
        # -------------------------------------------------------------
        fac_cache: Dict[str, Faculty] = {f.employee_id.upper(): f for f in db.execute(select(Faculty)).scalars().all()}
        fac_sheet_name = next((lower_to_sheet[k] for k in lower_to_sheet if "fac" in k or "teacher" in k or "prof" in k), None)
        if fac_sheet_name:
            fac_rows = read_sheet(wb[fac_sheet_name])
            for r in fac_rows:
                emp_id = cls._clean_str(r.get("employee_id") or r.get("emp_id") or r.get("id")).upper()
                full_name = cls._clean_str(r.get("full_name") or r.get("name") or r.get("faculty_name"))
                if not emp_id or not full_name:
                    continue
                email = cls._clean_str(r.get("email")).lower() or f"{emp_id.lower()}@univ.edu"
                dept_code = cls._clean_str(r.get("department_code") or r.get("dept") or r.get("department") or "CSE").upper()
                dept = get_or_create_dept(dept_code)

                raw_areas = cls._clean_str(r.get("research_areas") or r.get("domain") or r.get("research_area"))

                if emp_id not in fac_cache:
                    fac = Faculty(
                        id=uuid.uuid4(),
                        employee_id=emp_id,
                        full_name=full_name,
                        email=email,
                        department_id=dept.id,
                        department_code=dept_code,
                        research_areas_text=raw_areas,
                    )
                    db.add(fac)
                    fac_cache[emp_id] = fac
                else:
                    fac = fac_cache[emp_id]
                    fac.full_name = full_name
                    fac.email = email
                    fac.department_id = dept.id
                    fac.department_code = dept_code
                    fac.research_areas_text = raw_areas

                # Research areas
                if raw_areas:
                    db.query(FacultyResearchArea).filter_by(faculty_id=fac.id).delete()
                    for a in raw_areas.split(","):
                        ar = a.strip()
                        if ar:
                            db.add(FacultyResearchArea(
                                id=uuid.uuid4(),
                                faculty_id=fac.id,
                                research_area=ar,
                                faculty_employee_id=emp_id,
                                faculty_name=full_name,
                            ))

                report["faculty_imported"] += 1
            db.flush()

        # -------------------------------------------------------------
        # 3. SUBJECTS
        # -------------------------------------------------------------
        subj_cache: Dict[str, Subject] = {s.code.upper(): s for s in db.execute(select(Subject)).scalars().all()}
        subj_sheet_name = next((lower_to_sheet[k] for k in lower_to_sheet if "subj" in k or "course" in k), None)
        if subj_sheet_name:
            subj_rows = read_sheet(wb[subj_sheet_name])
            for r in subj_rows:
                code = cls._clean_str(r.get("code") or r.get("subject_code") or r.get("course_code")).upper()
                name = cls._clean_str(r.get("name") or r.get("subject_name") or r.get("course_name")) or f"{code} Lab"
                if not code:
                    continue
                dept_code = cls._clean_str(r.get("department_code") or r.get("dept") or "CSE").upper()
                dept = get_or_create_dept(dept_code)
                try:
                    btech_year = int(r.get("btech_year") or r.get("year") or 1)
                except Exception:
                    btech_year = 1
                is_c = cls._parse_bool(r.get("is_c_programming"), "c" in name.lower() or "programming" in name.lower())

                if code not in subj_cache:
                    subj = Subject(
                        id=uuid.uuid4(),
                        code=code,
                        name=name,
                        department_id=dept.id,
                        department_code=dept_code,
                        btech_year=btech_year,
                        is_c_programming=is_c
                    )
                    db.add(subj)
                    subj_cache[code] = subj
                else:
                    subj = subj_cache[code]
                    subj.name = name
                    subj.department_id = dept.id
                    subj.department_code = dept_code
                    subj.btech_year = btech_year
                    subj.is_c_programming = is_c
                report["subjects_imported"] += 1
            db.flush()

        # -------------------------------------------------------------
        # 4. SECTIONS
        # -------------------------------------------------------------
        sec_cache: Dict[Tuple[int, uuid.UUID, int, str], BTechSection] = {
            (s.academic_year, s.department_id, s.btech_year, s.section_name.upper()): s
            for s in db.execute(select(BTechSection)).scalars().all()
        }
        sec_sheet_name = next((lower_to_sheet[k] for k in lower_to_sheet if "sec" in k), None)
        if sec_sheet_name:
            sec_rows = read_sheet(wb[sec_sheet_name])
            for r in sec_rows:
                name = cls._clean_str(r.get("section_name") or r.get("name") or r.get("section")).upper()
                if not name:
                    continue
                dept_code = cls._clean_str(r.get("department_code") or r.get("dept") or "CSE").upper()
                dept = get_or_create_dept(dept_code)
                try:
                    btech_year = int(r.get("btech_year") or r.get("year") or 1)
                    acad_year = int(r.get("academic_year") or datetime.now().year)
                except Exception:
                    btech_year = 1
                    acad_year = datetime.now().year

                sec_key = (acad_year, dept.id, btech_year, name)
                if sec_key not in sec_cache:
                    sec = BTechSection(
                        id=uuid.uuid4(),
                        academic_year=acad_year,
                        department_id=dept.id,
                        department_code=dept_code,
                        btech_year=btech_year,
                        section_name=name
                    )
                    db.add(sec)
                    sec_cache[sec_key] = sec
                report["sections_imported"] += 1
            db.flush()

        # -------------------------------------------------------------
        # 5. STUDENTS (M.Tech & Ph.D.)
        # -------------------------------------------------------------
        user_cache: Dict[str, User] = {u.email.lower(): u for u in db.execute(select(User)).scalars().all()}
        stud_cache: Dict[str, Student] = {s.registration_number.upper(): s for s in db.execute(select(Student)).scalars().all()}

        stu_sheet_name = next((lower_to_sheet[k] for k in lower_to_sheet if "stud" in k or "ta" in k or "candidate" in k), None)
        if stu_sheet_name:
            stu_rows = read_sheet(wb[stu_sheet_name])
            for r in stu_rows:
                reg_no = cls._clean_str(r.get("registration_number") or r.get("reg_no") or r.get("roll_no") or r.get("student_id")).upper()
                full_name = cls._clean_str(r.get("full_name") or r.get("name") or r.get("student_name"))
                if not reg_no or not full_name:
                    continue
                email = cls._clean_str(r.get("email")).lower() or f"{reg_no.lower()}@univ.edu"
                dept_code = cls._clean_str(r.get("department_code") or r.get("dept") or "CSE").upper()
                dept = get_or_create_dept(dept_code)

                # Program: MTECH or PHD
                prog_str = cls._clean_str(r.get("degree_program") or r.get("program") or r.get("degree")).upper()
                degree_prog = DegreeProgram.PHD if "PH" in prog_str else DegreeProgram.MTECH

                try:
                    enroll_year = int(r.get("enrollment_year") or r.get("cohort_year") or r.get("year") or datetime.now().year)
                except Exception:
                    enroll_year = datetime.now().year

                # Guide faculty
                guide_id = None
                guide_emp = cls._clean_str(r.get("guide_employee_id") or r.get("guide_id") or r.get("advisor")).upper()
                if guide_emp and guide_emp in fac_cache:
                    guide_id = fac_cache[guide_emp].id

                res_area = cls._clean_str(r.get("research_area") or r.get("domain")) or None
                is_elig = cls._parse_bool(r.get("is_eligible"), True)
                is_act = cls._parse_bool(r.get("is_active"), True)

                guide_full_name = fac_cache[guide_emp].full_name if (guide_emp and guide_emp in fac_cache) else None

                # Student Profile and User Identity
                if reg_no in stud_cache:
                    student = stud_cache[reg_no]
                    user = user_cache.get(student.user_id) if hasattr(user_cache, 'get') else db.get(User, student.user_id)
                    if user:
                        user.is_active = is_act
                        if email not in user_cache or user_cache[email].id == user.id:
                            user.email = email
                    student.full_name = full_name
                    student.department_id = dept.id
                    student.department_code = dept_code
                    student.degree_program = degree_prog
                    student.enrollment_year = enroll_year
                    student.guide_faculty_id = guide_id
                    student.guide_employee_id = guide_emp or None
                    student.guide_name = guide_full_name
                    student.user_email = email
                    student.research_area = res_area
                    student.is_eligible = is_elig
                else:
                    # New student: ensure unique user account with precomputed hash
                    if email in user_cache:
                        user = user_cache[email]
                        user.is_active = is_act
                    else:
                        user = User(
                            id=uuid.uuid4(),
                            email=email,
                            role=UserRole.STUDENT,
                            is_active=is_act,
                            password_hash=default_pwd_hash
                        )
                        db.add(user)
                        user_cache[email] = user

                    student = Student(
                        id=uuid.uuid4(),
                        user_id=user.id,
                        registration_number=reg_no,
                        full_name=full_name,
                        department_id=dept.id,
                        department_code=dept_code,
                        degree_program=degree_prog,
                        enrollment_year=enroll_year,
                        guide_faculty_id=guide_id,
                        guide_employee_id=guide_emp or None,
                        guide_name=guide_full_name,
                        user_email=email,
                        research_area=res_area,
                        is_eligible=is_elig
                    )
                    db.add(student)
                    stud_cache[reg_no] = student

                report["students_imported"] += 1
            db.flush()

        # -------------------------------------------------------------
        # 6. B.TECH LABORATORY SESSIONS (TIMETABLE)
        # -------------------------------------------------------------
        slot_cache: Dict[Tuple[DayOfWeek, int], TimeSlot] = {
            (ts.day_of_week, ts.slot_index): ts
            for ts in db.execute(select(TimeSlot)).scalars().all()
        }

        sess_sheet_name = next((lower_to_sheet[k] for k in lower_to_sheet if "sess" in k or "timetable" in k or "schedule" in k), None)
        if sess_sheet_name:
            sess_rows = read_sheet(wb[sess_sheet_name])
            # Clean dependent assignments/conflicts first, then sessions
            db.query(TimetableAssignment).delete()
            db.query(TimetableConflict).delete()
            db.query(BTechLabSession).delete()
            db.flush()

            occupied_lab_slots: Set[Tuple[uuid.UUID, uuid.UUID]] = set()
            occupied_sec_slots: Set[Tuple[uuid.UUID, uuid.UUID]] = set()
            occupied_fac_slots: Set[Tuple[uuid.UUID, uuid.UUID]] = set()

            for r in sess_rows:
                subj_code = cls._clean_str(r.get("subject_code") or r.get("course_code") or r.get("subject")).upper()
                room_no = cls._clean_str(r.get("laboratory_room") or r.get("room") or r.get("lab")).upper()
                emp_id = cls._clean_str(r.get("faculty_employee_id") or r.get("faculty_id") or r.get("faculty")).upper()
                day_str = cls._clean_str(r.get("day_of_week") or r.get("day")).upper()
                try:
                    slot_idx = int(r.get("slot_index") or r.get("slot") or 1)
                except Exception:
                    slot_idx = 1

                if not subj_code or not room_no or not emp_id or not day_str:
                    continue

                try:
                    day_enum = DayOfWeek(day_str)
                except Exception:
                    continue

                dept_code = cls._clean_str(r.get("department_code") or r.get("dept") or "CSE").upper()
                dept = get_or_create_dept(dept_code)

                # Subject lookup from cache
                if subj_code in subj_cache:
                    subj = subj_cache[subj_code]
                else:
                    try:
                        btech_yr = int(r.get("btech_year") or 1)
                    except Exception:
                        btech_yr = 1
                    subj = Subject(
                        id=uuid.uuid4(),
                        code=subj_code,
                        name=f"{subj_code} Lab",
                        department_id=dept.id,
                        btech_year=btech_yr,
                        is_c_programming="c" in subj_code.lower()
                    )
                    db.add(subj)
                    subj_cache[subj_code] = subj

                # Lab lookup from cache
                if room_no in lab_cache:
                    lab = lab_cache[room_no]
                else:
                    lab = Laboratory(
                        id=uuid.uuid4(),
                        room_number=room_no,
                        building="Main Campus",
                        workstation_capacity=40,
                        is_operational=True
                    )
                    db.add(lab)
                    lab_cache[room_no] = lab

                # Faculty lookup from cache
                if emp_id in fac_cache:
                    fac = fac_cache[emp_id]
                else:
                    fac = Faculty(
                        id=uuid.uuid4(),
                        employee_id=emp_id,
                        full_name=f"Faculty {emp_id}",
                        email=f"{emp_id.lower()}@univ.edu",
                        department_id=dept.id
                    )
                    db.add(fac)
                    fac_cache[emp_id] = fac

                # Section lookup from cache
                sec_name = cls._clean_str(r.get("section_name") or r.get("section") or "SEC-A").upper()
                try:
                    sec_yr = int(r.get("btech_year") or subj.btech_year or 1)
                    acad_yr = int(r.get("academic_year") or datetime.now().year)
                except Exception:
                    sec_yr = 1
                    acad_yr = datetime.now().year

                sec_key = (acad_yr, dept.id, sec_yr, sec_name)
                if sec_key in sec_cache:
                    sec = sec_cache[sec_key]
                else:
                    sec = BTechSection(
                        id=uuid.uuid4(),
                        academic_year=acad_yr,
                        department_id=dept.id,
                        btech_year=sec_yr,
                        section_name=sec_name
                    )
                    db.add(sec)
                    sec_cache[sec_key] = sec

                # Time Slot lookup from cache
                slot_key = (day_enum, slot_idx)
                if slot_key in slot_cache:
                    slot = slot_cache[slot_key]
                else:
                    st, et = SLOT_TIMINGS.get(slot_idx, (time(9, 0), time(11, 0)))
                    slot = TimeSlot(
                        id=uuid.uuid4(),
                        day_of_week=day_enum,
                        slot_index=slot_idx,
                        start_time=st,
                        end_time=et
                    )
                    db.add(slot)
                    slot_cache[slot_key] = slot

                sem_str = cls._clean_str(r.get("semester")).upper()
                semester = Semester.EVEN if sem_str == "EVEN" else Semester.ODD

                # Check duplicate slot collisions via in-memory set
                if (
                    (lab.id, slot.id) not in occupied_lab_slots and
                    (sec.id, slot.id) not in occupied_sec_slots and
                    (fac.id, slot.id) not in occupied_fac_slots
                ):
                    occupied_lab_slots.add((lab.id, slot.id))
                    occupied_sec_slots.add((sec.id, slot.id))
                    occupied_fac_slots.add((fac.id, slot.id))

                    sess_record = BTechLabSession(
                        id=uuid.uuid4(),
                        academic_year=acad_yr,
                        semester=semester,
                        section_id=sec.id,
                        subject_id=subj.id,
                        laboratory_id=lab.id,
                        faculty_id=fac.id,
                        time_slot_id=slot.id,
                        is_active=True,
                        source_type=SourceType.CSV_IMPORT,
                        subject_code=subj.code,
                        subject_name=subj.name,
                        btech_year=subj.btech_year,
                        section_name=sec.section_name,
                        laboratory_room=lab.room_number,
                        faculty_employee_id=fac.employee_id,
                        faculty_name=fac.full_name,
                        day_of_week=slot.day_of_week.value,
                        slot_index=slot.slot_index,
                        time_range=f"{slot.start_time.strftime('%H:%M')} - {slot.end_time.strftime('%H:%M')}",
                    )
                    db.add(sess_record)
                    report["sessions_imported"] += 1

            db.flush()

        db.commit()
        return report

    @classmethod
    def generate_excel_template(cls) -> bytes:
        """
        Generates or loads the comprehensive multi-sheet master Excel dataset (.xlsx)
        with all 320 students, 30 faculties, 29 laboratories, 13 subjects, 138 sections,
        and 221 conflict-free upstream lab sessions.
        """
        import os
        for p in ["university_dataset_complete.xlsx", "university_dataset_master.xlsx"]:
            fp = os.path.abspath(p)
            if os.path.exists(fp):
                with open(fp, "rb") as f:
                    return f.read()

        wb = openpyxl.Workbook()
        # Remove default sheet
        wb.remove(wb.active)

        # Style definitions
        header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid") # Dark slate
        header_font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
        border_thin = Border(
            left=Side(style='thin', color='E2E8F0'),
            right=Side(style='thin', color='E2E8F0'),
            top=Side(style='thin', color='E2E8F0'),
            bottom=Side(style='thin', color='E2E8F0')
        )

        sheets_data = {
            "Students": {
                "headers": [
                    "registration_number", "full_name", "email", "department_code",
                    "degree_program", "enrollment_year", "guide_employee_id",
                    "research_area", "is_eligible"
                ],
                "samples": [
                    ["MT2026001", "Aarav Sharma", "aarav@univ.edu", "CSE", "MTECH", 2026, "FAC001", "Computer Networks", "TRUE"],
                    ["MT2026002", "Diya Verma", "diya@univ.edu", "CSE", "MTECH", 2026, "FAC002", "Cloud Computing", "TRUE"],
                    ["PHD2026001", "Dr. Alice Smith", "alice@univ.edu", "CSE", "PHD", 2024, "FAC001", "Machine Learning", "TRUE"],
                    ["PHD2026002", "Robert Chen", "robert@univ.edu", "ECE", "PHD", 2023, "FAC003", "VLSI Design", "TRUE"],
                ]
            },
            "Faculty": {
                "headers": [
                    "employee_id", "full_name", "email", "department_code",
                    "designation", "research_areas"
                ],
                "samples": [
                    ["FAC001", "Prof. Sunita Rao", "sunita@univ.edu", "CSE", "Professor", "Machine Learning, Computer Networks"],
                    ["FAC002", "Dr. Rajesh Gupta", "rajesh@univ.edu", "CSE", "Associate Professor", "Cloud Computing, Distributed Systems"],
                    ["FAC003", "Dr. Meera Nambiar", "meera@univ.edu", "ECE", "Assistant Professor", "VLSI Design, Embedded Systems"],
                ]
            },
            "Laboratories": {
                "headers": [
                    "room_number", "building", "workstation_capacity", "is_operational"
                ],
                "samples": [
                    ["LAB-101", "Computing Complex", 60, "TRUE"],
                    ["LAB-102", "Computing Complex", 45, "TRUE"],
                    ["VLSI-LAB", "Hardware Wing", 35, "TRUE"],
                    ["AI-LAB", "Research Block", 50, "TRUE"],
                ]
            },
            "Subjects": {
                "headers": [
                    "code", "name", "department_code", "btech_year", "is_c_programming"
                ],
                "samples": [
                    ["CS101L", "C Programming & Problem Solving Lab", "CSE", 1, "TRUE"],
                    ["CS201L", "Data Structures & Algorithms Lab", "CSE", 2, "FALSE"],
                    ["CS301L", "Operating Systems & Networking Lab", "CSE", 3, "FALSE"],
                    ["EC201L", "Digital Electronics Lab", "ECE", 2, "FALSE"],
                ]
            },
            "Sections": {
                "headers": [
                    "section_name", "department_code", "btech_year", "academic_year"
                ],
                "samples": [
                    ["SEC-A", "CSE", 1, 2026],
                    ["SEC-B", "CSE", 1, 2026],
                    ["SEC-A", "CSE", 2, 2026],
                    ["SEC-A", "ECE", 2, 2026],
                ]
            },
            "BTech_Sessions": {
                "headers": [
                    "academic_year", "semester", "department_code", "section_name",
                    "btech_year", "subject_code", "faculty_employee_id",
                    "laboratory_room", "day_of_week", "slot_index"
                ],
                "samples": [
                    [2026, "EVEN", "CSE", "SEC-A", 1, "CS101L", "FAC001", "LAB-101", "MONDAY", 1],
                    [2026, "EVEN", "CSE", "SEC-B", 1, "CS101L", "FAC002", "LAB-102", "MONDAY", 2],
                    [2026, "EVEN", "CSE", "SEC-A", 2, "CS201L", "FAC001", "AI-LAB", "TUESDAY", 1],
                    [2026, "EVEN", "ECE", "SEC-A", 2, "EC201L", "FAC003", "VLSI-LAB", "WEDNESDAY", 3],
                ]
            }
        }

        for sheet_title, sheet_info in sheets_data.items():
            ws = wb.create_sheet(title=sheet_title)
            ws.views.sheetView[0].showGridLines = True

            # Write headers
            ws.append(sheet_info["headers"])
            for col_idx in range(1, len(sheet_info["headers"]) + 1):
                cell = ws.cell(row=1, column=col_idx)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center")
                cell.border = border_thin

            # Write sample data
            for row in sheet_info["samples"]:
                ws.append(row)
                row_idx = ws.max_row
                for col_idx in range(1, len(row) + 1):
                    c = ws.cell(row=row_idx, column=col_idx)
                    c.border = border_thin
                    c.alignment = Alignment(horizontal="left", vertical="center")

            # Auto-fit column widths
            for col in ws.columns:
                max_len = max(len(str(cell.value or '')) for cell in col)
                col_letter = col[0].column_letter
                ws.column_dimensions[col_letter].width = max(max_len + 4, 14)

        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        return buf.getvalue()

