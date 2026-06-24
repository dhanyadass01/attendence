import os
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

# ReportLab imports for PDF generation
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    """
    Two-pass canvas to dynamically compute and render 'Page X of Y' page numbers
    along with a standard header and footer.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 9)
        self.setFillColor(colors.HexColor("#6b7280"))
        
        # Header (Top of every page)
        self.drawString(54, 750, "College Department Attendance Management System")
        self.setStrokeColor(colors.HexColor("#e5e7eb"))
        self.setLineWidth(0.5)
        self.line(54, 742, 558, 742)
        
        # Footer (Bottom of every page)
        self.line(54, 55, 558, 55)
        page_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(558, 40, page_text)
        self.drawString(54, 40, "Confidential - For Academic Use Only")
        self.restoreState()


def generate_excel_report(data, file_path):
    """
    Generates a stylized multi-sheet Excel workbook based on report data.
    """
    wb = Workbook()
    
    # Fonts
    title_font = Font(name="Segoe UI", size=16, bold=True, color="1e1b4b")
    subtitle_font = Font(name="Segoe UI", size=11, italic=True, color="4b5563")
    header_font = Font(name="Segoe UI", size=11, bold=True, color="ffffff")
    body_font = Font(name="Segoe UI", size=11, color="1f2937")
    total_font = Font(name="Segoe UI", size=11, bold=True, color="111827")
    
    # Fills & Borders
    header_fill = PatternFill(start_color="4f46e5", end_color="4f46e5", fill_type="solid")
    stripe_fill = PatternFill(start_color="f9fafb", end_color="f9fafb", fill_type="solid")
    summary_fill = PatternFill(start_color="e0e7ff", end_color="e0e7ff", fill_type="solid")
    
    thin_border = Border(
        left=Side(style='thin', color='e5e7eb'),
        right=Side(style='thin', color='e5e7eb'),
        top=Side(style='thin', color='e5e7eb'),
        bottom=Side(style='thin', color='e5e7eb')
    )
    
    double_bottom_border = Border(
        top=Side(style='thin', color='e5e7eb'),
        bottom=Side(style='double', color='111827')
    )

    # 1. SHEET 1: Summary Sheet
    ws1 = wb.active
    ws1.title = "Class & Student Summary"
    ws1.views.sheetView[0].showGridLines = True
    
    # Titles
    ws1["A1"] = "Weekly Attendance Summary Report"
    ws1["A1"].font = title_font
    ws1["A2"] = f"Period: {data['start_date']} to {data['end_date']}"
    ws1["A2"].font = subtitle_font
    
    # Class Summary Card Table
    ws1["A4"] = "Class Summary Metric"
    ws1["B4"] = "Count / Value"
    ws1["A4"].font = header_font
    ws1["A4"].fill = header_fill
    ws1["A4"].alignment = Alignment(horizontal="left")
    ws1["B4"].font = header_font
    ws1["B4"].fill = header_fill
    ws1["B4"].alignment = Alignment(horizontal="right")
    
    metrics = [
        ("Total Students", data["class_summary"]["total_students"]),
        ("Total Present Records", data["class_summary"]["present_count"]),
        ("Total Absent Records", data["class_summary"]["absent_count"]),
        ("Total OD Records", data["class_summary"]["od_count"])
    ]
    
    for idx, (metric, val) in enumerate(metrics, start=5):
        ws1.cell(row=idx, column=1, value=metric).font = body_font
        ws1.cell(row=idx, column=1).border = thin_border
        
        c_val = ws1.cell(row=idx, column=2, value=val)
        c_val.font = body_font
        c_val.alignment = Alignment(horizontal="right")
        c_val.border = thin_border
        if idx % 2 == 1:
            ws1.cell(row=idx, column=1).fill = stripe_fill
            c_val.fill = stripe_fill
            
    # Student Summary Header
    start_row_student = 11
    ws1.cell(row=start_row_student, column=1, value="Student Roll No").font = header_font
    ws1.cell(row=start_row_student, column=1).fill = header_fill
    ws1.cell(row=start_row_student, column=2, value="Student Name").font = header_font
    ws1.cell(row=start_row_student, column=2).fill = header_fill
    ws1.cell(row=start_row_student, column=3, value="Present Days").font = header_font
    ws1.cell(row=start_row_student, column=3).fill = header_fill
    ws1.cell(row=start_row_student, column=3).alignment = Alignment(horizontal="right")
    ws1.cell(row=start_row_student, column=4, value="Absent Days").font = header_font
    ws1.cell(row=start_row_student, column=4).fill = header_fill
    ws1.cell(row=start_row_student, column=4).alignment = Alignment(horizontal="right")
    ws1.cell(row=start_row_student, column=5, value="OD Days").font = header_font
    ws1.cell(row=start_row_student, column=5).fill = header_fill
    ws1.cell(row=start_row_student, column=5).alignment = Alignment(horizontal="right")
    ws1.cell(row=start_row_student, column=6, value="Attendance %").font = header_font
    ws1.cell(row=start_row_student, column=6).fill = header_fill
    ws1.cell(row=start_row_student, column=6).alignment = Alignment(horizontal="right")
    
    current_row = start_row_student + 1
    for s in data["student_summary"]:
        row_cells = [
            ws1.cell(row=current_row, column=1, value=s["roll_no"]),
            ws1.cell(row=current_row, column=2, value=s["name"]),
            ws1.cell(row=current_row, column=3, value=s["present_days"]),
            ws1.cell(row=current_row, column=4, value=s["absent_days"]),
            ws1.cell(row=current_row, column=5, value=s["od_days"]),
            ws1.cell(row=current_row, column=6, value=f"{s['percentage']}%")
        ]
        
        # Formatting
        row_cells[0].alignment = Alignment(horizontal="left")
        row_cells[1].alignment = Alignment(horizontal="left")
        row_cells[2].alignment = Alignment(horizontal="right")
        row_cells[3].alignment = Alignment(horizontal="right")
        row_cells[4].alignment = Alignment(horizontal="right")
        row_cells[6 - 1].alignment = Alignment(horizontal="right")
        
        fill_to_apply = stripe_fill if current_row % 2 == 1 else None
        
        for cell in row_cells:
            cell.font = body_font
            cell.border = thin_border
            if fill_to_apply:
                cell.fill = fill_to_apply
                
        current_row += 1

    # Auto-adjust column widths for sheet 1
    for col in ws1.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.value:
                # Handle Title rows gracefully without throwing off column size
                if cell.row in [1, 2]:
                    continue
                max_len = max(max_len, len(str(cell.value)))
        ws1.column_dimensions[col_letter].width = max(max_len + 4, 12)

    # 2. SHEET 2: Absent Details
    ws2 = wb.create_sheet(title="Absent Log")
    ws2.views.sheetView[0].showGridLines = True
    
    ws2["A1"] = "Absent Students Detailed Log"
    ws2["A1"].font = title_font
    ws2["A2"] = f"Period: {data['start_date']} to {data['end_date']}"
    ws2["A2"].font = subtitle_font
    
    headers_absent = ["Roll Number", "Student Name", "Absent Date", "Session", "Reason / Remarks"]
    for col_idx, h in enumerate(headers_absent, start=1):
        c = ws2.cell(row=4, column=col_idx, value=h)
        c.font = header_font
        c.fill = header_fill
        c.alignment = Alignment(horizontal="left")
        
    current_row = 5
    if not data["absent_students"]:
        ws2.merge_cells("A5:D5")
        c = ws2.cell(row=5, column=1, value="No absent records registered for this duration.")
        c.font = body_font
        c.alignment = Alignment(horizontal="center")
        ws2.cell(row=5, column=1).border = thin_border
        ws2.cell(row=5, column=2).border = thin_border
        ws2.cell(row=5, column=3).border = thin_border
        ws2.cell(row=5, column=4).border = thin_border
    else:
        for ab in data["absent_students"]:
            row_cells = [
                ws2.cell(row=current_row, column=1, value=ab["roll_no"]),
                ws2.cell(row=current_row, column=2, value=ab["name"]),
                ws2.cell(row=current_row, column=3, value=ab["date"]),
                ws2.cell(row=current_row, column=4, value=ab["session"]),
                ws2.cell(row=current_row, column=5, value=ab["reason"])
            ]
            fill_to_apply = stripe_fill if current_row % 2 == 1 else None
            for cell in row_cells:
                cell.font = body_font
                cell.border = thin_border
                cell.alignment = Alignment(horizontal="left")
                if fill_to_apply:
                    cell.fill = fill_to_apply
            current_row += 1

    for col in ws2.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.value and cell.row not in [1, 2]:
                max_len = max(max_len, len(str(cell.value)))
        ws2.column_dimensions[col_letter].width = max(max_len + 4, 15)

    # 3. SHEET 3: OD Details
    ws3 = wb.create_sheet(title="OD Log")
    ws3.views.sheetView[0].showGridLines = True
    
    ws3["A1"] = "On-Duty (OD) Students Detailed Log"
    ws3["A1"].font = title_font
    ws3["A2"] = f"Period: {data['start_date']} to {data['end_date']}"
    ws3["A2"].font = subtitle_font
    
    headers_od = ["Roll Number", "Student Name", "OD Type", "OD Date", "Session", "Event Name"]
    for col_idx, h in enumerate(headers_od, start=1):
        c = ws3.cell(row=4, column=col_idx, value=h)
        c.font = header_font
        c.fill = header_fill
        c.alignment = Alignment(horizontal="left")
        
    current_row = 5
    if not data["od_students"]:
        ws3.merge_cells("A5:F5")
        c = ws3.cell(row=5, column=1, value="No OD records registered for this duration.")
        c.font = body_font
        c.alignment = Alignment(horizontal="center")
        for c_idx in range(1, 7):
            ws3.cell(row=5, column=c_idx).border = thin_border
    else:
        for od_item in data["od_students"]:
            row_cells = [
                ws3.cell(row=current_row, column=1, value=od_item["roll_no"]),
                ws3.cell(row=current_row, column=2, value=od_item["name"]),
                ws3.cell(row=current_row, column=3, value=od_item["od_type"]),
                ws3.cell(row=current_row, column=4, value=od_item["date"]),
                ws3.cell(row=current_row, column=5, value=od_item["session"]),
                ws3.cell(row=current_row, column=6, value=od_item["event_name"])
            ]
            fill_to_apply = stripe_fill if current_row % 2 == 1 else None
            for cell in row_cells:
                cell.font = body_font
                cell.border = thin_border
                cell.alignment = Alignment(horizontal="left")
                if fill_to_apply:
                    cell.fill = fill_to_apply
            current_row += 1

    for col in ws3.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.value and cell.row not in [1, 2]:
                max_len = max(max_len, len(str(cell.value)))
        ws3.column_dimensions[col_letter].width = max(max_len + 4, 15)

    wb.save(file_path)


def generate_pdf_report(data, file_path):
    """
    Generates a professional PDF weekly report.
    """
    # Page settings: Margins are 0.75 in (54 pt) all around
    # Printable area width = 612 - 108 = 504 pt
    doc = SimpleDocTemplate(
        file_path,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=80,  # extra room for header
        bottomMargin=72
    )
    
    styles = getSampleStyleSheet()
    
    # Custom Styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#1e1b4b"),
        spaceAfter=6
    )
    
    subtitle_style = ParagraphStyle(
        'DocSubTitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#4b5563"),
        spaceAfter=15
    )
    
    h2_style = ParagraphStyle(
        'SectionHeader',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#312e81"),
        spaceBefore=15,
        spaceAfter=8,
        keepWithNext=True
    )
    
    body_style = ParagraphStyle(
        'TableBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#1f2937")
    )
    
    header_col_style = ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=12,
        textColor=colors.white
    )

    story = []

    # Title
    story.append(Paragraph("Weekly Attendance Summary Report", title_style))
    story.append(Paragraph(f"Period: {data['start_date']} to {data['end_date']}", subtitle_style))
    story.append(Spacer(1, 10))

    # --- 1. CLASS SUMMARY ---
    story.append(Paragraph("Class Summary", h2_style))
    
    summary_headers = [
        Paragraph("Metric", header_col_style), 
        Paragraph("Count / Value", header_col_style)
    ]
    summary_rows = [
        [Paragraph("Total Class Strength", body_style), Paragraph(str(data["class_summary"]["total_students"]), body_style)],
        [Paragraph("Present Count (Total instances)", body_style), Paragraph(str(data["class_summary"]["present_count"]), body_style)],
        [Paragraph("Absent Count (Total instances)", body_style), Paragraph(str(data["class_summary"]["absent_count"]), body_style)],
        [Paragraph("OD Count (Total instances)", body_style), Paragraph(str(data["class_summary"]["od_count"]), body_style)]
    ]
    
    # Table data
    table_data = [summary_headers] + summary_rows
    # Column widths (Total width must sum to 504)
    sum_table = Table(table_data, colWidths=[300, 204])
    sum_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (1, 0), colors.HexColor("#4f46e5")),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f9fafb")]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
    ]))
    
    story.append(sum_table)
    story.append(Spacer(1, 20))

    # --- 2. STUDENT SUMMARY ---
    story.append(Paragraph("Student-Wise Summary Metrics", h2_style))
    
    headers_student = [
        Paragraph("Roll No", header_col_style),
        Paragraph("Student Name", header_col_style),
        Paragraph("Present", header_col_style),
        Paragraph("Absent", header_col_style),
        Paragraph("OD", header_col_style),
        Paragraph("Percentage", header_col_style)
    ]
    
    student_rows = []
    for s in data["student_summary"]:
        student_rows.append([
            Paragraph(s["roll_no"], body_style),
            Paragraph(s["name"], body_style),
            Paragraph(str(s["present_days"]), body_style),
            Paragraph(str(s["absent_days"]), body_style),
            Paragraph(str(s["od_days"]), body_style),
            Paragraph(f"{s['percentage']}%", body_style),
        ])
        
    table_data = [headers_student] + student_rows
    # Widths must sum to 504: Roll No=90, Name=174, Pres=60, Abs=60, OD=60, Pct=60
    stu_table = Table(table_data, colWidths=[80, 184, 60, 60, 60, 60])
    stu_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#4f46e5")),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f9fafb")]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
    ]))
    
    story.append(stu_table)
    story.append(Spacer(1, 20))
    
    # Page Break before logs to keep it clean if logs are long
    story.append(PageBreak())

    # --- 3. ABSENT STUDENTS LOG ---
    story.append(Paragraph("Absent Details Log", h2_style))
    
    headers_ab = [
        Paragraph("Roll No", header_col_style),
        Paragraph("Student Name", header_col_style),
        Paragraph("Absent Date", header_col_style),
        Paragraph("Session", header_col_style),
        Paragraph("Reason", header_col_style)
    ]
    
    ab_rows = []
    if not data["absent_students"]:
        ab_rows.append([Paragraph("No absences recorded during this session.", body_style), "", "", ""])
    else:
        for ab in data["absent_students"]:
            ab_rows.append([
                Paragraph(ab["roll_no"], body_style),
                Paragraph(ab["name"], body_style),
                Paragraph(ab["date"], body_style),
                Paragraph(ab["session"], body_style),
                Paragraph(ab["reason"], body_style)
            ])
            
    table_data = [headers_ab] + ab_rows
    # Widths must sum to 504: Roll=60, Name=114, Date=70, Session=60, Reason=200
    ab_table = Table(table_data, colWidths=[60, 114, 70, 60, 200])
    
    ab_tab_style = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#4f46e5")),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
    ]
    
    if not data["absent_students"]:
        ab_tab_style.append(('SPAN', (0, 1), (4, 1)))
        ab_tab_style.append(('ALIGN', (0, 1), (4, 1), 'CENTER'))
    else:
        ab_tab_style.append(('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f9fafb")]))
        
    ab_table.setStyle(TableStyle(ab_tab_style))
    story.append(ab_table)
    story.append(Spacer(1, 20))

    # --- 4. OD STUDENTS LOG ---
    story.append(Paragraph("On-Duty (OD) Details Log", h2_style))
    
    headers_od = [
        Paragraph("Roll No", header_col_style),
        Paragraph("Student Name", header_col_style),
        Paragraph("OD Type", header_col_style),
        Paragraph("OD Date", header_col_style),
        Paragraph("Session", header_col_style),
        Paragraph("Event Name", header_col_style)
    ]
    
    od_rows = []
    if not data["od_students"]:
        od_rows.append([Paragraph("No OD records logged during this session.", body_style), "", "", "", "", ""])
    else:
        for od in data["od_students"]:
            od_rows.append([
                Paragraph(od["roll_no"], body_style),
                Paragraph(od["name"], body_style),
                Paragraph(od["od_type"], body_style),
                Paragraph(od["date"], body_style),
                Paragraph(od["session"], body_style),
                Paragraph(od["event_name"], body_style)
            ])
            
    table_data = [headers_od] + od_rows
    # Widths must sum to 504: Roll=50, Name=104, Type=50, Date=60, Sess=50, Event=190
    od_table = Table(table_data, colWidths=[50, 104, 50, 60, 50, 190])
    
    od_tab_style = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#4f46e5")),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
    ]
    
    if not data["od_students"]:
        od_tab_style.append(('SPAN', (0, 1), (5, 1)))
        od_tab_style.append(('ALIGN', (0, 1), (5, 1), 'CENTER'))
    else:
        od_tab_style.append(('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f9fafb")]))
        
    od_table.setStyle(TableStyle(od_tab_style))
    story.append(od_table)

    # Build the document using the NumberedCanvas to draw header/footer
    doc.build(story, canvasmaker=NumberedCanvas)


def generate_individual_pdf_report(data, file_path):
    """
    Generates a professional Individual Student Attendance Report as a PDF.
    data is the dict returned by get_individual_student_report_data().
    """
    from datetime import date as dt_date

    student = data["student"]
    stats = data["stats"]
    absence_log = data["absence_log"]
    od_log = data["od_log"]

    doc = SimpleDocTemplate(
        file_path,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=80,
        bottomMargin=72
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'IndivTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=26,
        textColor=colors.HexColor("#1e1b4b"),
        spaceAfter=4
    )

    subtitle_style = ParagraphStyle(
        'IndivSubTitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#4b5563"),
        spaceAfter=12
    )

    h2_style = ParagraphStyle(
        'IndivSectionHeader',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=18,
        textColor=colors.HexColor("#312e81"),
        spaceBefore=14,
        spaceAfter=8,
        keepWithNext=True
    )

    body_style = ParagraphStyle(
        'IndivTableBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#1f2937")
    )

    header_col_style = ParagraphStyle(
        'IndivTableHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=12,
        textColor=colors.white
    )

    label_style = ParagraphStyle(
        'StatLabel',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#6b7280")
    )

    value_style = ParagraphStyle(
        'StatValue',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#1e1b4b")
    )

    story = []

    # ─── TITLE ───────────────────────────────────────────────────────────────────
    story.append(Paragraph("Individual Student Attendance Report", title_style))
    story.append(Paragraph(
        f"Generated on: {dt_date.today().strftime('%d %B %Y')} &nbsp;|&nbsp; "
        f"Department: {student.get('department', 'N/A')} &nbsp;|&nbsp; "
        f"Year: {student.get('year', 'N/A')} &nbsp;|&nbsp; Section: {student.get('section', 'N/A')}",
        subtitle_style
    ))

    # ─── STUDENT PROFILE CARD ────────────────────────────────────────────────────
    story.append(Paragraph("Student Profile", h2_style))

    profile_data = [
        [Paragraph("Field", header_col_style), Paragraph("Details", header_col_style)],
        [Paragraph("Name", body_style), Paragraph(student.get("name", ""), body_style)],
        [Paragraph("Roll Number", body_style), Paragraph(student.get("roll_no", ""), body_style)],
        [Paragraph("Department", body_style), Paragraph(student.get("department", ""), body_style)],
        [Paragraph("Year", body_style), Paragraph(student.get("year", ""), body_style)],
        [Paragraph("Section", body_style), Paragraph(student.get("section", ""), body_style)],
    ]

    profile_table = Table(profile_data, colWidths=[180, 324])
    profile_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (1, 0), colors.HexColor("#4f46e5")),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f9fafb")]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
    ]))
    story.append(profile_table)
    story.append(Spacer(1, 16))

    # ─── CUMULATIVE STATISTICS ───────────────────────────────────────────────────
    story.append(Paragraph("Attendance Summary Statistics", h2_style))

    pct = stats["attendance_percentage"]
    pct_color = "#16a34a" if pct >= 85 else ("#f97316" if pct >= 75 else "#dc2626")

    stat_value_pct_style = ParagraphStyle(
        'StatValuePct',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=colors.HexColor(pct_color)
    )

    safe_leave = stats["remaining_safe_leave"]
    sl_color = "#dc2626" if safe_leave <= 0 else ("#f97316" if safe_leave <= 5 else "#1e1b4b")
    stat_value_sl_style = ParagraphStyle(
        'StatValueSL',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=colors.HexColor(sl_color)
    )

    stats_data = [
        [
            Paragraph("Metric", header_col_style),
            Paragraph("Value", header_col_style),
            Paragraph("Metric", header_col_style),
            Paragraph("Value", header_col_style),
        ],
        [
            Paragraph("Total Working Days", body_style),
            Paragraph(str(stats["total_working_days"]), value_style),
            Paragraph("Present Days", body_style),
            Paragraph(str(stats["present_days"]), value_style),
        ],
        [
            Paragraph("Absent Days", body_style),
            Paragraph(str(stats["absent_days"]), value_style),
            Paragraph("OD Days", body_style),
            Paragraph(str(stats["od_days"]), value_style),
        ],
        [
            Paragraph("Attendance Percentage", body_style),
            Paragraph(f"{pct}%", stat_value_pct_style),
            Paragraph("Remaining Safe Leaves", body_style),
            Paragraph(str(safe_leave), stat_value_sl_style),
        ],
    ]

    stats_table = Table(stats_data, colWidths=[180, 72, 180, 72])
    stats_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#4f46e5")),
        ('SPAN', (1, 3), (1, 3)),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0f9ff")]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
    ]))
    story.append(stats_table)
    story.append(Spacer(1, 16))

    story.append(PageBreak())

    # ─── ABSENCE LOG ─────────────────────────────────────────────────────────────
    story.append(Paragraph("Absence Details Log", h2_style))

    ab_headers = [
        Paragraph("Date", header_col_style),
        Paragraph("Session", header_col_style),
        Paragraph("Reason / Remarks", header_col_style),
    ]

    ab_rows = []
    if not absence_log:
        ab_rows.append([
            Paragraph("No absences on record — perfect attendance!", body_style), "", ""
        ])
    else:
        for ab in absence_log:
            ab_rows.append([
                Paragraph(ab["date"], body_style),
                Paragraph(ab["session"], body_style),
                Paragraph(ab.get("reason", "Not specified"), body_style),
            ])

    ab_table_data = [ab_headers] + ab_rows
    ab_table = Table(ab_table_data, colWidths=[90, 60, 354])

    ab_style = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#4f46e5")),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
    ]
    if not absence_log:
        ab_style.append(('SPAN', (0, 1), (2, 1)))
        ab_style.append(('ALIGN', (0, 1), (2, 1), 'CENTER'))
    else:
        ab_style.append(('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#fff7f7")]))

    ab_table.setStyle(TableStyle(ab_style))
    story.append(ab_table)
    story.append(Spacer(1, 20))

    # ─── OD LOG ──────────────────────────────────────────────────────────────────
    story.append(Paragraph("On-Duty (OD) Activity Log", h2_style))

    od_headers = [
        Paragraph("Date", header_col_style),
        Paragraph("Session", header_col_style),
        Paragraph("OD Type", header_col_style),
        Paragraph("Event Name", header_col_style),
        Paragraph("Place", header_col_style)
    ]

    od_rows = []
    if not od_log:
        od_rows.append([Paragraph("No OD records for this student.", body_style), "", "", "", "", ""])
    else:
        for od in od_log:
            od_rows.append([
                Paragraph(od["date"], body_style),
                Paragraph(od["session"], body_style),
                Paragraph(od.get("od_type", ""), body_style),
                Paragraph(od.get("event_name", ""), body_style),
                Paragraph(od.get("place", ""), body_style)
            ])

    od_table_data = [od_headers] + od_rows
    od_table_indiv = Table(od_table_data, colWidths=[62, 48, 60, 154, 180])

    od_style_indiv = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#4f46e5")),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
    ]
    if not od_log:
        od_style_indiv.append(('SPAN', (0, 1), (4, 1)))
        od_style_indiv.append(('ALIGN', (0, 1), (4, 1), 'CENTER'))
    else:
        od_style_indiv.append(('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0fdf4")]))

    od_table_indiv.setStyle(TableStyle(od_style_indiv))
    story.append(od_table_indiv)

    # Build document with header/footer numbering
    doc.build(story, canvasmaker=NumberedCanvas)

