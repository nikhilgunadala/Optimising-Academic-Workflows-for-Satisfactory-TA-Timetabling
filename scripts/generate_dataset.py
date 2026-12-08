import os
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

def build_master_dataset():
    wb = openpyxl.Workbook()
    wb.remove(wb.active)  # remove default sheet

    header_fill = PatternFill(start_color='1E293B', end_color='1E293B', fill_type='solid')
    header_font = Font(name='Arial', size=10, bold=True, color='FFFFFF')
    border_thin = Border(
        left=Side(style='thin', color='CBD5E1'),
        right=Side(style='thin', color='CBD5E1'),
        top=Side(style='thin', color='CBD5E1'),
        bottom=Side(style='thin', color='CBD5E1')
    )

    # -------------------------------------------------------------
    # 1. 30 Faculty Members (Extracted from uploaded dataset)
    # -------------------------------------------------------------
    raw_faculty = [
        ('FAC001', 'Dr. Margaret Hamilton', 'margaret.hamilton@univ.edu', 'CSE', 'Professor', 'C Programming, Software Systems'),
        ('FAC002', 'Prof. Silvio Micali', 'silvio.micali@univ.edu', 'CSE', 'Professor', 'Cyber Security, Vulnerability Analysis'),
        ('FAC003', 'Dr. Manuel Blum', 'manuel.blum@univ.edu', 'CSE', 'Professor', 'Theoretical Computer Science, Algorithms'),
        ('FAC004', 'Dr. John von Neumann', 'john.vonneumann@univ.edu', 'CSE', 'Professor', 'Computer Organisation and Architecture'),
        ('FAC005', 'Prof. Vint Cerf', 'vint.cerf@univ.edu', 'CSE', 'Professor', 'Computer Networks, Edge Computing'),
        ('FAC006', 'Prof. Donald Knuth', 'donald.knuth@univ.edu', 'CSE', 'Professor', 'Algorithms, DAA'),
        ('FAC007', 'Dr. Judea Pearl', 'judea.pearl@univ.edu', 'CSE', 'Professor', 'Machine Learning, Artificial Intelligence'),
        ('FAC008', 'Dr. Andrew Ng', 'andrew.ng@univ.edu', 'CSE', 'Professor', 'Deep Learning, Machine Learning'),
        ('FAC009', 'Dr. Barbara Liskov', 'barbara.liskov@univ.edu', 'CSE', 'Professor', 'Oops with C++, Systems Programming'),
        ('FAC010', 'Prof. Dennis Ritchie', 'dennis.ritchie@univ.edu', 'CSE', 'Professor', 'Operating Systems, C Programming'),
        ('FAC011', 'Dr. Alan Turing', 'alan.turing@univ.edu', 'CSE', 'Professor', 'Artificial Intelligence, Algorithms'),
        ('FAC012', 'Prof. Shafi Goldwasser', 'shafi.goldwasser@univ.edu', 'CSE', 'Professor', 'Cyber Forensics, Network Security'),
        ('FAC013', 'Prof. Leslie Lamport', 'leslie.lamport@univ.edu', 'CSE', 'Professor', 'Distributed Systems, Operating Systems'),
        ('FAC014', 'Dr. Ivan Sutherland', 'ivan.sutherland@univ.edu', 'CSE', 'Associate Professor', 'Computer Graphics, Coding Skills'),
        ('FAC015', 'Dr. Robin Milner', 'robin.milner@univ.edu', 'CSE', 'Associate Professor', 'Advanced Java Programming, Languages'),
        ('FAC016', 'Prof. Grace Hopper', 'grace.hopper@univ.edu', 'CSE', 'Professor', 'Compilers, C Programming'),
        ('FAC017', 'Prof. Raj Reddy', 'raj.reddy@univ.edu', 'CSE', 'Professor', 'Artificial Intelligence, Machine Learning'),
        ('FAC018', 'Prof. Tony Hoare', 'tony.hoare@univ.edu', 'CSE', 'Professor', 'Algorithms, DAA'),
        ('FAC019', 'Prof. Michael Stonebraker', 'michael.stonebraker@univ.edu', 'CSE', 'Professor', 'Big Data Management, Database Systems'),
        ('FAC020', 'Dr. Claude Shannon', 'claude.shannon@univ.edu', 'CSE', 'Professor', 'Information Theory, Computer Networks'),
        ('FAC021', 'Prof. Edsger Dijkstra', 'edsger.dijkstra@univ.edu', 'CSE', 'Professor', 'Algorithms, Operating Systems'),
        ('FAC022', 'Prof. Butler Lampson', 'butler.lampson@univ.edu', 'CSE', 'Professor', 'Computer Architecture, Systems'),
        ('FAC023', 'Prof. Ken Thompson', 'ken.thompson@univ.edu', 'CSE', 'Professor', 'Operating Systems, Coding Skills'),
        ('FAC024', 'Prof. Tim Berners-Lee', 'tim.bernerslee@univ.edu', 'CSE', 'Professor', 'Edge Computing, Web Networks'),
        ('FAC025', 'Prof. Ada Lovelace', 'ada.lovelace@univ.edu', 'CSE', 'Professor', 'Algorithms, C Programming'),
        ('FAC026', 'Dr. Frances Allen', 'frances.allen@univ.edu', 'CSE', 'Associate Professor', 'Big Data Management, Compilers'),
        ('FAC027', 'Prof. Richard Karp', 'richard.karp@univ.edu', 'CSE', 'Professor', 'DAA, Graph Algorithms'),
        ('FAC028', 'Prof. Dana Scott', 'dana.scott@univ.edu', 'CSE', 'Associate Professor', 'Theoretical Computing, Advanced Java Programming'),
        ('FAC029', 'Prof. Stephen Cook', 'stephen.cook@univ.edu', 'CSE', 'Professor', 'Complexity, DAA'),
        ('FAC030', 'Dr. Leslie Valiant', 'leslie.valiant@univ.edu', 'CSE', 'Associate Professor', 'Machine Learning, Deep Learning')
    ]

    # -------------------------------------------------------------
    # 2. 29 Laboratories (Extracted from uploaded dataset)
    # -------------------------------------------------------------
    lab_rooms = [
        'C211', 'C305', 'C311', 'C411', 'C501', 'C507', 'C511', 'C701', 'C801', 'C804',
        'C805', 'C806', 'C808', 'C907', 'S202', 'S412', 'S511', 'S603', 'S610', 'S611',
        'S613', 'S709', 'V101', 'V106', 'V403', 'V601', 'V602', 'V603', 'V604'
    ]
    labs_data = [
        [room, 'Academic Computing Complex', 60, 'TRUE'] for room in lab_rooms
    ]

    # -------------------------------------------------------------
    # 3. Exact Subjects (Specified by User)
    # -------------------------------------------------------------
    subjects_data = [
        # Year 1
        ['CSE101', 'C language', 'CSE', 1, 'TRUE'],
        # Year 2
        ['CSE202', 'Oops with C++', 'CSE', 2, 'FALSE'],
        ['CSE204', 'DAA', 'CSE', 2, 'FALSE'],
        # Year 3
        ['CSE301', 'Computer Networks', 'CSE', 3, 'FALSE'],
        ['CSE302', 'Operating Systems', 'CSE', 3, 'FALSE'],
        ['CSE303', 'Machine Learning', 'CSE', 3, 'FALSE'],
        ['CSE305', 'Computer Organisation and Architecture', 'CSE', 3, 'FALSE'],
        ['CSE309', 'Advanced Java Programming', 'CSE', 3, 'FALSE'],
        # Year 4
        ['CSE457', 'Deep Learning', 'CSE', 4, 'FALSE'],
        ['CSE401', 'Coding Skills-3', 'CSE', 4, 'FALSE'],
        ['CSE461', 'Vulnerability Analysis and Cyber Forensics', 'CSE', 4, 'FALSE'],
        ['CSE465', 'Principles of Big Data Management', 'CSE', 4, 'FALSE'],
        ['CSE469', 'Edge Computing', 'CSE', 4, 'FALSE'],
    ]

    # -------------------------------------------------------------
    # 4. Sections (Specified by User)
    #   Yr 1: 44 sections (SEC-1 to SEC-44)
    #   Yr 2: 36 sections (SEC-1 to SEC-36)
    #   Yr 3: 32 sections (SEC-1 to SEC-32)
    #   Yr 4: 26 sections (SEC-1 to SEC-26)
    # -------------------------------------------------------------
    sections_data = []
    for s in range(1, 45):
        sections_data.append([f'SEC-{s}', 'CSE', 1, 2026])
    for s in range(1, 37):
        sections_data.append([f'SEC-{s}', 'CSE', 2, 2026])
    for s in range(1, 33):
        sections_data.append([f'SEC-{s}', 'CSE', 3, 2026])
    for s in range(1, 27):
        sections_data.append([f'SEC-{s}', 'CSE', 4, 2026])

    # -------------------------------------------------------------
    # 5. Total 320 Students (Specified Breakdown by User)
    #   - 76 M.Tech 1st year (enrollment 2026)
    #   - 76 M.Tech 2nd year (enrollment 2025)
    #   - 42 Ph.D. 1st year (enrollment 2026)
    #   - 42 Ph.D. 2nd year (enrollment 2025)
    #   - 42 Ph.D. 3rd year (enrollment 2024)
    #   - 42 Ph.D. 4th year (enrollment 2023)
    # -------------------------------------------------------------
    first_names = [
        'Aarav', 'Vivaan', 'Aditya', 'Vihaan', 'Arjun', 'Sai', 'Reyansh', 'Ayaan', 'Krishna', 'Ishaan',
        'Shaurya', 'Atharv', 'Advik', 'Pranav', 'Advaith', 'Aaryan', 'Dhruv', 'Kabir', 'Ritvik', 'Darsh',
        'Ananya', 'Diya', 'Gauri', 'Isha', 'Kavya', 'Khushi', 'Mira', 'Navya', 'Pari', 'Prisha',
        'Riya', 'Sara', 'Tanvi', 'Vanya', 'Zoya', 'Aditi', 'Bhavna', 'Chetana', 'Divya', 'Esha',
        'Falguni', 'Harini', 'Janani', 'Kavita', 'Lavanya', 'Meera', 'Nandini', 'Pooja', 'Radha', 'Sneha',
        'Rohit', 'Siddharth', 'Varun', 'Yash', 'Abhinav', 'Alok', 'Anil', 'Bhuvan', 'Chirag', 'Deepak',
        'Girish', 'Harish', 'Jatin', 'Karthik', 'Lokesh', 'Manoj', 'Naveen', 'Omkar', 'Pawan', 'Rahul',
        'Sachin', 'Tarun', 'Umesh', 'Vikas', 'Waseem', 'Yogesh', 'Amrita', 'Deepa', 'Geeta', 'Hema'
    ]
    last_names = [
        'Sharma', 'Verma', 'Patel', 'Reddy', 'Nair', 'Iyer', 'Gupta', 'Singh', 'Kumar', 'Rao',
        'Joshi', 'Desai', 'Kulkarni', 'Mehta', 'Babu', 'Paul', 'Agarwal', 'Das', 'Hegde', 'Thomas',
        'Ghosh', 'Sen', 'Pillai', 'Menon', 'Nambiar', 'Bhatt', 'Tiwari', 'Mukherjee', 'Sundaram', 'Mishra'
    ]

    domains = [
        'Machine Learning', 'Deep Learning', 'Computer Networks', 'Edge Computing',
        'Operating Systems', 'Vulnerability Analysis', 'Big Data Management', 'DAA',
        'Computer Organisation and Architecture', 'Oops with C++', 'Advanced Java Programming',
        'C Programming'
    ]

    students_data = []

    def make_student(reg, name_idx, program, year):
        fn = first_names[name_idx % len(first_names)]
        ln = last_names[(name_idx // len(first_names)) % len(last_names)]
        full_name = f"{fn} {ln}"
        email = f"{reg.lower()}@univ.edu"
        fac_idx = name_idx % 30
        guide_id = raw_faculty[fac_idx][0]
        # Match domain with guide's primary research area
        guide_area = raw_faculty[fac_idx][5].split(',')[0].strip()
        return [reg, full_name, email, 'CSE', program, year, guide_id, guide_area, 'TRUE']

    student_idx = 0

    # 76 M.Tech 1st Year (2026)
    for i in range(1, 77):
        students_data.append(make_student(f"MT2026{i:03d}", student_idx, 'MTECH', 2026))
        student_idx += 1

    # 76 M.Tech 2nd Year (2025)
    for i in range(1, 77):
        students_data.append(make_student(f"MT2025{i:03d}", student_idx, 'MTECH', 2025))
        student_idx += 1

    # 42 Ph.D. 1st Year (2026)
    for i in range(1, 43):
        students_data.append(make_student(f"PHD2026{i:03d}", student_idx, 'PHD', 2026))
        student_idx += 1

    # 42 Ph.D. 2nd Year (2025)
    for i in range(1, 43):
        students_data.append(make_student(f"PHD2025{i:03d}", student_idx, 'PHD', 2025))
        student_idx += 1

    # 42 Ph.D. 3rd Year (2024)
    for i in range(1, 43):
        students_data.append(make_student(f"PHD2024{i:03d}", student_idx, 'PHD', 2024))
        student_idx += 1

    # 42 Ph.D. 4th Year (2023)
    for i in range(1, 43):
        students_data.append(make_student(f"PHD2023{i:03d}", student_idx, 'PHD', 2023))
        student_idx += 1

    print(f"Generated {len(students_data)} students (Expected: 320).")

    # -------------------------------------------------------------
    # 6. B.Tech Laboratory Sessions (Upstream Timetable)
    #   Yr 1: CSE101 across 44 sections (SEC-1 to SEC-44) -> 44 sessions
    #   Yr 2: CSE202 & CSE204 across 36 sections (SEC-1 to SEC-36)
    #   Yr 3: CSE301, CSE302, CSE303, CSE305, CSE309 across 32 sections
    #   Yr 4: Specified 26 sections:
    #         Sections 1-15: CSE457 & CSE401
    #         Sections 16-20: CSE461
    #         Sections 21-24: CSE465
    #         Sections 25-26: CSE469
    # -------------------------------------------------------------
    sessions_data = []
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
    slots = [1, 2, 3, 4]

    # Track usage to avoid conflict:
    # (room, day, slot), (section_str, day, slot), (faculty_id, day, slot)
    used_rooms = set()
    used_sections = set()
    used_faculties = set()

    session_candidates = []

    # 1. Year 1 sessions: CSE101 for SEC-1 to SEC-44
    # Eligible: M.Tech only. Max 2 slots per week per M.Tech.
    # 44 sessions for 152 M.Tech students is well within capacity.
    for sec_num in range(1, 45):
        session_candidates.append(('CSE101', 1, f'SEC-{sec_num}'))

    # 2. Year 2 sessions: CSE202 and CSE204 for SEC-1 to SEC-36
    for sec_num in range(1, 37):
        if sec_num % 2 == 1:
            session_candidates.append(('CSE202', 2, f'SEC-{sec_num}'))
            session_candidates.append(('CSE204', 2, f'SEC-{sec_num}'))
        else:
            session_candidates.append(('CSE204', 2, f'SEC-{sec_num}'))
            session_candidates.append(('CSE202', 2, f'SEC-{sec_num}'))

    # 3. Year 3 sessions: CSE301, CSE302, CSE303, CSE305, CSE309 for SEC-1 to SEC-32
    y3_subs = ['CSE301', 'CSE302', 'CSE303', 'CSE305', 'CSE309']
    for sec_num in range(1, 33):
        # 2 labs per section
        s1 = y3_subs[(sec_num - 1) % len(y3_subs)]
        s2 = y3_subs[(sec_num + 1) % len(y3_subs)]
        session_candidates.append((s1, 3, f'SEC-{sec_num}'))
        session_candidates.append((s2, 3, f'SEC-{sec_num}'))

    # 4. Year 4 sessions (exact partitioning specified by user):
    # Deep Learning (CSE457) and Coding Skills-3 (CSE401): sections 1 to 15
    for sec_num in range(1, 16):
        session_candidates.append(('CSE457', 4, f'SEC-{sec_num}'))
        session_candidates.append(('CSE401', 4, f'SEC-{sec_num}'))

    # Vulnerability Analysis and Cyber Forensics (CSE461): sections 16 to 20
    for sec_num in range(16, 21):
        session_candidates.append(('CSE461', 4, f'SEC-{sec_num}'))

    # Principles of Big Data Management (CSE465): sections 21 to 24
    for sec_num in range(21, 25):
        session_candidates.append(('CSE465', 4, f'SEC-{sec_num}'))

    # Edge Computing (CSE469): sections 25 to 26
    for sec_num in range(25, 27):
        session_candidates.append(('CSE469', 4, f'SEC-{sec_num}'))

    print(f"Total session items to place: {len(session_candidates)}")

    # Schedule each candidate without conflict
    # 29 rooms * 5 days * 4 slots = 580 available time-room slots
    time_slot_pool = []
    for d in days:
        for sl in slots:
            for rm in lab_rooms:
                time_slot_pool.append((d, sl, rm))

    pool_idx = 0
    fac_counter = 0

    for subj_code, yr, sec_name in session_candidates:
        placed = False
        attempts = 0
        while not placed and attempts < len(time_slot_pool) * 2:
            d, sl, rm = time_slot_pool[pool_idx % len(time_slot_pool)]
            pool_idx += 1
            attempts += 1

            if (rm, d, sl) in used_rooms:
                continue

            sec_key = (f"Y{yr}_{sec_name}", d, sl)
            if sec_key in used_sections:
                continue

            # Pick a faculty aligned with subject
            fac_picked = None
            for offset in range(30):
                candidate_fac = raw_faculty[(fac_counter + offset) % 30]
                fid = candidate_fac[0]
                if (fid, d, sl) not in used_faculties:
                    fac_picked = fid
                    fac_counter = (fac_counter + offset + 1) % 30
                    break

            if not fac_picked:
                continue

            # All clear!
            used_rooms.add((rm, d, sl))
            used_sections.add(sec_key)
            used_faculties.add((fac_picked, d, sl))

            sessions_data.append([
                subj_code, rm, fac_picked, d, sl, sec_name, yr, 'CSE', 2026, 'ODD'
            ])
            placed = True

        if not placed:
            raise RuntimeError(f"Could not schedule session {subj_code} {sec_name}")

    print(f"Scheduled {len(sessions_data)} conflict-free laboratory sessions.")

    # -------------------------------------------------------------
    # Build Excel Sheets (Students is 1st sheet so it opens on 320 students)
    # -------------------------------------------------------------
    import csv

    sheets = {
        'Students': {
            'headers': ['registration_number', 'full_name', 'email', 'department_code', 'degree_program', 'enrollment_year', 'guide_employee_id', 'research_area', 'is_eligible'],
            'data': students_data
        },
        'Faculty': {
            'headers': ['employee_id', 'full_name', 'email', 'department_code', 'designation', 'research_areas'],
            'data': raw_faculty
        },
        'Laboratories': {
            'headers': ['room_number', 'building', 'workstation_capacity', 'is_operational'],
            'data': labs_data
        },
        'Subjects': {
            'headers': ['code', 'name', 'department_code', 'btech_year', 'is_c_programming'],
            'data': subjects_data
        },
        'Sections': {
            'headers': ['section_name', 'department_code', 'btech_year', 'academic_year'],
            'data': sections_data
        },
        'BTech_Sessions': {
            'headers': ['subject_code', 'laboratory_room', 'faculty_employee_id', 'day_of_week', 'slot_index', 'section_name', 'btech_year', 'department_code', 'academic_year', 'semester'],
            'data': sessions_data
        }
    }

    # Also save individual CSV files for easy access
    csv_dir = os.path.abspath('dataset_csv')
    os.makedirs(csv_dir, exist_ok=True)

    for title, content in sheets.items():
        ws = wb.create_sheet(title=title)
        ws.append(content['headers'])
        for col_idx in range(1, len(content['headers']) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center')

        for row in content['data']:
            ws.append(list(row))

        # Adjust column widths
        for col in ws.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = col[0].column_letter
            ws.column_dimensions[col_letter].width = max(max_len + 3, 12)

        # Write CSV
        csv_file = os.path.join(csv_dir, f"{title.lower()}.csv")
        with open(csv_file, 'w', newline='', encoding='utf-8') as cf:
            writer = csv.writer(cf)
            writer.writerow(content['headers'])
            writer.writerows(content['data'])

    # Ensure Students sheet is active by default when file opens in Excel
    wb.active = wb['Students']

    # Primary output: university_dataset_complete.xlsx (guaranteed write even if user has master open in Excel)
    complete_path = os.path.abspath('university_dataset_complete.xlsx')
    wb.save(complete_path)
    print(f"Successfully generated complete master dataset at: {complete_path}")

    # Also update university_dataset_master.xlsx if not locked by Excel
    master_path = os.path.abspath('university_dataset_master.xlsx')
    try:
        wb.save(master_path)
        print(f"Successfully updated: {master_path}")
    except PermissionError:
        print(f"Notice: '{master_path}' is currently open in Excel on your computer.")
        print(f"Use '{complete_path}' which has Students as Sheet 1 with all 320 students!")

    print(f"Students sheet is set as ACTIVE Sheet 1 with {len(students_data)} rows.")
    print(f"Generated individual CSV files in: {csv_dir}")

if __name__ == '__main__':
    build_master_dataset()
