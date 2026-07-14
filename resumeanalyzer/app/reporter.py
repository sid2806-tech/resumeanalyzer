import datetime
import os
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    """
    Custom canvas to implement a 'Page X of Y' footer.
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
            self.draw_page_number(num_pages)
            super().showPage()
        super().save()

    def draw_page_number(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 9)
        self.setFillColor(colors.HexColor("#555555"))
        
        # Draw a footer line
        self.setStrokeColor(colors.HexColor("#DDDDDD"))
        self.setLineWidth(0.5)
        self.line(36, 45, 576, 45) # Margins of 0.5 inch
        
        # Footer text
        date_str = datetime.date.today().strftime("%B %d, %Y")
        footer_text = f"Resume Analysis Report  |  Generated on {date_str}"
        page_text = f"Page {self._pageNumber} of {page_count}"
        
        self.drawString(36, 32, footer_text)
        self.drawRightString(576, 32, page_text)
        self.restoreState()


def generate_pdf_report(
    analysis_data: dict,
    resume_name: str,
    output_path: str,
    api_provider: str,
    model_name: str
) -> None:
    """
    Generates a beautiful PDF report of the resume analysis.
    
    Args:
        analysis_data (dict): The parsed JSON analysis output from the LLM.
        resume_name (str): Original filename of the resume.
        output_path (str): Filepath where the PDF report will be saved.
        api_provider (str): 'Gemini' or 'OpenAI'.
        model_name (str): Model name used for the analysis.
    """
    # 1. Setup Document Template
    # Letter size is 612 x 792 points. With 36pt (0.5 inch) margins:
    # Width = 612 - 72 = 540 points.
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=54,
        bottomMargin=60
    )
    
    # 2. Setup Styles
    styles = getSampleStyleSheet()
    
    # Primary styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        textColor=colors.white
    )
    
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#E0E6ED")
    )
    
    section_title_style = ParagraphStyle(
        'SecTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=colors.white
    )
    
    body_style = ParagraphStyle(
        'ReportBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#2C3E50")
    )
    
    body_bold_style = ParagraphStyle(
        'ReportBodyBold',
        parent=body_style,
        fontName='Helvetica-Bold'
    )
    
    bullet_style = ParagraphStyle(
        'ReportBullet',
        parent=body_style,
        leftIndent=15,
        firstLineIndent=-10
    )
    
    kpi_title_style = ParagraphStyle(
        'KPITitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=14,
        textColor=colors.HexColor("#7F8C8D"),
        alignment=1 # Centered
    )
    
    kpi_val_style = ParagraphStyle(
        'KPIVal',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=36,
        leading=42,
        textColor=colors.HexColor("#2E4053"),
        alignment=1 # Centered
    )

    story = []
    
    # --- HEADER BANNER ---
    header_data = [
        [Paragraph("AI-POWERED RESUME ANALYZER", title_style)],
        [Paragraph(f"Analysis Report for <b>{resume_name}</b>", subtitle_style)]
    ]
    header_table = Table(header_data, colWidths=[540])
    header_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#1A2530")),
        ('LEFTPADDING', (0,0), (-1,-1), 16),
        ('RIGHTPADDING', (0,0), (-1,-1), 16),
        ('TOPPADDING', (0,0), (-1,-1), 16),
        ('BOTTOMPADDING', (0,0), (-1,-1), 16),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 15))
    
    # --- METADATA SECTION ---
    date_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    meta_text = (
        f"<b>Analysis Details:</b> Generated on {date_str} using <b>{api_provider} ({model_name})</b>"
    )
    story.append(Paragraph(meta_text, body_style))
    story.append(Spacer(1, 15))
    
    # --- KPI SCORES PANEL (ATS Score & Match Percentage) ---
    kpi_card_1 = [
        [Paragraph("ATS SCORE", kpi_title_style)],
        [Spacer(1, 4)],
        [Paragraph(f"{analysis_data.get('ats_score', 0)}<font size=16>/100</font>", kpi_val_style)]
    ]
    t_card_1 = Table(kpi_card_1, colWidths=[250])
    
    # Set border color based on score level
    score = analysis_data.get('ats_score', 0)
    if score >= 80:
        score_color = colors.HexColor("#2ECC71") # Green
    elif score >= 50:
        score_color = colors.HexColor("#F39C12") # Orange
    else:
        score_color = colors.HexColor("#E74C3C") # Red
        
    t_card_1.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#F8F9F9")),
        ('BOX', (0,0), (-1,-1), 1.5, score_color),
        ('TOPPADDING', (0,0), (-1,-1), 10),
        ('BOTTOMPADDING', (0,0), (-1,-1), 12),
    ]))
    
    kpi_card_2 = [
        [Paragraph("MATCH PERCENTAGE", kpi_title_style)],
        [Spacer(1, 4)],
        [Paragraph(f"{analysis_data.get('match_percentage', 0)}%", kpi_val_style)]
    ]
    t_card_2 = Table(kpi_card_2, colWidths=[250])
    match_pct = analysis_data.get('match_percentage', 0)
    if match_pct >= 80:
        match_color = colors.HexColor("#27AE60")
    elif match_pct >= 50:
        match_color = colors.HexColor("#E67E22")
    else:
        match_color = colors.HexColor("#C0392B")
        
    t_card_2.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#F8F9F9")),
        ('BOX', (0,0), (-1,-1), 1.5, match_color),
        ('TOPPADDING', (0,0), (-1,-1), 10),
        ('BOTTOMPADDING', (0,0), (-1,-1), 12),
    ]))
    
    kpis_table = Table([[t_card_1, t_card_2]], colWidths=[265, 275])
    kpis_table.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(kpis_table)
    story.append(Spacer(1, 20))
    
    # --- HELPER: SECTION HEADER ---
    def create_section_header(title):
        header_p = Table([[Paragraph(title, section_title_style)]], colWidths=[540])
        header_p.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#2C3E50")),
            ('TOPPADDING', (0,0), (-1,-1), 5),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5),
            ('LEFTPADDING', (0,0), (-1,-1), 10),
        ]))
        return KeepTogether([header_p, Spacer(1, 8)])

    # --- SECTION 1: EXECUTIVE SUMMARY ---
    story.append(create_section_header("EXECUTIVE SUMMARY"))
    summary_text = analysis_data.get('summary', "No summary provided.")
    story.append(Paragraph(summary_text, body_style))
    story.append(Spacer(1, 20))
    
    # --- SECTION 2: SKILLS ANALYSIS ---
    story.append(create_section_header("SKILLS ANALYSIS"))
    
    missing_skills = analysis_data.get('missing_skills', [])
    rec_skills = analysis_data.get('recommended_skills', [])
    
    skills_flowables = []
    skills_flowables.append(Paragraph("<b>Missing Skills (Crucial gaps identified):</b>", body_style))
    if missing_skills:
        for skill in missing_skills:
            skills_flowables.append(Paragraph(f"&bull; {skill}", bullet_style))
    else:
        skills_flowables.append(Paragraph("No critical missing skills identified.", bullet_style))
        
    skills_flowables.append(Spacer(1, 10))
    skills_flowables.append(Paragraph("<b>Recommended Skills (To stand out):</b>", body_style))
    if rec_skills:
        for skill in rec_skills:
            skills_flowables.append(Paragraph(f"&bull; {skill}", bullet_style))
    else:
        skills_flowables.append(Paragraph("No specific recommended skills identified.", bullet_style))
        
    story.append(KeepTogether(skills_flowables))
    story.append(Spacer(1, 20))
    
    # --- SECTION 3: STRENGTHS & WEAKNESSES ---
    story.append(create_section_header("STRENGTHS & WEAKNESSES"))
    
    strengths = analysis_data.get('strengths', [])
    weaknesses = analysis_data.get('weaknesses', [])
    
    sw_flowables = []
    sw_flowables.append(Paragraph("<b>Key Strengths:</b>", body_style))
    if strengths:
        for strg in strengths:
            sw_flowables.append(Paragraph(f"&bull; {strg}", bullet_style))
    else:
        sw_flowables.append(Paragraph("No key strengths listed.", bullet_style))
        
    sw_flowables.append(Spacer(1, 10))
    sw_flowables.append(Paragraph("<b>Areas for Improvement:</b>", body_style))
    if weaknesses:
        for weak in weaknesses:
            sw_flowables.append(Paragraph(f"&bull; {weak}", bullet_style))
    else:
        sw_flowables.append(Paragraph("No areas for improvement listed.", bullet_style))
        
    story.append(KeepTogether(sw_flowables))
    story.append(Spacer(1, 20))
    
    # --- SECTION 4: CUSTOM INTERVIEW QUESTIONS ---
    story.append(create_section_header("TAILORED INTERVIEW QUESTIONS"))
    
    questions = analysis_data.get('interview_questions', [])
    q_flowables = []
    q_flowables.append(Paragraph("Use these customized questions to prepare or screen for identified gaps:", body_style))
    q_flowables.append(Spacer(1, 6))
    if questions:
        for idx, q in enumerate(questions):
            q_flowables.append(Paragraph(f"<b>Q{idx+1}:</b> {q}", bullet_style))
            q_flowables.append(Spacer(1, 4))
    else:
        q_flowables.append(Paragraph("No custom interview questions generated.", bullet_style))
        
    story.append(KeepTogether(q_flowables))
    
    # 3. Build Document using NumberedCanvas
    doc.build(story, canvasmaker=NumberedCanvas)
