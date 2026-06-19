from pathlib import Path
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
)


BASE_DIR = Path(__file__).resolve().parent.parent
GENERATED_DIR = BASE_DIR / "data" / "generated_profiles"
LOGO_PATH = BASE_DIR / "assets" / "megamind_logo.png"

GENERATED_DIR.mkdir(parents=True, exist_ok=True)


COMPANY_NAME = "Megamind Business Consultant Pvt. Ltd."
WEBSITE = "https://megamindbiz.com/"

SOFT_BEIGE = colors.HexColor("#ECE9DF")
LIGHT_BEIGE = colors.HexColor("#F7F5EF")
DARK_TEXT = colors.HexColor("#222222")
MEDIUM_TEXT = colors.HexColor("#555555")
BORDER = colors.HexColor("#CFCBC0")


def clean_value(value):
    """Return safe display value."""
    if value is None:
        return "Not specified"

    if isinstance(value, list):
        if not value:
            return "Not specified"
        return ", ".join(str(item) for item in value if item)

    value = str(value).strip()
    if not value:
        return "Not specified"

    return value


def has_value(value):
    """Check whether value should be shown in PDF."""
    if value is None:
        return False

    if isinstance(value, list):
        return len([item for item in value if str(item).strip()]) > 0

    if isinstance(value, dict):
        return any(has_value(v) for v in value.values())

    return bool(str(value).strip())


def make_safe_filename(value):
    """Create safe filename text."""
    value = clean_value(value)
    value = value.replace(" ", "_")
    value = "".join(ch for ch in value if ch.isalnum() or ch in ("_", "-", "."))
    return value[:80]


def create_styles():
    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="company_name",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=18,
            alignment=TA_CENTER,
            textColor=DARK_TEXT,
            spaceAfter=2,
        )
    )

    styles.add(
        ParagraphStyle(
            name="company_website",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=10,
            alignment=TA_CENTER,
            textColor=MEDIUM_TEXT,
        )
    )

    styles.add(
        ParagraphStyle(
            name="document_title",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=22,
            alignment=TA_CENTER,
            textColor=DARK_TEXT,
            spaceBefore=8,
            spaceAfter=10,
        )
    )

    styles.add(
        ParagraphStyle(
            name="section_title",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=15,
            textColor=DARK_TEXT,
            backColor=SOFT_BEIGE,
            borderPadding=6,
            spaceBefore=10,
            spaceAfter=6,
        )
    )

    styles.add(
        ParagraphStyle(
            name="normal_text",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            alignment=TA_LEFT,
            textColor=DARK_TEXT,
        )
    )

    styles.add(
        ParagraphStyle(
            name="label_text",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=13,
            alignment=TA_LEFT,
            textColor=DARK_TEXT,
        )
    )

    styles.add(
        ParagraphStyle(
            name="role_title",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=13,
            alignment=TA_LEFT,
            textColor=DARK_TEXT,
            spaceBefore=4,
            spaceAfter=2,
        )
    )

    styles.add(
        ParagraphStyle(
            name="bullet_text",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            leftIndent=12,
            bulletIndent=4,
            textColor=DARK_TEXT,
        )
    )

    styles.add(
        ParagraphStyle(
            name="small_text",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=10,
            alignment=TA_CENTER,
            textColor=MEDIUM_TEXT,
        )
    )

    return styles


def add_section_title(story, title, styles):
    story.append(Spacer(1, 8))
    story.append(Paragraph(title, styles["section_title"]))
    story.append(Spacer(1, 4))


def add_paragraph_section(story, title, text, styles):
    if not has_value(text):
        return

    add_section_title(story, title, styles)
    story.append(Paragraph(clean_value(text), styles["normal_text"]))


def add_list_section(story, title, values, styles):
    if not has_value(values):
        return

    add_section_title(story, title, styles)

    if isinstance(values, str):
        story.append(Paragraph(values, styles["normal_text"]))
        return

    for item in values:
        if item:
            story.append(Paragraph(str(item), styles["bullet_text"], bulletText="•"))


def build_info_table(data_rows, styles):
    visible_rows = [(label, value) for label, value in data_rows if has_value(value)]

    if not visible_rows:
        return None

    table_data = []

    for label, value in visible_rows:
        table_data.append(
            [
                Paragraph(f"<b>{label}</b>", styles["normal_text"]),
                Paragraph(clean_value(value), styles["normal_text"]),
            ]
        )

    table = Table(table_data, colWidths=[2.05 * inch, 4.75 * inch])

    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), LIGHT_BEIGE),
                ("TEXTCOLOR", (0, 0), (-1, -1), DARK_TEXT),
                ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.25, BORDER),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )

    return table


def add_table_if_exists(story, table):
    if table is not None:
        story.append(table)


def add_work_experience_section(story, work_experience, styles):
    if not has_value(work_experience):
        return

    add_section_title(story, "Work Experience", styles)

    for index, job in enumerate(work_experience, start=1):
        if not isinstance(job, dict) or not has_value(job):
            continue

        title = clean_value(job.get("job_title"))
        company = clean_value(job.get("company_name"))

        if title == "Not specified" and company == "Not specified":
            heading = f"Experience {index}"
        elif title != "Not specified" and company != "Not specified":
            heading = f"{index}. {title} - {company}"
        elif title != "Not specified":
            heading = f"{index}. {title}"
        else:
            heading = f"{index}. {company}"

        story.append(Paragraph(heading, styles["role_title"]))

        detail_rows = [
            ("Start Date", job.get("start_date")),
            ("End Date", job.get("end_date")),
            ("Duration", job.get("duration")),
        ]

        add_table_if_exists(story, build_info_table(detail_rows, styles))

        responsibilities = job.get("responsibilities") or []

        if has_value(responsibilities):
            story.append(Spacer(1, 4))
            story.append(Paragraph("<b>Key Responsibilities</b>", styles["normal_text"]))

            for responsibility in responsibilities:
                if responsibility:
                    story.append(
                        Paragraph(
                            str(responsibility),
                            styles["bullet_text"],
                            bulletText="•",
                        )
                    )

        story.append(Spacer(1, 6))


def add_education_section(story, education, styles):
    if not has_value(education):
        return

    add_section_title(story, "Education", styles)

    for index, edu in enumerate(education, start=1):
        if not isinstance(edu, dict) or not has_value(edu):
            continue

        degree = clean_value(edu.get("degree"))
        institution = clean_value(edu.get("institution"))

        if degree == "Not specified" and institution == "Not specified":
            heading = f"Education {index}"
        elif degree != "Not specified" and institution != "Not specified":
            heading = f"{index}. {degree} - {institution}"
        elif degree != "Not specified":
            heading = f"{index}. {degree}"
        else:
            heading = f"{index}. {institution}"

        story.append(Paragraph(heading, styles["role_title"]))

        edu_rows = [
            ("Year", edu.get("year")),
            ("Specialization", edu.get("specialization")),
            ("Location", edu.get("location")),
        ]

        add_table_if_exists(story, build_info_table(edu_rows, styles))
        story.append(Spacer(1, 6))


def generate_candidate_profile_pdf(
    candidate_data,
    candidate_id,
    role_requested_by_client,
    client_company_name,
    focal_person_name=None,
    focal_person_contact=None,
    remarks=None,
):
    """
    Generate client-facing candidate profile PDF.

    Privacy rule:
    Candidate phone number, candidate email, expected salary, notice period,
    remarks, and focal person contact details are intentionally not shown.
    """

    full_name = clean_value(candidate_data.get("full_name"))
    safe_name = make_safe_filename(full_name)
    safe_candidate_id = make_safe_filename(candidate_id)

    output_path = GENERATED_DIR / f"{safe_candidate_id}_{safe_name}_Candidate_Profile.pdf"

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=26,
        bottomMargin=32,
        title=f"{candidate_id} - Candidate Profile",
    )

    styles = create_styles()
    story = []

    if LOGO_PATH.exists():
        logo = Image(str(LOGO_PATH), width=1.15 * inch, height=1.15 * inch)
        logo.hAlign = "CENTER"
        story.append(logo)
        story.append(Spacer(1, 4))

    story.append(Paragraph(COMPANY_NAME, styles["company_name"]))
    story.append(Paragraph(WEBSITE, styles["company_website"]))
    story.append(Paragraph("Candidate Profile", styles["document_title"]))

    tracking_rows = [
        ("Candidate ID", candidate_id),
    ]

    add_table_if_exists(story, build_info_table(tracking_rows, styles))

    add_section_title(story, "Basic Candidate Information", styles)

    basic_rows = [
        ("Candidate Name", candidate_data.get("full_name")),
        ("Current Location", candidate_data.get("current_location")),
        ("Highest Education", candidate_data.get("highest_education")),
        ("Total Experience", candidate_data.get("total_experience")),
        ("Current / Latest Job Title", candidate_data.get("current_job_title")),
        ("Current / Latest Employer", candidate_data.get("current_employer")),
    ]

    add_table_if_exists(story, build_info_table(basic_rows, styles))

    add_paragraph_section(
        story,
        "Professional Summary",
        candidate_data.get("professional_summary"),
        styles,
    )

    add_list_section(
        story,
        "Core Skills",
        candidate_data.get("key_skills"),
        styles,
    )

    add_work_experience_section(
        story,
        candidate_data.get("work_experience"),
        styles,
    )

    add_education_section(
        story,
        candidate_data.get("education"),
        styles,
    )

    add_list_section(
        story,
        "Achievements",
        candidate_data.get("achievements"),
        styles,
    )

    add_list_section(
        story,
        "Certifications",
        candidate_data.get("certifications"),
        styles,
    )

    add_list_section(
        story,
        "Languages",
        candidate_data.get("languages"),
        styles,
    )

    story.append(Spacer(1, 10))
    story.append(
        Paragraph(
            "This candidate profile has been prepared by Megamind Business Consultant Pvt. Ltd. for client review.",
            styles["small_text"],
        )
    )

    story.append(Spacer(1, 4))
    story.append(
        Paragraph(
            "Candidate personal contact details are not included in this client-facing profile.",
            styles["small_text"],
        )
    )

    doc.build(story)

    return output_path