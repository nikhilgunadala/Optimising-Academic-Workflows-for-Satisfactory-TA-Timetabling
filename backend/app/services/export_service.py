import io
import uuid
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.app.models.student import Student
from backend.app.models.session import BTechLabSession
from backend.app.models.timetable import (
    TimetableVersion, TimetableAssignment, TimetableConflict, TimetableStatus
)

# University Palette & Styles
PRIMARY_COLOR = colors.HexColor("#1e3a8a")    # Deep Navy
SECONDARY_COLOR = colors.HexColor("#0284c7")  # Slate Blue
ACCENT_COLOR = colors.HexColor("#e0f2fe")     # Soft Blue Fill
TEXT_DARK = colors.HexColor("#0f172a")
TEXT_MUTED = colors.HexColor("#64748b")
BORDER_COLOR = colors.HexColor("#cbd5e1")
ALERT_RED = colors.HexColor("#dc2626")
ALERT_BG = colors.HexColor("#fee2e2")


class ExportService:

    # =========================================================================
    # 1. TIMETABLE EXCEL EXPORT
    # =========================================================================
    @classmethod
    def generate_timetable_excel(cls, db: Session, version_id: uuid.UUID) -> bytes:
        """
        Generates comprehensive Excel workbook for a timetable version:
        Sheet 1: 'Timetable' (assigned sessions)
        Sheet 2: 'Unassigned' (diagnostic conflicts)
        Sheet 3: 'Summary' (metrics & metadata)
        """
        version = db.get(TimetableVersion, version_id)
        if not version:
            raise ValueError(f"Timetable version '{version_id}' not found.")

        # Load assignments with full session relations
        stmt_assign = (
            select(TimetableAssignment)
            .options(
                joinedload(TimetableAssignment.session).joinedload(BTechLabSession.subject),
                joinedload(TimetableAssignment.session).joinedload(BTechLabSession.laboratory),
                joinedload(TimetableAssignment.session).joinedload(BTechLabSession.faculty),
                joinedload(TimetableAssignment.session).joinedload(BTechLabSession.section),
                joinedload(TimetableAssignment.session).joinedload(BTechLabSession.time_slot),
                joinedload(TimetableAssignment.student),
            )
            .where(TimetableAssignment.version_id == version_id)
        )
        assignments = db.execute(stmt_assign).scalars().all()

        # Load conflicts
        stmt_conflicts = (
            select(TimetableConflict)
            .options(
                joinedload(TimetableConflict.session).joinedload(BTechLabSession.subject),
                joinedload(TimetableConflict.session).joinedload(BTechLabSession.laboratory),
                joinedload(TimetableConflict.session).joinedload(BTechLabSession.faculty),
                joinedload(TimetableConflict.session).joinedload(BTechLabSession.section),
                joinedload(TimetableConflict.session).joinedload(BTechLabSession.time_slot),
            )
            .where(TimetableConflict.version_id == version_id)
        )
        conflicts = db.execute(stmt_conflicts).scalars().all()

        wb = openpyxl.Workbook()

        # Styles
        header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        sub_fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
        sub_font = Font(name="Calibri", size=11, bold=True, color="0F172A")
        thin_border = Border(
            left=Side(style='thin', color='CBD5E1'),
            right=Side(style='thin', color='CBD5E1'),
            top=Side(style='thin', color='CBD5E1'),
            bottom=Side(style='thin', color='CBD5E1')
        )
        center_align = Alignment(horizontal="center", vertical="center")
        left_align = Alignment(horizontal="left", vertical="center")

        # ---------------------------------------------------------------------
        # Sheet 1: Timetable
        # ---------------------------------------------------------------------
        ws_tt = wb.active
        ws_tt.title = "Timetable"
        ws_tt.views.sheetView[0].showGridLines = True

        tt_headers = [
            "Day", "Slot Index", "Time Window", "Subject Code", "Subject Name",
            "B.Tech Year", "Section", "Lab Room", "Lab Building", "Faculty In-Charge",
            "Assigned TA Name", "Assigned TA Roll No", "Degree Program", "Guide Match", "Domain Match"
        ]
        ws_tt.append(tt_headers)

        for col_num in range(1, len(tt_headers) + 1):
            cell = ws_tt.cell(row=1, column=col_num)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = center_align

        # Sort assignments deterministically: Day, Slot, Subject
        sorted_assignments = sorted(
            assignments,
            key=lambda a: (
                a.session.time_slot.day_of_week.value if a.session and a.session.time_slot else "",
                a.session.time_slot.slot_index if a.session and a.session.time_slot else 0,
                a.session.subject.code if a.session and a.session.subject else ""
            )
        )

        for a in sorted_assignments:
            sess = a.session
            slot = sess.time_slot if sess else None
            subj = sess.subject if sess else None
            lab = sess.laboratory if sess else None
            fac = sess.faculty if sess else None
            sec = sess.section if sess else None
            st = a.student

            time_str = f"{slot.start_time.strftime('%H:%M')} - {slot.end_time.strftime('%H:%M')}" if slot else "N/A"
            is_guide = "Yes" if (st and fac and st.guide_faculty_id == fac.id) else "No"
            is_domain = "Yes" if (st and subj and st.department_id == subj.department_id) else "No"
            row_data = [
                slot.day_of_week.value if slot else "",
                slot.slot_index if slot else "",
                time_str,
                subj.code if subj else "",
                subj.name if subj else "",
                sec.btech_year if sec else "",
                sec.section_name if sec else "",
                lab.room_number if lab else "",
                lab.building if lab else "",
                fac.full_name if fac else "",
                st.full_name if st else "",
                st.registration_number if st else "",
                st.degree_program.value if st else "",
                is_guide,
                is_domain
            ]
            ws_tt.append(row_data)

            row_idx = ws_tt.max_row
            for c_idx in range(1, len(row_data) + 1):
                cell = ws_tt.cell(row=row_idx, column=c_idx)
                cell.border = thin_border
                cell.alignment = center_align if c_idx in [1, 2, 3, 6, 7, 13, 14, 15] else left_align

        # Auto-adjust column widths
        for col in ws_tt.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = get_column_letter(col[0].column)
            ws_tt.column_dimensions[col_letter].width = max(max_len + 3, 12)

        # ---------------------------------------------------------------------
        # Sheet 2: Unassigned
        # ---------------------------------------------------------------------
        ws_un = wb.create_sheet(title="Unassigned")
        ws_un.views.sheetView[0].showGridLines = True

        un_headers = [
            "Day", "Slot Index", "Time Window", "Subject Code", "Subject Name",
            "B.Tech Year", "Section", "Lab Room", "Faculty In-Charge",
            "Diagnostic Category", "Diagnostic Message"
        ]
        ws_un.append(un_headers)
        for col_num in range(1, len(un_headers) + 1):
            cell = ws_un.cell(row=1, column=col_num)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = center_align

        for c in conflicts:
            sess = c.session
            slot = sess.time_slot if sess else None
            subj = sess.subject if sess else None
            lab = sess.laboratory if sess else None
            fac = sess.faculty if sess else None
            sec = sess.section if sess else None

            time_str = f"{slot.start_time.strftime('%H:%M')} - {slot.end_time.strftime('%H:%M')}" if slot else "N/A"
            un_row = [
                slot.day_of_week.value if slot else "",
                slot.slot_index if slot else "",
                time_str,
                subj.code if subj else "",
                subj.name if subj else "",
                sec.btech_year if sec else "",
                sec.section_name if sec else "",
                lab.room_number if lab else "",
                fac.full_name if fac else "",
                f"CATEGORY_{c.conflict_category.value}" if c.conflict_category else "",
                c.diagnostic_message or ""
            ]
            ws_un.append(un_row)
            row_idx = ws_un.max_row
            for c_idx in range(1, len(un_row) + 1):
                cell = ws_un.cell(row=row_idx, column=c_idx)
                cell.border = thin_border
                cell.alignment = center_align if c_idx in [1, 2, 3, 6, 7, 10] else left_align

        for col in ws_un.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = get_column_letter(col[0].column)
            ws_un.column_dimensions[col_letter].width = max(max_len + 3, 14)

        # ---------------------------------------------------------------------
        # Sheet 3: Summary
        # ---------------------------------------------------------------------
        ws_sum = wb.create_sheet(title="Summary")
        ws_sum.views.sheetView[0].showGridLines = True

        ws_sum.append(["UNIVERSITY LAB TIMETABLE ALLOCATION - METRIC SUMMARY"])
        ws_sum.merge_cells("A1:B1")
        top_cell = ws_sum.cell(row=1, column=1)
        top_cell.font = Font(name="Calibri", size=14, bold=True, color="1E3A8A")
        top_cell.alignment = left_align

        ws_sum.append([])
        metrics = [
            ("Timetable Version ID", str(version.id)),
            ("Version Tag", version.version_tag),
            ("Status", version.status.value),
            ("Total B.Tech Sessions", version.total_sessions),
            ("Assigned Sessions", version.assigned_sessions),
            ("Unassigned Sessions", version.unassigned_sessions),
            ("Staffing Rate (%)", f"{(version.assigned_sessions / version.total_sessions * 100):.1f}%" if version.total_sessions > 0 else "0%"),
            ("Objective Score (CP-SAT Pass 7)", str(version.objective_score or "N/A")),
            ("Execution Time (ms)", version.execution_time_ms or "N/A"),
            ("Created Timestamp", version.created_at.strftime("%Y-%m-%d %H:%M:%S UTC")),
        ]

        ws_sum.append(["Metric", "Value"])
        ws_sum.cell(row=3, column=1).fill = sub_fill
        ws_sum.cell(row=3, column=1).font = sub_font
        ws_sum.cell(row=3, column=2).fill = sub_fill
        ws_sum.cell(row=3, column=2).font = sub_font

        for label, val in metrics:
            ws_sum.append([label, val])
            r = ws_sum.max_row
            ws_sum.cell(row=r, column=1).border = thin_border
            ws_sum.cell(row=r, column=2).border = thin_border

        ws_sum.column_dimensions["A"].width = 30
        ws_sum.column_dimensions["B"].width = 45

        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()

    # =========================================================================
    # 2. TIMETABLE PDF EXPORT
    # =========================================================================
    @classmethod
    def generate_timetable_pdf(cls, db: Session, version_id: uuid.UUID) -> bytes:
        """
        Generates official university PDF document for a timetable version.
        Uses ReportLab SimpleDocTemplate with landscape layout and structured styling.
        """
        version = db.get(TimetableVersion, version_id)
        if not version:
            raise ValueError(f"Timetable version '{version_id}' not found.")

        stmt_assign = (
            select(TimetableAssignment)
            .options(
                joinedload(TimetableAssignment.session).joinedload(BTechLabSession.subject),
                joinedload(TimetableAssignment.session).joinedload(BTechLabSession.laboratory),
                joinedload(TimetableAssignment.session).joinedload(BTechLabSession.faculty),
                joinedload(TimetableAssignment.session).joinedload(BTechLabSession.section),
                joinedload(TimetableAssignment.session).joinedload(BTechLabSession.time_slot),
                joinedload(TimetableAssignment.student),
            )
            .where(TimetableAssignment.version_id == version_id)
        )
        assignments = db.execute(stmt_assign).scalars().all()

        stmt_conflicts = (
            select(TimetableConflict)
            .options(
                joinedload(TimetableConflict.session).joinedload(BTechLabSession.subject),
                joinedload(TimetableConflict.session).joinedload(BTechLabSession.laboratory),
                joinedload(TimetableConflict.session).joinedload(BTechLabSession.faculty),
                joinedload(TimetableConflict.session).joinedload(BTechLabSession.section),
                joinedload(TimetableConflict.session).joinedload(BTechLabSession.time_slot),
            )
            .where(TimetableConflict.version_id == version_id)
        )
        conflicts = db.execute(stmt_conflicts).scalars().all()

        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf,
            pagesize=landscape(letter),
            leftMargin=30,
            rightMargin=30,
            topMargin=30,
            bottomMargin=30,
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "DocTitle",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=20,
            textColor=PRIMARY_COLOR,
        )
        subtitle_style = ParagraphStyle(
            "DocSubTitle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=TEXT_MUTED,
        )
        sec_header = ParagraphStyle(
            "SecHeader",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=16,
            textColor=PRIMARY_COLOR,
            spaceBefore=10,
            spaceAfter=6,
        )
        cell_style = ParagraphStyle(
            "TableCell",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=10,
            textColor=TEXT_DARK,
        )
        cell_header_style = ParagraphStyle(
            "TableHeadCell",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=10,
            textColor=colors.white,
        )

        elements = []

        # Document Header
        elements.append(Paragraph("University M.Tech &amp; Ph.D. Lab Timetable Allocation", title_style))
        elements.append(Paragraph(
            f"Version Tag: <b>{version.version_tag}</b> &nbsp;|&nbsp; Status: <b>{version.status.value}</b> &nbsp;|&nbsp; "
            f"Generated: {version.created_at.strftime('%Y-%m-%d %H:%M UTC')}",
            subtitle_style
        ))
        elements.append(Spacer(1, 10))

        # Metrics Summary Block
        rate = f"{(version.assigned_sessions / version.total_sessions * 100):.1f}%" if version.total_sessions > 0 else "0%"
        summary_data = [
            [
                Paragraph("<b>Total Sessions</b>", cell_style),
                Paragraph(str(version.total_sessions), cell_style),
                Paragraph("<b>Assigned</b>", cell_style),
                Paragraph(str(version.assigned_sessions), cell_style),
                Paragraph("<b>Unassigned</b>", cell_style),
                Paragraph(str(version.unassigned_sessions), cell_style),
                Paragraph("<b>Staffing Rate</b>", cell_style),
                Paragraph(rate, cell_style),
                Paragraph("<b>Execution Time</b>", cell_style),
                Paragraph(f"{version.execution_time_ms or 0} ms", cell_style),
            ]
        ]
        sum_table = Table(summary_data, colWidths=[80, 50, 60, 50, 70, 50, 80, 50, 85, 60])
        sum_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), ACCENT_COLOR),
            ('BOX', (0, 0), (-1, -1), 1, SECONDARY_COLOR),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        elements.append(sum_table)
        elements.append(Spacer(1, 12))

        # Table of Assignments
        elements.append(Paragraph(f"Allocated Lab Sessions ({len(assignments)})", sec_header))

        assign_rows = [[
            Paragraph("Day", cell_header_style),
            Paragraph("Slot / Time", cell_header_style),
            Paragraph("Subject", cell_header_style),
            Paragraph("Section", cell_header_style),
            Paragraph("Lab", cell_header_style),
            Paragraph("Faculty In-Charge", cell_header_style),
            Paragraph("Assigned TA", cell_header_style),
            Paragraph("Roll Number", cell_header_style),
            Paragraph("Program", cell_header_style),
        ]]

        sorted_assignments = sorted(
            assignments,
            key=lambda a: (
                a.session.time_slot.day_of_week.value if a.session and a.session.time_slot else "",
                a.session.time_slot.slot_index if a.session and a.session.time_slot else 0,
                a.session.subject.code if a.session and a.session.subject else ""
            )
        )

        for a in sorted_assignments:
            sess = a.session
            slot = sess.time_slot if sess else None
            subj = sess.subject if sess else None
            lab = sess.laboratory if sess else None
            fac = sess.faculty if sess else None
            sec = sess.section if sess else None
            st = a.student

            day_txt = slot.day_of_week.value if slot else ""
            slot_txt = f"Slot {slot.slot_index}<br/>{slot.start_time.strftime('%H:%M')}-{slot.end_time.strftime('%H:%M')}" if slot else ""
            subj_txt = f"<b>{subj.code}</b><br/>{subj.name}" if subj else ""
            sec_txt = f"Y{sec.btech_year} - {sec.section_name}" if sec else ""
            lab_txt = f"{lab.room_number}" if lab else ""
            fac_txt = fac.full_name if fac else ""
            ta_txt = st.full_name if st else ""
            roll_txt = st.registration_number if st else ""
            prog_txt = st.degree_program.value if st else ""

            assign_rows.append([
                Paragraph(day_txt, cell_style),
                Paragraph(slot_txt, cell_style),
                Paragraph(subj_txt, cell_style),
                Paragraph(sec_txt, cell_style),
                Paragraph(lab_txt, cell_style),
                Paragraph(fac_txt, cell_style),
                Paragraph(ta_txt, cell_style),
                Paragraph(roll_txt, cell_style),
                Paragraph(prog_txt, cell_style),
            ])

        # Widths total ~732 pt (landscape letter width is 792 - 60 = 732)
        tt_table = Table(assign_rows, colWidths=[65, 75, 150, 55, 55, 110, 105, 75, 42], repeatRows=1)
        tt_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), PRIMARY_COLOR),
            ('GRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ]))
        elements.append(tt_table)

        # Unassigned Sessions (if any)
        if conflicts:
            elements.append(Spacer(1, 14))
            elements.append(Paragraph(f"Unassigned Sessions Diagnostic Log ({len(conflicts)})", sec_header))

            un_rows = [[
                Paragraph("Day", cell_header_style),
                Paragraph("Slot", cell_header_style),
                Paragraph("Subject", cell_header_style),
                Paragraph("Section", cell_header_style),
                Paragraph("Lab", cell_header_style),
                Paragraph("Category", cell_header_style),
                Paragraph("Diagnostic Message", cell_header_style),
            ]]
            for c in conflicts:
                sess = c.session
                slot = sess.time_slot if sess else None
                subj = sess.subject if sess else None
                lab = sess.laboratory if sess else None
                sec = sess.section if sess else None

                un_rows.append([
                    Paragraph(slot.day_of_week.value if slot else "", cell_style),
                    Paragraph(f"Slot {slot.slot_index}" if slot else "", cell_style),
                    Paragraph(f"<b>{subj.code}</b> {subj.name}" if subj else "", cell_style),
                    Paragraph(f"Y{sec.btech_year} {sec.section_name}" if sec else "", cell_style),
                    Paragraph(lab.room_number if lab else "", cell_style),
                    Paragraph(f"CATEGORY_{c.conflict_category.value}" if c.conflict_category else "", cell_style),
                    Paragraph(c.diagnostic_message or "", cell_style),
                ])

            un_table = Table(un_rows, colWidths=[65, 50, 160, 60, 60, 65, 262], repeatRows=1)
            un_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), ALERT_RED),
                ('GRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 0), (-1, -1), 3),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ]))
            elements.append(un_table)

        doc.build(elements)
        return buf.getvalue()

    # =========================================================================
    # 3. STUDENT PERSONAL TIMETABLE EXCEL EXPORT
    # =========================================================================
    @classmethod
    def generate_student_timetable_excel(
        cls,
        db: Session,
        student: Student,
        version_id: Optional[uuid.UUID] = None
    ) -> bytes:
        """
        Generates Excel file for an individual student's assigned lab sessions.
        Student identity strictly isolated via authenticated user.
        """
        # Determine version
        if not version_id:
            v_stmt = (
                select(TimetableVersion)
                .where(TimetableVersion.status.in_([TimetableStatus.OPTIMIZED, TimetableStatus.PUBLISHED]))
                .order_by(TimetableVersion.created_at.desc())
            )
            version = db.execute(v_stmt).scalars().first()
            if not version:
                target_version_id = None
            else:
                target_version_id = version.id
        else:
            version = db.get(TimetableVersion, version_id)
            target_version_id = version_id

        assignments = []
        if target_version_id:
            stmt = (
                select(TimetableAssignment)
                .options(
                    joinedload(TimetableAssignment.session).joinedload(BTechLabSession.subject),
                    joinedload(TimetableAssignment.session).joinedload(BTechLabSession.laboratory),
                    joinedload(TimetableAssignment.session).joinedload(BTechLabSession.faculty),
                    joinedload(TimetableAssignment.session).joinedload(BTechLabSession.section),
                    joinedload(TimetableAssignment.session).joinedload(BTechLabSession.time_slot),
                )
                .where(
                    TimetableAssignment.version_id == target_version_id,
                    TimetableAssignment.student_id == student.id
                )
            )
            assignments = db.execute(stmt).scalars().all()

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "My Timetable"
        ws.views.sheetView[0].showGridLines = True

        header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        thin_border = Border(
            left=Side(style='thin', color='CBD5E1'),
            right=Side(style='thin', color='CBD5E1'),
            top=Side(style='thin', color='CBD5E1'),
            bottom=Side(style='thin', color='CBD5E1')
        )
        center_align = Alignment(horizontal="center", vertical="center")
        left_align = Alignment(horizontal="left", vertical="center")

        # Student Profile Header
        ws.append(["M.Tech / Ph.D. Teaching Assistant - Lab Schedule"])
        ws.cell(row=1, column=1).font = Font(name="Calibri", size=14, bold=True, color="1E3A8A")
        ws.append([])
        ws.append(["Student Name:", student.full_name, "Registration No:", student.registration_number])
        ws.append(["Program:", student.degree_program.value, "Department:", student.department.code if student.department else "N/A"])
        ws.append(["Faculty Guide:", student.guide_faculty.full_name if student.guide_faculty else "None", "Research Area:", student.research_area or "None"])
        ws.append(["Timetable Version:", version.version_tag if version else "None", "Total Sessions:", len(assignments)])
        ws.append([])

        # Table Headers
        headers = ["Day", "Slot Index", "Time Window", "Subject Code", "Subject Name", "Section", "Lab Room", "Lab Building", "Faculty In-Charge"]
        ws.append(headers)
        h_row = ws.max_row
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=h_row, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = center_align

        # Data Rows
        sorted_assignments = sorted(
            assignments,
            key=lambda a: (
                a.session.time_slot.day_of_week.value if a.session and a.session.time_slot else "",
                a.session.time_slot.slot_index if a.session and a.session.time_slot else 0
            )
        )

        for a in sorted_assignments:
            sess = a.session
            slot = sess.time_slot if sess else None
            subj = sess.subject if sess else None
            lab = sess.laboratory if sess else None
            fac = sess.faculty if sess else None
            sec = sess.section if sess else None

            time_str = f"{slot.start_time.strftime('%H:%M')} - {slot.end_time.strftime('%H:%M')}" if slot else "N/A"
            row_data = [
                slot.day_of_week.value if slot else "",
                slot.slot_index if slot else "",
                time_str,
                subj.code if subj else "",
                subj.name if subj else "",
                f"Y{sec.btech_year} - {sec.section_name}" if sec else "",
                lab.room_number if lab else "",
                lab.building if lab else "",
                fac.full_name if fac else ""
            ]
            ws.append(row_data)
            r = ws.max_row
            for c in range(1, len(row_data) + 1):
                cell = ws.cell(row=r, column=c)
                cell.border = thin_border
                cell.alignment = center_align if c in [1, 2, 3, 6, 7] else left_align

        for col in ws.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = get_column_letter(col[0].column)
            ws.column_dimensions[col_letter].width = max(max_len + 3, 14)

        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()

    # =========================================================================
    # 4. STUDENT PERSONAL TIMETABLE PDF EXPORT
    # =========================================================================
    @classmethod
    def generate_student_timetable_pdf(
        cls,
        db: Session,
        student: Student,
        version_id: Optional[uuid.UUID] = None
    ) -> bytes:
        """
        Generates official PDF document for an individual student's lab assignments.
        """
        if not version_id:
            v_stmt = (
                select(TimetableVersion)
                .where(TimetableVersion.status.in_([TimetableStatus.OPTIMIZED, TimetableStatus.PUBLISHED]))
                .order_by(TimetableVersion.created_at.desc())
            )
            version = db.execute(v_stmt).scalars().first()
            target_version_id = version.id if version else None
        else:
            version = db.get(TimetableVersion, version_id)
            target_version_id = version_id

        assignments = []
        if target_version_id:
            stmt = (
                select(TimetableAssignment)
                .options(
                    joinedload(TimetableAssignment.session).joinedload(BTechLabSession.subject),
                    joinedload(TimetableAssignment.session).joinedload(BTechLabSession.laboratory),
                    joinedload(TimetableAssignment.session).joinedload(BTechLabSession.faculty),
                    joinedload(TimetableAssignment.session).joinedload(BTechLabSession.section),
                    joinedload(TimetableAssignment.session).joinedload(BTechLabSession.time_slot),
                )
                .where(
                    TimetableAssignment.version_id == target_version_id,
                    TimetableAssignment.student_id == student.id
                )
            )
            assignments = db.execute(stmt).scalars().all()

        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf,
            pagesize=letter,
            leftMargin=36,
            rightMargin=36,
            topMargin=36,
            bottomMargin=36,
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "StudentTitle",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=18,
            textColor=PRIMARY_COLOR,
        )
        subtitle_style = ParagraphStyle(
            "StudentSubTitle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=TEXT_MUTED,
        )
        body_style = ParagraphStyle(
            "StudentBody",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=TEXT_DARK,
        )
        header_cell_style = ParagraphStyle(
            "StudentHeadCell",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=11,
            textColor=colors.white,
        )

        elements = []
        elements.append(Paragraph("M.Tech / Ph.D. Teaching Assistant Lab Schedule", title_style))
        elements.append(Paragraph(f"Official University TA Duty Assignment &bull; {datetime.now(timezone.utc).strftime('%B %Y')}", subtitle_style))
        elements.append(Spacer(1, 12))

        # Student Details Card
        guide_name = student.guide_faculty.full_name if student.guide_faculty else "Not Assigned"
        profile_rows = [
            [
                Paragraph("<b>Candidate Name:</b>", body_style),
                Paragraph(student.full_name, body_style),
                Paragraph("<b>Registration No:</b>", body_style),
                Paragraph(student.registration_number, body_style),
            ],
            [
                Paragraph("<b>Degree Program:</b>", body_style),
                Paragraph(student.degree_program.value, body_style),
                Paragraph("<b>Department:</b>", body_style),
                Paragraph(student.department.code if student.department else "N/A", body_style),
            ],
            [
                Paragraph("<b>Faculty Guide:</b>", body_style),
                Paragraph(guide_name, body_style),
                Paragraph("<b>Research Area:</b>", body_style),
                Paragraph(student.research_area or "General", body_style),
            ],
            [
                Paragraph("<b>Timetable Version:</b>", body_style),
                Paragraph(version.version_tag if version else "N/A", body_style),
                Paragraph("<b>Total Lab Duties:</b>", body_style),
                Paragraph(f"<b>{len(assignments)} sessions / week</b>", body_style),
            ]
        ]
        prof_table = Table(profile_rows, colWidths=[100, 170, 100, 170])
        prof_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), ACCENT_COLOR),
            ('BOX', (0, 0), (-1, -1), 1, SECONDARY_COLOR),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        elements.append(prof_table)
        elements.append(Spacer(1, 16))

        # Duty Table
        elements.append(Paragraph("<b>Assigned Laboratory Sessions:</b>", title_style))
        elements.append(Spacer(1, 8))

        if not assignments:
            elements.append(Paragraph("<i>No lab sessions have been assigned to your profile for this timetable version.</i>", body_style))
        else:
            assign_rows = [[
                Paragraph("Day", header_cell_style),
                Paragraph("Slot / Time", header_cell_style),
                Paragraph("Subject Code &amp; Name", header_cell_style),
                Paragraph("B.Tech Section", header_cell_style),
                Paragraph("Lab Room", header_cell_style),
                Paragraph("Faculty In-Charge", header_cell_style),
            ]]

            sorted_assignments = sorted(
                assignments,
                key=lambda a: (
                    a.session.time_slot.day_of_week.value if a.session and a.session.time_slot else "",
                    a.session.time_slot.slot_index if a.session and a.session.time_slot else 0
                )
            )

            for a in sorted_assignments:
                sess = a.session
                slot = sess.time_slot if sess else None
                subj = sess.subject if sess else None
                lab = sess.laboratory if sess else None
                fac = sess.faculty if sess else None
                sec = sess.section if sess else None

                day_txt = slot.day_of_week.value if slot else ""
                slot_txt = f"Slot {slot.slot_index}<br/>{slot.start_time.strftime('%H:%M')}-{slot.end_time.strftime('%H:%M')}" if slot else ""
                subj_txt = f"<b>{subj.code}</b><br/>{subj.name}" if subj else ""
                sec_txt = f"Year {sec.btech_year} - {sec.section_name}" if sec else ""
                lab_txt = f"{lab.room_number} ({lab.building})" if lab else ""
                fac_txt = fac.full_name if fac else ""

                assign_rows.append([
                    Paragraph(day_txt, body_style),
                    Paragraph(slot_txt, body_style),
                    Paragraph(subj_txt, body_style),
                    Paragraph(sec_txt, body_style),
                    Paragraph(lab_txt, body_style),
                    Paragraph(fac_txt, body_style),
                ])

            table = Table(assign_rows, colWidths=[70, 85, 175, 75, 75, 60], repeatRows=1)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), PRIMARY_COLOR),
                ('GRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ]))
            elements.append(table)

        doc.build(elements)
        return buf.getvalue()

    # =========================================================================
    # 5. DIAGNOSTICS EXCEL EXPORT
    # =========================================================================
    @classmethod
    def generate_diagnostics_excel(cls, db: Session, version_id: uuid.UUID) -> bytes:
        """
        Generates Excel report for diagnostic conflicts strictly bound to a single TimetableVersion:
        Sheet 1: 'Conflicts' (all unassigned sessions with Category & Message for this version)
        Sheet 2: 'Category Breakdown' (summary count by ConflictCategory for this version)
        Sheet 3: 'Version Info' (TimetableVersion metadata: ID, tag, timestamp, totals)
        """
        if version_id is None:
            raise ValueError("A valid timetable version ID is strictly required.")

        version = db.get(TimetableVersion, version_id)
        if not version:
            raise ValueError(f"Timetable version '{version_id}' not found.")

        stmt = (
            select(TimetableConflict)
            .options(
                joinedload(TimetableConflict.session).joinedload(BTechLabSession.subject),
                joinedload(TimetableConflict.session).joinedload(BTechLabSession.laboratory),
                joinedload(TimetableConflict.session).joinedload(BTechLabSession.faculty),
                joinedload(TimetableConflict.session).joinedload(BTechLabSession.section),
                joinedload(TimetableConflict.session).joinedload(BTechLabSession.time_slot),
            )
            .where(TimetableConflict.version_id == version_id)
        )
        conflicts = db.execute(stmt).scalars().all()

        wb = openpyxl.Workbook()
        ws_conf = wb.active
        ws_conf.title = "Conflicts"
        ws_conf.views.sheetView[0].showGridLines = True

        header_fill = PatternFill(start_color="DC2626", end_color="DC2626", fill_type="solid")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        sub_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
        thin_border = Border(
            left=Side(style='thin', color='CBD5E1'),
            right=Side(style='thin', color='CBD5E1'),
            top=Side(style='thin', color='CBD5E1'),
            bottom=Side(style='thin', color='CBD5E1')
        )
        center_align = Alignment(horizontal="center", vertical="center")
        left_align = Alignment(horizontal="left", vertical="center")

        headers = ["Session ID", "Day", "Slot Index", "Subject Code", "Subject Name", "Section", "Lab Room", "Faculty", "Conflict Category", "Diagnostic Message"]
        ws_conf.append(headers)
        for c in range(1, len(headers) + 1):
            cell = ws_conf.cell(row=1, column=c)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = center_align

        category_counts: Dict[str, int] = {}

        for conf in conflicts:
            sess = conf.session
            slot = sess.time_slot if sess else None
            subj = sess.subject if sess else None
            lab = sess.laboratory if sess else None
            fac = sess.faculty if sess else None
            sec = sess.section if sess else None
            cat_str = f"CATEGORY_{conf.conflict_category.value}" if conf.conflict_category else "UNKNOWN"
            category_counts[cat_str] = category_counts.get(cat_str, 0) + 1

            row_data = [
                str(conf.session_id),
                slot.day_of_week.value if slot else "",
                slot.slot_index if slot else "",
                subj.code if subj else "",
                subj.name if subj else "",
                sec.section_name if sec else "",
                lab.room_number if lab else "",
                fac.full_name if fac else "",
                cat_str,
                conf.diagnostic_message or ""
            ]
            ws_conf.append(row_data)
            r = ws_conf.max_row
            for col_idx in range(1, len(row_data) + 1):
                cell = ws_conf.cell(row=r, column=col_idx)
                cell.border = thin_border
                cell.alignment = center_align if col_idx in [2, 3, 6, 7, 9] else left_align

        for col in ws_conf.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = get_column_letter(col[0].column)
            ws_conf.column_dimensions[col_letter].width = max(max_len + 3, 14)

        # Sheet 2: Category Breakdown
        ws_cat = wb.create_sheet(title="Category Breakdown")
        ws_cat.views.sheetView[0].showGridLines = True
        ws_cat.append(["Diagnostic Category", "Description", "Unassigned Session Count"])

        ws_cat.cell(row=1, column=1).fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
        ws_cat.cell(row=1, column=1).font = header_font
        ws_cat.cell(row=1, column=2).fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
        ws_cat.cell(row=1, column=2).font = header_font
        ws_cat.cell(row=1, column=3).fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
        ws_cat.cell(row=1, column=3).font = header_font

        category_descriptions = {
            "CATEGORY_A": "Zero eligible students exist in the pool for this session's subject/year/criteria",
            "CATEGORY_B": "Eligible students exist, but all are unavailable during the required time slot",
            "CATEGORY_C": "Eligible & available students exist, but all were consumed by concurrent/higher-ranked sessions",
            "CATEGORY_D": "Reserved diagnostic code for edge allocations",
            "CATEGORY_E": "Constraint infeasibility / solver relaxation boundary",
            "CATEGORY_F": "Malformed or invalid upstream session data"
        }

        for cat_code in ["CATEGORY_A", "CATEGORY_B", "CATEGORY_C", "CATEGORY_D", "CATEGORY_E", "CATEGORY_F"]:
            cnt = category_counts.get(cat_code, 0)
            desc = category_descriptions.get(cat_code, "")
            ws_cat.append([cat_code, desc, cnt])
            r = ws_cat.max_row
            ws_cat.cell(row=r, column=1).border = thin_border
            ws_cat.cell(row=r, column=2).border = thin_border
            ws_cat.cell(row=r, column=3).border = thin_border
            ws_cat.cell(row=r, column=3).alignment = center_align

        ws_cat.column_dimensions["A"].width = 22
        ws_cat.column_dimensions["B"].width = 75
        ws_cat.column_dimensions["C"].width = 25

        # Sheet 3: Version Info
        ws_meta = wb.create_sheet(title="Version Info")
        ws_meta.views.sheetView[0].showGridLines = True
        ws_meta.append(["TIMETABLE VERSION METADATA"])
        ws_meta.merge_cells("A1:B1")
        top_cell = ws_meta.cell(row=1, column=1)
        top_cell.font = Font(name="Calibri", size=14, bold=True, color="1E3A8A")

        ws_meta.append([])
        meta_rows = [
            ("Timetable Version ID", str(version.id)),
            ("Version Tag", version.version_tag),
            ("Status", version.status.value),
            ("Created Timestamp", version.created_at.strftime("%Y-%m-%d %H:%M:%S UTC") if version.created_at else "N/A"),
            ("Total B.Tech Sessions", version.total_sessions),
            ("Assigned Sessions", version.assigned_sessions),
            ("Unassigned Sessions (Conflicts)", version.unassigned_sessions),
            ("Staffing Rate (%)", f"{(version.assigned_sessions / version.total_sessions * 100):.1f}%" if version.total_sessions > 0 else "0%"),
            ("Execution Time (ms)", version.execution_time_ms or "N/A"),
        ]
        ws_meta.append(["Property", "Value"])
        ws_meta.cell(row=3, column=1).fill = sub_fill
        ws_meta.cell(row=3, column=1).font = header_font
        ws_meta.cell(row=3, column=2).fill = sub_fill
        ws_meta.cell(row=3, column=2).font = header_font

        for label, val in meta_rows:
            ws_meta.append([label, val])
            r = ws_meta.max_row
            ws_meta.cell(row=r, column=1).border = thin_border
            ws_meta.cell(row=r, column=2).border = thin_border

        ws_meta.column_dimensions["A"].width = 30
        ws_meta.column_dimensions["B"].width = 45

        wb.properties.title = f"Timetable Diagnostics - {version.version_tag}"
        wb.properties.subject = str(version.id)
        wb.properties.creator = "University Lab Timetable Management System"

        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()

    # =========================================================================
    # 6. DIAGNOSTICS PDF EXPORT
    # =========================================================================
    @classmethod
    def generate_diagnostics_pdf(cls, db: Session, version_id: uuid.UUID) -> bytes:
        """
        Generates PDF diagnostic conflict and feasibility report strictly bound to a single TimetableVersion.
        """
        if version_id is None:
            raise ValueError("A valid timetable version ID is strictly required.")

        version = db.get(TimetableVersion, version_id)
        if not version:
            raise ValueError(f"Timetable version '{version_id}' not found.")

        stmt = (
            select(TimetableConflict)
            .options(
                joinedload(TimetableConflict.session).joinedload(BTechLabSession.subject),
                joinedload(TimetableConflict.session).joinedload(BTechLabSession.laboratory),
                joinedload(TimetableConflict.session).joinedload(BTechLabSession.faculty),
                joinedload(TimetableConflict.session).joinedload(BTechLabSession.section),
                joinedload(TimetableConflict.session).joinedload(BTechLabSession.time_slot),
            )
            .where(TimetableConflict.version_id == version_id)
        )
        conflicts = db.execute(stmt).scalars().all()

        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf,
            pagesize=landscape(letter),
            leftMargin=30,
            rightMargin=30,
            topMargin=30,
            bottomMargin=30,
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "DiagTitle",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=20,
            textColor=ALERT_RED,
        )
        subtitle_style = ParagraphStyle(
            "DiagSubTitle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=TEXT_MUTED,
        )
        cell_style = ParagraphStyle(
            "DiagCell",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=10,
            textColor=TEXT_DARK,
        )
        head_cell_style = ParagraphStyle(
            "DiagHeadCell",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=10,
            textColor=colors.white,
        )

        elements = []
        elements.append(Paragraph("University Timetable Feasibility &amp; Diagnostic Conflict Report", title_style))
        created_str = version.created_at.strftime('%Y-%m-%d %H:%M UTC') if version.created_at else "N/A"
        elements.append(Paragraph(
            f"Timetable Version: <b>{version.version_tag}</b> &bull; "
            f"Version ID: <code>{version.id}</code> &bull; "
            f"Version Created: {created_str}",
            subtitle_style
        ))
        elements.append(Paragraph(
            f"Report Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} &bull; "
            f"Unassigned Conflicts: <b>{len(conflicts)}</b> of {version.total_sessions} total sessions",
            subtitle_style
        ))
        elements.append(Spacer(1, 14))

        if not conflicts:
            elements.append(Paragraph("<b>No feasibility conflicts detected. All scheduled B.Tech lab sessions are fully staffed.</b>", cell_style))
        else:
            table_rows = [[
                Paragraph("Day", head_cell_style),
                Paragraph("Slot", head_cell_style),
                Paragraph("Subject", head_cell_style),
                Paragraph("Section", head_cell_style),
                Paragraph("Laboratory", head_cell_style),
                Paragraph("Faculty In-Charge", head_cell_style),
                Paragraph("Category", head_cell_style),
                Paragraph("Diagnostic Feasibility Reason", head_cell_style),
            ]]

            for c in conflicts:
                sess = c.session
                slot = sess.time_slot if sess else None
                subj = sess.subject if sess else None
                lab = sess.laboratory if sess else None
                fac = sess.faculty if sess else None
                sec = sess.section if sess else None

                table_rows.append([
                    Paragraph(slot.day_of_week.value if slot else "", cell_style),
                    Paragraph(f"Slot {slot.slot_index}" if slot else "", cell_style),
                    Paragraph(f"<b>{subj.code}</b> {subj.name}" if subj else "", cell_style),
                    Paragraph(f"Y{sec.btech_year} {sec.section_name}" if sec else "", cell_style),
                    Paragraph(lab.room_number if lab else "", cell_style),
                    Paragraph(fac.full_name if fac else "", cell_style),
                    Paragraph(f"CATEGORY_{c.conflict_category.value}" if c.conflict_category else "", cell_style),
                    Paragraph(c.diagnostic_message or "", cell_style),
                ])

            diag_table = Table(table_rows, colWidths=[65, 50, 150, 60, 60, 100, 75, 172], repeatRows=1)
            diag_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), ALERT_RED),
                ('GRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 0), (-1, -1), 3),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ]))
            elements.append(diag_table)

        doc.build(elements)
        return buf.getvalue()
