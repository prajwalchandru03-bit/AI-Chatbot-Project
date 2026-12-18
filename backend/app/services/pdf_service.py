from io import BytesIO
from typing import Dict, Any, List
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from datetime import datetime

def generate_doctor_summary_pdf(
    user_email: str,
    profile_data: Dict[str, Any],
    extracted_conditions: Dict[str, Any],
    current_plan: Dict[str, Any],
    recent_logs: List[Dict[str, Any]]
) -> bytes:
    """
    Generates a professional, clinical-format PDF summary of the user's
    demographics, reported health descriptions, active exercise plan, and compliance logs.
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Heading1"],
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#1e3a8a"),
        alignment=0
    )
    subtitle_style = ParagraphStyle(
        "DocSub",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#4b5563")
    )
    h2_style = ParagraphStyle(
        "DocH2",
        parent=styles["Heading2"],
        fontSize=13,
        leading=16,
        textColor=colors.HexColor("#1e40af"),
        spaceBefore=10,
        spaceAfter=4
    )
    body_style = ParagraphStyle(
        "DocBody",
        parent=styles["Normal"],
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#1f2937")
    )
    bold_style = ParagraphStyle(
        "DocBold",
        parent=body_style,
        fontName="Helvetica-Bold"
    )
    alert_style = ParagraphStyle(
        "DocAlert",
        parent=body_style,
        textColor=colors.HexColor("#991b1b"),
        fontName="Helvetica-Bold"
    )
    disclaimer_style = ParagraphStyle(
        "DocDisclaimer",
        parent=styles["Italic"],
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#6b7280"),
        alignment=1
    )

    elements = []

    # Title & Header
    elements.append(Paragraph("FitGuide - Patient Physical Activity & Wellness Report", title_style))
    elements.append(Paragraph(f"Generated on {datetime.now().strftime('%B %d, %Y at %H:%M UTC')} | Patient Account: {user_email}", subtitle_style))
    elements.append(Spacer(1, 10))
    elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#2563eb"), spaceAfter=12))

    # Patient Profile Table
    elements.append(Paragraph("1. Patient Profile & Demographics", h2_style))
    profile_rows = [
        [
            Paragraph("<b>Age:</b>", body_style),
            Paragraph(f"{profile_data.get('age', 'N/A')} years", body_style),
            Paragraph("<b>Sex:</b>", body_style),
            Paragraph(str(profile_data.get('sex') or 'Not specified').capitalize(), body_style)
        ],
        [
            Paragraph("<b>Height:</b>", body_style),
            Paragraph(f"{profile_data.get('height_cm', 'N/A')} cm" if profile_data.get('height_cm') else "N/A", body_style),
            Paragraph("<b>Weight:</b>", body_style),
            Paragraph(f"{profile_data.get('weight_kg', 'N/A')} kg" if profile_data.get('weight_kg') else "N/A", body_style)
        ],
        [
            Paragraph("<b>Activity Level:</b>", body_style),
            Paragraph(str(profile_data.get('activity_level', 'light')).capitalize(), body_style),
            Paragraph("<b>Primary Goal:</b>", body_style),
            Paragraph(str(profile_data.get('primary_goal', 'stay healthy')).capitalize(), body_style)
        ],
        [
            Paragraph("<b>Risk Classification:</b>", body_style),
            Paragraph(f"<b>{str(profile_data.get('current_risk_level', 'low')).upper()}</b>", alert_style if profile_data.get('current_risk_level') == 'high' else body_style),
            Paragraph("<b>Intensity Cap:</b>", body_style),
            Paragraph(f"<b>{str(profile_data.get('intensity_cap', 'moderate')).upper()}</b>", body_style)
        ],
        [
            Paragraph("<b>Doctor Clearance:</b>", body_style),
            Paragraph("Confirmed by Patient" if profile_data.get('doctor_clearance_confirmed') else "Not Confirmed", body_style),
            Paragraph("<b>Minutes/Day:</b>", body_style),
            Paragraph(f"{profile_data.get('minutes_available', 30)} minutes", body_style)
        ]
    ]

    profile_table = Table(profile_rows, colWidths=[110, 150, 110, 150])
    profile_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    elements.append(profile_table)
    elements.append(Spacer(1, 10))

    # Health Narrative & Extracted Findings
    elements.append(Paragraph("2. Patient-Stated Health Narrative & Guardrails", h2_style))
    raw_text = profile_data.get("raw_health_text") or "None stated"
    conditions = ", ".join(extracted_conditions.get("conditions", [])) or "None identified"
    restrictions = ", ".join(extracted_conditions.get("doctor_restrictions", [])) or "Standard guidelines"

    health_rows = [
        [Paragraph("<b>Patient's Own Words:</b>", body_style), Paragraph(f"\"{raw_text}\"", body_style)],
        [Paragraph("<b>Identified Conditions:</b>", body_style), Paragraph(conditions, body_style)],
        [Paragraph("<b>Restricted Movements:</b>", body_style), Paragraph(restrictions, alert_style)]
    ]
    health_table = Table(health_rows, colWidths=[150, 370])
    health_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#eff6ff")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#bfdbfe")),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    elements.append(health_table)
    elements.append(Spacer(1, 10))

    # Active Daily Plan
    if current_plan:
        elements.append(Paragraph(f"3. Active Recommended Daily Routine: {current_plan.get('title', 'Daily Plan')}", h2_style))
        plan_desc = f"Total Duration: {current_plan.get('total_minutes', 20)} min | Target Intensity: {str(current_plan.get('intensity', 'moderate')).upper()}"
        elements.append(Paragraph(plan_desc, bold_style))
        elements.append(Spacer(1, 4))

        plan_rows = [[Paragraph("<b>Phase</b>", bold_style), Paragraph("<b>Exercise</b>", bold_style), Paragraph("<b>Reps / Time</b>", bold_style), Paragraph("<b>Clinical Modification Notes</b>", bold_style)]]
        
        for phase_name, items in [("Warmup", current_plan.get("warmup", [])), ("Main Set", current_plan.get("main_set", [])), ("Cooldown", current_plan.get("cooldown", []))]:
            for item in items:
                plan_rows.append([
                    Paragraph(phase_name, body_style),
                    Paragraph(item.get("name", ""), bold_style),
                    Paragraph(item.get("duration_or_reps", ""), body_style),
                    Paragraph(f"Easier: {item.get('modification_if_hard', '')}", body_style)
                ])

        plan_table = Table(plan_rows, colWidths=[70, 160, 90, 200])
        plan_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e0e7ff")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        elements.append(plan_table)
        elements.append(Spacer(1, 10))

    # Recent Compliance Logs
    elements.append(Paragraph("4. Recent Activity & Compliance History", h2_style))
    if recent_logs:
        log_rows = [[Paragraph("<b>Date</b>", bold_style), Paragraph("<b>Routine</b>", bold_style), Paragraph("<b>Completed</b>", bold_style), Paragraph("<b>User Difficulty Feedback</b>", bold_style)]]
        for log in recent_logs[:7]:
            status_text = "Completed" if log.get("completed") else "Partial"
            rating = str(log.get("feedback_rating") or "None").replace("_", " ").title()
            log_rows.append([
                Paragraph(str(log.get("log_date")), body_style),
                Paragraph(str(log.get("title")), body_style),
                Paragraph(status_text, body_style),
                Paragraph(rating, body_style)
            ])
        log_table = Table(log_rows, colWidths=[90, 200, 90, 140])
        log_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        elements.append(log_table)
    else:
        elements.append(Paragraph("No logged workouts recorded yet.", body_style))

    elements.append(Spacer(1, 20))
    elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#9ca3af"), spaceAfter=8))
    elements.append(Paragraph(
        "<b>CLINICAL DISCLAIMER:</b> This summary is prepared exclusively for informational consultation between "
        "the patient and their licensed healthcare provider. FitGuide provides general wellness guidance only and "
        "does not diagnose medical conditions, prescribe treatment, or replace professional clinical judgment.",
        disclaimer_style
    ))

    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
