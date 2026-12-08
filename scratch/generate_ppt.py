import os
import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE

def create_deck():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # Color Palette
    BG_DARK = RGBColor(15, 23, 42)      # Slate 900
    BG_CARD = RGBColor(30, 41, 59)      # Slate 800
    BG_CARD_LIGHT = RGBColor(51, 65, 85) # Slate 700
    TEXT_WHITE = RGBColor(255, 255, 255)
    TEXT_MUTED = RGBColor(148, 163, 184) # Slate 400
    ACCENT_BLUE = RGBColor(56, 189, 248) # Sky 400
    ACCENT_INDIGO = RGBColor(99, 102, 241) # Indigo 500
    ACCENT_GREEN = RGBColor(52, 211, 153) # Emerald 400
    ACCENT_AMBER = RGBColor(251, 191, 36) # Amber 400
    BORDER_COLOR = RGBColor(71, 85, 105) # Slate 600

    blank_slide_layout = prs.slide_layouts[6]

    def set_slide_background(slide):
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5))
        bg.fill.solid()
        bg.fill.fore_color.rgb = BG_DARK
        bg.line.color.rgb = BG_DARK
        return bg

    def add_header(slide, title_text, category_text="SRM UNIVERSITY-AP  |  UROP CSE PROJECT"):
        # Category / Pill
        cat_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.5), Inches(0.4))
        tf_cat = cat_box.text_frame
        tf_cat.word_wrap = True
        p_cat = tf_cat.paragraphs[0]
        p_cat.text = category_text.upper()
        p_cat.font.size = Pt(10)
        p_cat.font.bold = True
        p_cat.font.color.rgb = ACCENT_BLUE

        # Main Title
        title_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.7), Inches(11.5), Inches(0.7))
        tf_title = title_box.text_frame
        tf_title.word_wrap = True
        p_title = tf_title.paragraphs[0]
        p_title.text = title_text
        p_title.font.size = Pt(22)
        p_title.font.bold = True
        p_title.font.color.rgb = TEXT_WHITE

    def add_card(slide, left, top, width, height, bg_color=BG_CARD, border_color=BORDER_COLOR):
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
        card.fill.solid()
        card.fill.fore_color.rgb = bg_color
        card.line.color.rgb = border_color
        card.line.width = Pt(1.5)
        return card

    # =========================================================================
    # SLIDE 1: TITLE SLIDE
    # =========================================================================
    s1 = prs.slides.add_slide(blank_slide_layout)
    set_slide_background(s1)

    # Accent decorative bar
    bar = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.0), Inches(0.15), Inches(5.2))
    bar.fill.solid()
    bar.fill.fore_color.rgb = ACCENT_INDIGO
    bar.line.fill.background()

    # Title & Subtitle box
    t_box = s1.shapes.add_textbox(Inches(1.2), Inches(1.0), Inches(11.3), Inches(2.8))
    tf = t_box.text_frame
    tf.word_wrap = True

    p0 = tf.paragraphs[0]
    p0.text = "UNDERGRADUATE RESEARCH OPPORTUNITY PROJECT (UROP)"
    p0.font.size = Pt(12)
    p0.font.bold = True
    p0.font.color.rgb = ACCENT_BLUE

    p1 = tf.add_paragraph()
    p1.text = "Automated B.Tech Laboratory TA Allocation &\nConflict-Free Timetable Generation System"
    p1.font.size = Pt(28)
    p1.font.bold = True
    p1.font.color.rgb = TEXT_WHITE

    p2 = tf.add_paragraph()
    p2.text = "An AI-Driven Multi-Tier Constraint Satisfaction (CP-SAT) Engine for Institutional Academic Operations"
    p2.font.size = Pt(14)
    p2.font.color.rgb = TEXT_MUTED

    # Authors Card
    add_card(s1, 1.2, 4.0, 5.3, 2.2)
    a_box = s1.shapes.add_textbox(Inches(1.4), Inches(4.1), Inches(4.9), Inches(2.0))
    tf_a = a_box.text_frame
    tf_a.word_wrap = True
    pa0 = tf_a.paragraphs[0]
    pa0.text = "PROJECT TEAM (B.Tech CSE)"
    pa0.font.size = Pt(11)
    pa0.font.bold = True
    pa0.font.color.rgb = ACCENT_GREEN

    members = [
        ("Akshaya Kirti Krovvidi", "AP22110010599"),
        ("Sriya Palla", "AP22110010705"),
        ("Nipun Sai Kokonda", "AP22110010675"),
    ]
    for name, reg in members:
        p = tf_a.add_paragraph()
        p.text = f"- {name} ({reg})"
        p.font.size = Pt(11)
        p.font.color.rgb = TEXT_WHITE

    # Guidance & University Card
    add_card(s1, 6.8, 4.0, 5.7, 2.2)
    g_box = s1.shapes.add_textbox(Inches(7.0), Inches(4.1), Inches(5.3), Inches(2.0))
    tf_g = g_box.text_frame
    tf_g.word_wrap = True
    pg0 = tf_g.paragraphs[0]
    pg0.text = "INSTITUTION & SUPERVISION"
    pg0.font.size = Pt(11)
    pg0.font.bold = True
    pg0.font.color.rgb = ACCENT_AMBER

    p_guide = tf_g.add_paragraph()
    p_guide.text = "Project Guide: Dr. UROP Guide Name"
    p_guide.font.size = Pt(11)
    p_guide.font.color.rgb = TEXT_WHITE

    p_hod = tf_g.add_paragraph()
    p_hod.text = "Head of Department: Dr. V. M. Manikandan"
    p_hod.font.size = Pt(11)
    p_hod.font.color.rgb = TEXT_WHITE

    p_dept = tf_g.add_paragraph()
    p_dept.text = "Department of Computer Science & Engineering\nSchool of Engineering & Sciences, SRM University-AP"
    p_dept.font.size = Pt(10)
    p_dept.font.color.rgb = TEXT_MUTED

    # =========================================================================
    # SLIDE 2: EXECUTIVE SUMMARY & PROBLEM CONTEXT
    # =========================================================================
    s2 = prs.slides.add_slide(blank_slide_layout)
    set_slide_background(s2)
    add_header(s2, "Executive Summary: The Institutional Scheduling Bottleneck")

    # Card 1: The Problem
    add_card(s2, 0.8, 1.6, 3.6, 5.2)
    box1 = s2.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(3.2), Inches(4.8))
    tf1 = box1.text_frame
    tf1.word_wrap = True
    p = tf1.paragraphs[0]
    p.text = "The Real-World Challenge"
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = ACCENT_AMBER

    points1 = [
        "Large university computer science departments face an intractable combinatorial allocation problem.",
        "Hundreds of postgraduate scholars (M.Tech and Ph.D.) must be assigned to laboratory sessions under strict fellowship rules.",
        "Manual timetable scheduling requires days of trial-and-error, frequently resulting in human error, double-bookings, and workload disputes.",
        "Mathematically NP-hard: Exponential combination explosion with over 100,000 variable states."
    ]
    for pt in points1:
        p = tf1.add_paragraph()
        p.text = f"- {pt}"
        p.font.size = Pt(11)
        p.font.color.rgb = TEXT_MUTED

    # Card 2: Operating Scale
    add_card(s2, 4.8, 1.6, 3.6, 5.2)
    box2 = s2.shapes.add_textbox(Inches(5.0), Inches(1.8), Inches(3.2), Inches(4.8))
    tf2 = box2.text_frame
    tf2.word_wrap = True
    p = tf2.paragraphs[0]
    p.text = "Operating Scale"
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = ACCENT_BLUE

    metrics = [
        ("500 Lab Sessions", "Scheduled across 20 institutional weekly time slots."),
        ("200 Scholars", "100 M.Tech scholars + 100 Ph.D. research scholars."),
        ("29 Laboratories", "Physical computing rooms with workstation limits."),
        ("30 Supervising Faculty", "Professors overseeing lab pedagogy & examinations."),
        ("138 B.Tech Sections", "1st to 4th-year cohorts with synchronized curriculum.")
    ]
    for title, desc in metrics:
        p = tf2.add_paragraph()
        p.text = f"- {title}: "
        p.font.bold = True
        p.font.size = Pt(11)
        p.font.color.rgb = TEXT_WHITE
        p_desc = tf2.add_paragraph()
        p_desc.text = f"  {desc}"
        p_desc.font.size = Pt(10)
        p_desc.font.color.rgb = TEXT_MUTED

    # Card 3: The Solution
    add_card(s2, 8.8, 1.6, 3.7, 5.2)
    box3 = s2.shapes.add_textbox(Inches(9.0), Inches(1.8), Inches(3.3), Inches(4.8))
    tf3 = box3.text_frame
    tf3.word_wrap = True
    p = tf3.paragraphs[0]
    p.text = "Our Proposed Solution"
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = ACCENT_GREEN

    points3 = [
        "Automated Multi-Tier Constraint Satisfaction (CP-SAT) optimization platform.",
        "Guarantees 100% hard constraint enforcement: zero room, faculty, or TA conflicts.",
        "Strictly delivers required weekly hours: 4 hrs for M.Tech, 6 hrs for Ph.D. scholars.",
        "Lexicographic 7-pass objective ranking maximizing guide & domain congruence.",
        "High-performance architecture: executes full 500-session allocation in under 10 seconds."
    ]
    for pt in points3:
        p = tf3.add_paragraph()
        p.text = f"- {pt}"
        p.font.size = Pt(11)
        p.font.color.rgb = TEXT_MUTED

    # =========================================================================
    # SLIDE 3: PROBLEM FORMULATION & COMPREHENSIVE CONSTRAINTS
    # =========================================================================
    s3 = prs.slides.add_slide(blank_slide_layout)
    set_slide_background(s3)
    add_header(s3, "Problem Formulation: Multi-Tier Academic Constraints")

    # Hard Constraints Card (Left)
    add_card(s3, 0.8, 1.6, 5.7, 5.2)
    b_hard = s3.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(5.3), Inches(4.8))
    tf_h = b_hard.text_frame
    tf_h.word_wrap = True
    p = tf_h.paragraphs[0]
    p.text = "MANDATORY HARD CONSTRAINTS (Zero Violations Allowed)"
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = RGBColor(248, 113, 113) # Red 400

    h_items = [
        ("Curricular Scope Boundary", "M.Tech TAs eligible only for Year-1 C Programming; Ph.D. scholars eligible only for Years 2, 3, and 4 advanced labs."),
        ("Strict Workload Commitment", "Every M.Tech scholar must receive exactly 2 slots (4 hours/wk); every Ph.D. scholar must receive exactly 3 slots (6 hours/wk)."),
        ("Single TA Staffing", "Each lab session must have exactly one qualified teaching assistant allocated."),
        ("TA Time-Slot Exclusivity", "No student TA can be scheduled for multiple lab sessions during the same institutional time slot."),
        ("Physical Room & Faculty Integrity", "Zero laboratory room double-bookings and zero faculty supervisor double-bookings across all 20 time slots.")
    ]
    for t, d in h_items:
        p1 = tf_h.add_paragraph()
        p1.text = f"- {t}"
        p1.font.bold = True
        p1.font.size = Pt(11)
        p1.font.color.rgb = TEXT_WHITE
        p2 = tf_h.add_paragraph()
        p2.text = f"  {d}"
        p2.font.size = Pt(10)
        p2.font.color.rgb = TEXT_MUTED

    # Soft Constraints Card (Right)
    add_card(s3, 6.8, 1.6, 5.7, 5.2)
    b_soft = s3.shapes.add_textbox(Inches(7.0), Inches(1.8), Inches(5.3), Inches(4.8))
    tf_s = b_soft.text_frame
    tf_s.word_wrap = True
    p = tf_s.paragraphs[0]
    p.text = "HIERARCHICAL SOFT OBJECTIVES (Optimized Lexicographically)"
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = ACCENT_BLUE

    s_items = [
        ("Tier 1: 100% Session Staffing", "Minimize slack variables U_j to maximize the number of operational sessions staffed."),
        ("Tier 2: Advisor / Guide Matching", "Maximize alignment where a research scholar assists their thesis dissertation advisor's lab."),
        ("Tier 3: Research Domain Congruence", "Match scholar's specialized research area (AI/ML, Networks, Systems) with course domain."),
        ("Tier 4: Student Ranked Preferences", "Incorporate scholar preference ranks (Ranks 1 to 5) for elective and core lab subjects."),
        ("Tier 5: Prior Teaching Experience", "Reward documented prior teaching experience to maintain laboratory instruction quality."),
        ("Tier 6: Workload Distribution Balance", "Minimize allocation disparity spread (L_max - L_min)."),
        ("Tier 7: Deterministic Ordering", "Fixed registration number tie-breaking for 100% reproducible solutions.")
    ]
    for t, d in s_items:
        p1 = tf_s.add_paragraph()
        p1.text = f"- {t}"
        p1.font.bold = True
        p1.font.size = Pt(11)
        p1.font.color.rgb = TEXT_WHITE
        p2 = tf_s.add_paragraph()
        p2.text = f"  {d}"
        p2.font.size = Pt(10)
        p2.font.color.rgb = TEXT_MUTED

    # =========================================================================
    # SLIDE 4: CURRICULAR ELIGIBILITY & WORKLOAD MATHEMATICS
    # =========================================================================
    s4 = prs.slides.add_slide(blank_slide_layout)
    set_slide_background(s4)
    add_header(s4, "Curricular Eligibility & Mathematical Capacity Alignment")

    # Left: M.Tech & PhD Scope Rules
    add_card(s4, 0.8, 1.6, 5.7, 5.2)
    b4_l = s4.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(5.3), Inches(4.8))
    tf4_l = b4_l.text_frame
    tf4_l.word_wrap = True
    p = tf4_l.paragraphs[0]
    p.text = "Postgraduate Degree Curricular Division"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = ACCENT_INDIGO

    p = tf4_l.add_paragraph()
    p.text = "\n1. M.Tech Teaching Assistants (100 Students):"
    p.font.bold = True
    p.font.size = Pt(12)
    p.font.color.rgb = ACCENT_AMBER
    p = tf4_l.add_paragraph()
    p.text = "   * Target Subject: Strictly 1st-Year CSE101 (C Programming Lab)\n   * Ineligible for: 2nd, 3rd, and 4th Year advanced courses\n   * Workload Commitment: 2 slots/week = 4 hours/week\n   * Total M.Tech Demand: 100 students x 2 slots = 200 Sessions"
    p.font.size = Pt(10)
    p.font.color.rgb = TEXT_WHITE

    p = tf4_l.add_paragraph()
    p.text = "\n2. Ph.D. Research Scholars (100 Students):"
    p.font.bold = True
    p.font.size = Pt(12)
    p.font.color.rgb = ACCENT_GREEN
    p = tf4_l.add_paragraph()
    p.text = "   * Target Subjects: 2nd, 3rd, and 4th-Year labs (DAA, OS, Networks, ML, DL, Big Data, Edge Computing)\n   * Ineligible for: 1st-Year basic C programming\n   * Workload Commitment: 3 slots/week = 6 hours/week\n   * Total Ph.D. Demand: 100 students x 3 slots = 300 Sessions"
    p.font.size = Pt(10)
    p.font.color.rgb = TEXT_WHITE

    # Right: Institutional Time Slot & Resource Grid
    add_card(s4, 6.8, 1.6, 5.7, 5.2)
    b4_r = s4.shapes.add_textbox(Inches(7.0), Inches(1.8), Inches(5.3), Inches(4.8))
    tf4_r = b4_r.text_frame
    tf4_r.word_wrap = True
    p = tf4_r.paragraphs[0]
    p.text = "Capacity vs. Demand Proof"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = ACCENT_BLUE

    proof_points = [
        ("Institutional Time Matrix", "5 Days (Mon-Fri) x 4 Slots/day = 20 Weekly Time Slots.\n  Slot 1: 09:00-11:00 | Slot 2: 11:00-13:00\n  Slot 3: 13:00-15:00 | Slot 4: 15:00-17:00"),
        ("Total Session Demand", "200 (Year 1) + 300 (Years 2-4) = 500 Lab Sessions.\n  Each time slot requires exactly 25 parallel sessions:\n  - 10 Year-1 sessions + 15 Years 2-4 sessions."),
        ("Physical Room Capacity", "29 Computing Labs available.\n  25 required rooms <= 29 available rooms.\n  Leaves 4 free buffer labs in every time slot."),
        ("Faculty Supervisor Capacity", "30 Faculty members available.\n  25 required faculty <= 30 available faculty.\n  Leaves 5 free buffer faculty in every time slot.")
    ]
    for t, d in proof_points:
        p1 = tf4_r.add_paragraph()
        p1.text = f"\n- {t}:"
        p1.font.bold = True
        p1.font.size = Pt(11)
        p1.font.color.rgb = TEXT_WHITE
        p2 = tf4_r.add_paragraph()
        p2.text = f"  {d}"
        p2.font.size = Pt(10)
        p2.font.color.rgb = TEXT_MUTED

    # =========================================================================
    # SLIDE 5: SYSTEM ARCHITECTURE & FULL-STACK IMPLEMENTATION
    # =========================================================================
    s5 = prs.slides.add_slide(blank_slide_layout)
    set_slide_background(s5)
    add_header(s5, "System Architecture: End-to-End Enterprise Flow")

    # Arch box 1: Frontend
    add_card(s5, 0.8, 1.6, 3.6, 5.2)
    b5_1 = s5.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(3.2), Inches(4.8))
    tf5_1 = b5_1.text_frame
    tf5_1.word_wrap = True
    p = tf5_1.paragraphs[0]
    p.text = "1. Frontend Layer"
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = ACCENT_BLUE

    p = tf5_1.add_paragraph()
    p.text = "- React 18 + TypeScript + Vite\n- Tailwind CSS Modern Glassmorphism\n- Admin Portal:\n  * Single-Click Timetable Generator\n  * Master Timetable Explorer\n  * Multi-dimensional filtering\n  * Dataset Import / Export\n- Student Portal:\n  * TA Workload Commitment Card\n  * Real-time Fulfillment Badges\n  * Interactive Preference Collector\n  * Personal Schedule View\n- Axios with JWT Interceptors"
    p.font.size = Pt(10)
    p.font.color.rgb = TEXT_MUTED

    # Arch box 2: Backend
    add_card(s5, 4.8, 1.6, 3.6, 5.2)
    b5_2 = s5.shapes.add_textbox(Inches(5.0), Inches(1.8), Inches(3.2), Inches(4.8))
    tf5_2 = b5_2.text_frame
    tf5_2.word_wrap = True
    p = tf5_2.paragraphs[0]
    p.text = "2. Backend Services"
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = ACCENT_INDIGO

    p = tf5_2.add_paragraph()
    p.text = "- FastAPI (Python 3.11+)\n- Asynchronous REST Routers\n- RBAC Authentication:\n  * ADMIN, STUDENT, FACULTY\n  * bcrypt password hashing\n  * PyJWT access & refresh tokens\n- Core Services:\n  * DatasetImportService (Vectorized)\n  * EligibilityService (Target-Pooled)\n  * TimetableQueryService\n  * ExportService (Multi-sheet Excel)\n- SQLAlchemy 2.0 ORM\n  * AsyncSession + SyncSession"
    p.font.size = Pt(10)
    p.font.color.rgb = TEXT_MUTED

    # Arch box 3: Solver & DB
    add_card(s5, 8.8, 1.6, 3.7, 5.2)
    b5_3 = s5.shapes.add_textbox(Inches(9.0), Inches(1.8), Inches(3.3), Inches(4.8))
    tf5_3 = b5_3.text_frame
    tf5_3.word_wrap = True
    p = tf5_3.paragraphs[0]
    p.text = "3. Solver & Database"
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = ACCENT_GREEN

    p = tf5_3.add_paragraph()
    p.text = "- Google OR-Tools CP-SAT\n- Multi-threaded search workers (8)\n- Warm-start greedy heuristic hints\n- Lexicographic 7-pass engine\n- Exact equality lock propagation\n- Database (SQLite / Postgres):\n  * 16 Relational Tables\n  * WAL mode for high concurrency\n  * Enforced Foreign Keys & Indexes\n  * Unique composite constraints for room, faculty & section slots"
    p.font.size = Pt(10)
    p.font.color.rgb = TEXT_MUTED

    # =========================================================================
    # SLIDE 6: MATHEMATICAL ENGINE (CP-SAT FORMULATION)
    # =========================================================================
    s6 = prs.slides.add_slide(blank_slide_layout)
    set_slide_background(s6)
    add_header(s6, "Mathematical Engine: CP-SAT Decision Variables & Equations")

    # Variables Card
    add_card(s6, 0.8, 1.6, 5.7, 5.2)
    b6_l = s6.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(5.3), Inches(4.8))
    tf6_l = b6_l.text_frame
    tf6_l.word_wrap = True
    p = tf6_l.paragraphs[0]
    p.text = "Decision Variables & Sets"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = ACCENT_BLUE

    eq_desc = [
        ("Candidate Assignment Variable", "X[s, j] in {0, 1} for all s in C_j, j in J\nEquals 1 if student s is assigned to lab session j; 0 otherwise."),
        ("Slack / Unassigned Variable", "U[j] in {0, 1} for all j in J\nEquals 1 if session j is unassigned; 0 if successfully staffed."),
        ("Candidate Domain Filtering", "C_j subset S filtered by degree program:\n- For j in Year 1: C_j subset S_mtech\n- For j in Years 2-4: C_j subset S_phd"),
        ("Search Space Dimensions", "Total Sessions |J| = 500\nTotal Students |S| = 200 (100 M.Tech + 100 Ph.D.)\nActive Variables = 200x100 + 300x100 = 50,000 booleans.")
    ]
    for t, d in eq_desc:
        p1 = tf6_l.add_paragraph()
        p1.text = f"\n- {t}:"
        p1.font.bold = True
        p1.font.size = Pt(11)
        p1.font.color.rgb = TEXT_WHITE
        p2 = tf6_l.add_paragraph()
        p2.text = f"  {d}"
        p2.font.size = Pt(10)
        p2.font.color.rgb = TEXT_MUTED

    # Equations Card
    add_card(s6, 6.8, 1.6, 5.7, 5.2)
    b6_r = s6.shapes.add_textbox(Inches(7.0), Inches(1.8), Inches(5.3), Inches(4.8))
    tf6_r = b6_r.text_frame
    tf6_r.word_wrap = True
    p = tf6_r.paragraphs[0]
    p.text = "Mathematical Formulations"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = ACCENT_INDIGO

    math_eqs = [
        ("1. Single TA Staffing Rule", "SUM(s in C_j) X[s, j] + U[j] == 1, for all j in J\n(Guarantees exactly one TA per session or flags slack)"),
        ("2. Time-Slot Non-Overlap Rule", "SUM(j in Slot(t)) X[s, j] <= 1, for all s in S, for all t in T\n(Prevents any TA from being in two places at once)"),
        ("3. Exact M.Tech Workload Rule", "SUM(j in J) X[s, j] == 2, for all s in S_mtech\n(Guarantees exactly 2 slots = 4 hours of weekly work)"),
        ("4. Exact Ph.D. Workload Rule", "SUM(j in J) X[s, j] == 3, for all s in S_phd\n(Guarantees exactly 3 slots = 6 hours of weekly work)")
    ]
    for t, d in math_eqs:
        p1 = tf6_r.add_paragraph()
        p1.text = f"\n- {t}:"
        p1.font.bold = True
        p1.font.size = Pt(11)
        p1.font.color.rgb = ACCENT_GREEN
        p2 = tf6_r.add_paragraph()
        p2.text = f"  {d}"
        p2.font.size = Pt(10)
        p2.font.color.rgb = TEXT_WHITE

    # =========================================================================
    # SLIDE 7: LEXICOGRAPHIC 7-PASS OPTIMIZATION PIPELINE
    # =========================================================================
    s7 = prs.slides.add_slide(blank_slide_layout)
    set_slide_background(s7)
    add_header(s7, "Lexicographic Optimization: 7 Sequential Solves")

    # Table of 7 Passes
    rows, cols = 8, 5
    table_shape = s7.shapes.add_table(rows, cols, Inches(0.8), Inches(1.6), Inches(11.7), Inches(5.2))
    table = table_shape.table

    # Column widths
    table.columns[0].width = Inches(1.0)
    table.columns[1].width = Inches(3.2)
    table.columns[2].width = Inches(1.8)
    table.columns[3].width = Inches(3.2)
    table.columns[4].width = Inches(2.5)

    headers = ["Pass", "Objective Name", "Type", "Mathematical Goal", "Exact Lock Added"]
    for col_idx, h in enumerate(headers):
        cell = table.cell(0, col_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = BG_CARD_LIGHT
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.bold = True
        p.font.size = Pt(11)
        p.font.color.rgb = ACCENT_BLUE

    pass_data = [
        ("Pass 1", "Maximize Session Staffing", "MAXIMIZE", "MAX SUM(X_s,j) (Minimizes U_j)", "SUM X_s,j == OPT1 (500/500)"),
        ("Pass 2", "Maximize Guide Matches", "MAXIMIZE", "MAX SUM GuideMatch(s,j) * X", "GuideMatches == OPT2 (221)"),
        ("Pass 3", "Maximize Domain Matches", "MAXIMIZE", "MAX SUM DomainMatch(s,j) * X", "DomainMatches == OPT3 (345)"),
        ("Pass 4", "Maximize Ranked Preferences", "MAXIMIZE", "MAX SUM W_pref(s,j) * X", "PrefScore == OPT4"),
        ("Pass 5", "Maximize Lab Experience", "MAXIMIZE", "MAX SUM W_exp(s,j) * X", "ExpScore == OPT5"),
        ("Pass 6", "Minimize Workload Imbalance", "MINIMIZE", "MIN (L_max - L_min)", "WorkloadSpread <= OPT6 (<=1)"),
        ("Pass 7", "Deterministic Tie-Break", "MAXIMIZE", "MAX SUM (N - idx) * L_s", "Deterministic Unique Optimum"),
    ]

    for row_idx, data in enumerate(pass_data, start=1):
        for col_idx, text in enumerate(data):
            cell = table.cell(row_idx, col_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = BG_CARD if row_idx % 2 == 1 else BG_DARK
            p = cell.text_frame.paragraphs[0]
            p.text = text
            p.font.size = Pt(10)
            p.font.color.rgb = TEXT_WHITE if col_idx != 1 else ACCENT_AMBER

    # =========================================================================
    # SLIDE 8: SPEEDUP & PERFORMANCE INNOVATIONS
    # =========================================================================
    s8 = prs.slides.add_slide(blank_slide_layout)
    set_slide_background(s8)
    add_header(s8, "Performance Engineering: Speedup from 107s down to 8.6s")

    # 4 Innovation Cards
    cards_data = [
        ("1. Precomputed Single-Hash Bcrypt", "107.46s -> 0.58s (>200x Faster)",
         "Original: Row-by-row bcrypt hashing executed 320 times sequentially.\nOptimized: Precomputed default hash ('Student@123') once outside loop. Ingestion drops to sub-second.", ACCENT_GREEN),
        ("2. Batch Vectorized SQL Ingestion", "1,500+ SQL queries -> 6 Bulk Queries",
         "Eliminated N+1 roundtrips. Pre-fetched departments, faculties, labs, and sections into in-memory dictionary lookup caches for instantaneous O(1) resolution.", ACCENT_BLUE),
        ("3. Curricular Target Pooling", "4.57s -> 0.79s (Graph Construction)",
         "Pruned impossible pairings during graph build: evaluated Year-1 sessions only against M.Tech candidates, and Years 2-4 only against Ph.D. scholars, cutting graph complexity by 50%.", ACCENT_INDIGO),
        ("4. Warm-Start Heuristics & 8 Workers", "100% Feasible Solution in <15ms",
         "Constructs a greedy initial feasible hint satisfying hard constraints immediately. Fed into multi-threaded CP-SAT (8 parallel workers) to solve all 7 passes in 8.63 seconds.", ACCENT_AMBER)
    ]

    for idx, (title, stat, desc, col) in enumerate(cards_data):
        row = idx // 2
        col_pos = idx % 2
        x = 0.8 + col_pos * 6.0
        y = 1.6 + row * 2.7
        add_card(s8, x, y, 5.7, 2.5)

        box = s8.shapes.add_textbox(Inches(x + 0.2), Inches(y + 0.2), Inches(5.3), Inches(2.1))
        tf = box.text_frame
        tf.word_wrap = True

        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(13)
        p.font.bold = True
        p.font.color.rgb = col

        p = tf.add_paragraph()
        p.text = stat
        p.font.size = Pt(11)
        p.font.bold = True
        p.font.color.rgb = TEXT_WHITE

        p = tf.add_paragraph()
        p.text = desc
        p.font.size = Pt(9.5)
        p.font.color.rgb = TEXT_MUTED

    # =========================================================================
    # SLIDE 9: EXPERIMENTAL RESULTS & BENCHMARKS
    # =========================================================================
    s9 = prs.slides.add_slide(blank_slide_layout)
    set_slide_background(s9)
    add_header(s9, "Experimental Results: 100% Allocation & Zero Conflicts")

    # Left: Benchmark Metrics
    add_card(s9, 0.8, 1.6, 5.7, 5.2)
    b9_l = s9.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(5.3), Inches(4.8))
    tf9_l = b9_l.text_frame
    tf9_l.word_wrap = True
    p = tf9_l.paragraphs[0]
    p.text = "Operational Metrics & Verification"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = ACCENT_GREEN

    res_metrics = [
        ("Total Sessions Processed", "500 Lab Sessions"),
        ("Total Sessions Staffed", "500 / 500 (100% Staffing Ratio)"),
        ("Unassigned / Dropped Sessions", "0 Sessions (Zero Deficit)"),
        ("M.Tech Workload Fulfillment", "100 / 100 scholars have exactly 2 slots (4 hrs)"),
        ("Ph.D. Workload Fulfillment", "100 / 100 scholars have exactly 3 slots (6 hrs)"),
        ("Guide-Advisor Matches", "221 Sessions (TAs supervised by own Guide)"),
        ("Research Domain Congruence", "345 Sessions (Specialization matches course)"),
        ("Physical Room & Faculty Clashes", "0 Clashes across all 20 time slots")
    ]
    for label, val in res_metrics:
        p1 = tf9_l.add_paragraph()
        p1.text = f"- {label}: "
        p1.font.bold = True
        p1.font.size = Pt(10.5)
        p1.font.color.rgb = TEXT_WHITE
        p2 = tf9_l.add_paragraph()
        p2.text = f"  -> {val}"
        p2.font.size = Pt(10)
        p2.font.bold = True
        p2.font.color.rgb = ACCENT_BLUE

    # Right: Pipeline Execution Timing
    add_card(s9, 6.8, 1.6, 5.7, 5.2)
    b9_r = s9.shapes.add_textbox(Inches(7.0), Inches(1.8), Inches(5.3), Inches(4.8))
    tf9_r = b9_r.text_frame
    tf9_r.word_wrap = True
    p = tf9_r.paragraphs[0]
    p.text = "End-to-End Pipeline Latency"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = ACCENT_BLUE

    timings = [
        ("Phase 1: Dataset Import & Ingestion", "0.58 Seconds", "Parses 6 Excel sheets, precomputes user auth, bulk inserts 500 sessions and 200 students into database."),
        ("Phase 2: Candidate Graph Construction", "0.79 Seconds", "Evaluates curricular eligibility, exception availability, preferences, and experience for 50,000 pairs."),
        ("Phase 3: CP-SAT Optimization Solver", "8.63 Seconds", "Executes 7 sequential passes with multi-threaded search, solving all 500 slots to optimality."),
        ("Total End-to-End Execution Time", "10.00 Seconds", "Complete transition from raw Excel upload to full master timetable publication in 10 seconds.")
    ]
    for stage, t_val, expl in timings:
        p1 = tf9_r.add_paragraph()
        p1.text = f"\n- {stage}: {t_val}"
        p1.font.bold = True
        p1.font.size = Pt(11)
        p1.font.color.rgb = ACCENT_AMBER if "Total" in stage else ACCENT_GREEN
        p2 = tf9_r.add_paragraph()
        p2.text = f"  {expl}"
        p2.font.size = Pt(9.5)
        p2.font.color.rgb = TEXT_MUTED

    # =========================================================================
    # SLIDE 10: USER INTERFACE & DEMONSTRATION HIGHLIGHTS
    # =========================================================================
    s10 = prs.slides.add_slide(blank_slide_layout)
    set_slide_background(s10)
    add_header(s10, "User Experience: Clean, Responsive Web Interface")

    # UI Card 1: Admin
    add_card(s10, 0.8, 1.6, 5.7, 5.2)
    b10_l = s10.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(5.3), Inches(4.8))
    tf10_l = b10_l.text_frame
    tf10_l.word_wrap = True
    p = tf10_l.paragraphs[0]
    p.text = "Admin Management Portal"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = ACCENT_INDIGO

    admin_features = [
        ("Single-Click Generator", "Streamlined interface with real-time visual solver telemetry replacing cluttered multi-field controls."),
        ("Master Timetable Explorer", "Multi-filter matrix viewing schedules by day of week, slot index, B.Tech year, subject, room, faculty, or student TA."),
        ("Dataset Management", "Drag-and-drop Excel workbook ingestion with instant syntax and integrity validation reporting."),
        ("Conflict Diagnostic Center", "Automated categorization of unstaffed sessions (Category A: Ineligible, Category B: Unavailable)."),
        ("One-Click Excel Export", "Full institutional timetable download formatted ready for departmental circulars.")
    ]
    for t, d in admin_features:
        p = tf10_l.add_paragraph()
        p.text = f"- {t}:"
        p.font.bold = True
        p.font.size = Pt(11)
        p.font.color.rgb = TEXT_WHITE
        p = tf10_l.add_paragraph()
        p.text = f"  {d}"
        p.font.size = Pt(10)
        p.font.color.rgb = TEXT_MUTED

    # UI Card 2: Student
    add_card(s10, 6.8, 1.6, 5.7, 5.2)
    b10_r = s10.shapes.add_textbox(Inches(7.0), Inches(1.8), Inches(5.3), Inches(4.8))
    tf10_r = b10_r.text_frame
    tf10_r.word_wrap = True
    p = tf10_r.paragraphs[0]
    p.text = "Student Scholar Portal"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = ACCENT_BLUE

    student_features = [
        ("TA Workload Commitment Card", "Prominent real-time widget tracking allocated slots vs. required slots (2 slots for M.Tech, 3 slots for Ph.D.) and weekly hours (4 hrs / 6 hrs)."),
        ("100% Fulfillment Badge", "Instant visual confirmation that the student has fulfilled their required teaching fellowship terms."),
        ("Personal Schedule Timetable", "Direct schedule overview detailing day, time slot (e.g. 09:00-11:00), subject, lab room, and faculty supervisor."),
        ("Streamlined Preference Form", "Simple ranked dropdowns for elective subjects and prior teaching experience."),
        ("Availability Exception Logger", "Easy submission of valid academic leaves (e.g., Doctoral Review Meetings).")
    ]
    for t, d in student_features:
        p = tf10_r.add_paragraph()
        p.text = f"- {t}:"
        p.font.bold = True
        p.font.size = Pt(11)
        p.font.color.rgb = TEXT_WHITE
        p = tf10_r.add_paragraph()
        p.text = f"  {d}"
        p.font.size = Pt(10)
        p.font.color.rgb = TEXT_MUTED

    # =========================================================================
    # SLIDE 11: CONCLUSION & FUTURE SCOPE
    # =========================================================================
    s11 = prs.slides.add_slide(blank_slide_layout)
    set_slide_background(s11)
    add_header(s11, "Conclusion & Future Scope")

    # Conclusion Card (Left)
    add_card(s11, 0.8, 1.6, 5.7, 5.2)
    b11_l = s11.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(5.3), Inches(4.8))
    tf11_l = b11_l.text_frame
    tf11_l.word_wrap = True
    p = tf11_l.paragraphs[0]
    p.text = "Key Project Achievements"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = ACCENT_GREEN

    conclusions = [
        "100% Automated Scheduling: Successfully eliminated days of error-prone manual scheduling for 500 lab sessions.",
        "Strict Policy Adherence: 100% of M.Tech scholars receive exactly 4 hours (2 slots), and 100% of Ph.D. scholars receive exactly 6 hours (3 slots).",
        "Zero Room & Faculty Conflicts: Full satisfaction of institutional physical constraints across 29 laboratories and 30 faculty.",
        "Lexicographic Quality: Achieved 221 faculty advisor matches and 345 domain specializations without compromising hard rules.",
        "Sub-10s Scalability: Optimized data and solver pipeline delivering complete timetable turnaround in 8.6 seconds."
    ]
    for c in conclusions:
        p = tf11_l.add_paragraph()
        p.text = f"- {c}"
        p.font.size = Pt(10.5)
        p.font.color.rgb = TEXT_WHITE

    # Future Scope Card (Right)
    add_card(s11, 6.8, 1.6, 5.7, 5.2)
    b11_r = s11.shapes.add_textbox(Inches(7.0), Inches(1.8), Inches(5.3), Inches(4.8))
    tf11_r = b11_r.text_frame
    tf11_r.word_wrap = True
    p = tf11_r.paragraphs[0]
    p.text = "Future Research Directions"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = ACCENT_AMBER

    future_points = [
        ("Dynamic Substitution Engine", "Real-time AI reallocation for emergency scholar medical leave or conference travel."),
        ("Biometric Attendance Integration", "Syncing scheduled lab slots with university biometric and RFID laboratory access gates."),
        ("Cross-Departmental Elective Scaling", "Expanding the solver to support inter-departmental labs (ECE, Mechanical, Bioengineering)."),
        ("Mobile Application Notification System", "Push notifications alerting students and faculty of slot changes or upcoming lab sessions."),
        ("Machine Learning Feedback Loop", "Predicting student preference satisfaction over multiple semesters to auto-tune soft weights.")
    ]
    for t, d in future_points:
        p = tf11_r.add_paragraph()
        p.text = f"- {t}:"
        p.font.bold = True
        p.font.size = Pt(11)
        p.font.color.rgb = TEXT_WHITE
        p = tf11_r.add_paragraph()
        p.text = f"  {d}"
        p.font.size = Pt(10)
        p.font.color.rgb = TEXT_MUTED

    # =========================================================================
    # SLIDE 12: QUESTIONS & ACKNOWLEDGMENT
    # =========================================================================
    s12 = prs.slides.add_slide(blank_slide_layout)
    set_slide_background(s12)

    # Center card
    add_card(s12, 2.0, 1.2, 9.333, 5.1)
    b12 = s12.shapes.add_textbox(Inches(2.3), Inches(1.5), Inches(8.7), Inches(4.5))
    tf12 = b12.text_frame
    tf12.word_wrap = True

    p = tf12.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.text = "ACKNOWLEDGMENT & THANK YOU"
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = ACCENT_BLUE

    p = tf12.add_paragraph()
    p.alignment = PP_ALIGN.CENTER
    p.text = "Questions & Answers"
    p.font.size = Pt(32)
    p.font.bold = True
    p.font.color.rgb = TEXT_WHITE

    p = tf12.add_paragraph()
    p.alignment = PP_ALIGN.CENTER
    p.text = "\nWe express our deepest gratitude to:"
    p.font.size = Pt(12)
    p.font.color.rgb = TEXT_MUTED

    p = tf12.add_paragraph()
    p.alignment = PP_ALIGN.CENTER
    p.text = "- Dr. UROP Guide Name (Project Supervisor)\n- Dr. V. M. Manikandan (Head of Department, CSE)\n- Faculty & Evaluators of the Department of CSE, SRM University-AP"
    p.font.size = Pt(12)
    p.font.color.rgb = TEXT_WHITE

    p = tf12.add_paragraph()
    p.alignment = PP_ALIGN.CENTER
    p.text = "\nProject Authors:\nAkshaya Kirti Krovvidi  |  Sriya Palla  |  Nipun Sai Kokonda"
    p.font.size = Pt(11)
    p.font.color.rgb = ACCENT_GREEN

    # Save Presentation
    output_path = r'c:\Users\nikhi\OneDrive\문서\UROP\UROP_TA_Scheduling_Presentation.pptx'
    prs.save(output_path)
    print(f"Presentation successfully saved to {output_path}")

    # Also save to artifact directory
    artifact_path = r'C:\Users\nikhi\.gemini\antigravity\brain\6ebbccda-2177-4f01-b743-8bde92c4bec4\UROP_TA_Scheduling_Presentation.pptx'
    prs.save(artifact_path)
    print(f"Artifact presentation successfully saved to {artifact_path}")

if __name__ == '__main__':
    create_deck()
