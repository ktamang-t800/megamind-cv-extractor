from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


BASE_DIR = Path(__file__).resolve().parent.parent
GENERATED_DIR = BASE_DIR / "data" / "generated_profiles"
LOGO_PATH = BASE_DIR / "assets" / "megamind_logo.png"

GENERATED_DIR.mkdir(parents=True, exist_ok=True)

COMPANY_NAME = "Megamind Business Consult Pvt. Ltd."
WEBSITE = "https://megamindbiz.com/"

SOFT_BEIGE = "ECE9DF"
LIGHT_BEIGE = "F7F5EF"
BORDER_COLOR = "CFCBC0"
DARK_TEXT = "222222"
MEDIUM_TEXT = "555555"


def clean_value(value):
    if value is None:
        return "Not specified"

    if isinstance(value, list):
        if not value:
            return "Not specified"
        return ", ".join(str(item) for item in value if item)

    value = str(value).strip()
    return value if value else "Not specified"


def has_value(value):
    if value is None:
        return False

    if isinstance(value, list):
        return len([item for item in value if str(item).strip()]) > 0

    if isinstance(value, dict):
        return any(has_value(v) for v in value.values())

    return bool(str(value).strip())


def make_safe_filename(value):
    value = clean_value(value).replace(" ", "_")
    value = "".join(ch for ch in value if ch.isalnum() or ch in ("_", "-", "."))
    return value[:80]


def set_cell_background(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_border(cell, color=BORDER_COLOR):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()

    borders = tc_pr.first_child_found_in("w:tcBorders")
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)

    for border_name in ["top", "left", "bottom", "right", "insideH", "insideV"]:
        border = OxmlElement(f"w:{border_name}")
        border.set(qn("w:val"), "single")
        border.set(qn("w:sz"), "4")
        border.set(qn("w:space"), "0")
        border.set(qn("w:color"), color)
        borders.append(border)


def set_paragraph_font(paragraph, size=9, bold=False, color=DARK_TEXT):
    for run in paragraph.runs:
        run.font.name = "Arial"
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = RGBColor.from_string(color)


def add_heading(document, text):
    table = document.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True

    cell = table.rows[0].cells[0]
    set_cell_background(cell, SOFT_BEIGE)
    set_cell_border(cell, SOFT_BEIGE)

    paragraph = cell.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT

    run = paragraph.add_run(text)
    run.bold = True
    run.font.name = "Arial"
    run.font.size = Pt(14)
    run.font.color.rgb = RGBColor.from_string(DARK_TEXT)

    paragraph.paragraph_format.space_before = Pt(2)
    paragraph.paragraph_format.space_after = Pt(2)

    document.add_paragraph()


def add_info_table(document, rows):
    visible_rows = [(label, value) for label, value in rows if has_value(value)]

    if not visible_rows:
        return

    table = document.add_table(rows=0, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True

    for label, value in visible_rows:
        cells = table.add_row().cells

        cells[0].width = Inches(2.2)
        cells[1].width = Inches(4.8)

        cells[0].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        cells[1].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER

        set_cell_background(cells[0], LIGHT_BEIGE)
        set_cell_border(cells[0])
        set_cell_border(cells[1])

        cells[0].text = ""
        label_para = cells[0].paragraphs[0]
        label_run = label_para.add_run(label)
        label_run.bold = True
        label_run.font.name = "Arial"
        label_run.font.size = Pt(10)
        label_run.font.color.rgb = RGBColor.from_string(DARK_TEXT)

        cells[1].text = ""
        value_para = cells[1].paragraphs[0]
        value_run = value_para.add_run(clean_value(value))
        value_run.font.name = "Arial"
        value_run.font.size = Pt(10)
        value_run.font.color.rgb = RGBColor.from_string(DARK_TEXT)

    document.add_paragraph()


def add_bullets(document, values):
    if not has_value(values):
        return

    if isinstance(values, str):
        paragraph = document.add_paragraph(values)
        set_paragraph_font(paragraph, size=10)
        return

    for item in values:
        if item:
            paragraph = document.add_paragraph(style="List Bullet")
            run = paragraph.add_run(str(item))
            run.font.name = "Arial"
            run.font.size = Pt(10)
            run.font.color.rgb = RGBColor.from_string(DARK_TEXT)


def add_paragraph_text(document, text):
    paragraph = document.add_paragraph()
    run = paragraph.add_run(clean_value(text))
    run.font.name = "Arial"
    run.font.size = Pt(10)
    run.font.color.rgb = RGBColor.from_string(DARK_TEXT)
    paragraph.paragraph_format.space_after = Pt(6)


def add_work_experience(document, work_experience):
    if not has_value(work_experience):
        return

    add_heading(document, "Work Experience")

    for index, job in enumerate(work_experience, start=1):
        if not isinstance(job, dict) or not has_value(job):
            continue

        job_title = clean_value(job.get("job_title"))
        company_name = clean_value(job.get("company_name"))

        if job_title != "Not specified" and company_name != "Not specified":
            title = f"{index}. {job_title} - {company_name}"
        elif job_title != "Not specified":
            title = f"{index}. {job_title}"
        elif company_name != "Not specified":
            title = f"{index}. {company_name}"
        else:
            title = f"{index}. Experience"

        paragraph = document.add_paragraph()
        run = paragraph.add_run(title)
        run.bold = True
        run.font.name = "Arial"
        run.font.size = Pt(11)
        run.font.color.rgb = RGBColor.from_string(DARK_TEXT)

        add_info_table(
            document,
            [
                ("Start Date", job.get("start_date")),
                ("End Date", job.get("end_date")),
                ("Duration", job.get("duration")),
            ],
        )

        responsibilities = job.get("responsibilities") or []

        if has_value(responsibilities):
            paragraph = document.add_paragraph()
            run = paragraph.add_run("Key Responsibilities")
            run.bold = True
            run.font.name = "Arial"
            run.font.size = Pt(10)
            add_bullets(document, responsibilities)


def add_education(document, education):
    if not has_value(education):
        return

    add_heading(document, "Education")

    for index, edu in enumerate(education, start=1):
        if not isinstance(edu, dict) or not has_value(edu):
            continue

        degree = clean_value(edu.get("degree"))
        institution = clean_value(edu.get("institution"))

        if degree != "Not specified" and institution != "Not specified":
            title = f"{index}. {degree} - {institution}"
        elif degree != "Not specified":
            title = f"{index}. {degree}"
        elif institution != "Not specified":
            title = f"{index}. {institution}"
        else:
            title = f"{index}. Education"

        paragraph = document.add_paragraph()
        run = paragraph.add_run(title)
        run.bold = True
        run.font.name = "Arial"
        run.font.size = Pt(11)
        run.font.color.rgb = RGBColor.from_string(DARK_TEXT)

        add_info_table(
            document,
            [
                ("Year", edu.get("year")),
                ("Specialization", edu.get("specialization")),
            ],
        )


def generate_candidate_profile_docx(
    candidate_data,
    candidate_id,
    role_requested_by_client=None,
    client_company_name=None,
):
    """
    Generate client-facing Word profile.

    Privacy rule:
    Candidate phone, email, client company, role requested, focal person,
    expected salary, notice period, and remarks are not shown.
    """

    full_name = clean_value(candidate_data.get("full_name"))
    safe_name = make_safe_filename(full_name)
    safe_candidate_id = make_safe_filename(candidate_id)

    output_path = GENERATED_DIR / f"{safe_candidate_id}_{safe_name}_Candidate_Profile.docx"

    document = Document()

    section = document.sections[0]
    section.top_margin = Inches(0.5)
    section.bottom_margin = Inches(0.5)
    section.left_margin = Inches(0.6)
    section.right_margin = Inches(0.6)

    if LOGO_PATH.exists():
        paragraph = document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = paragraph.add_run()
        run.add_picture(str(LOGO_PATH), width=Inches(1.0))

    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run(COMPANY_NAME)
    run.bold = True
    run.font.name = "Arial"
    run.font.size = Pt(18)
    run.font.color.rgb = RGBColor.from_string(DARK_TEXT)

    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run(WEBSITE)
    run.font.name = "Arial"
    run.font.size = Pt(10)
    run.font.color.rgb = RGBColor.from_string(MEDIUM_TEXT)

    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run("Candidate Profile")
    run.bold = True
    run.font.name = "Arial"
    run.font.size = Pt(24)
    run.font.color.rgb = RGBColor.from_string(DARK_TEXT)

    add_info_table(
        document,
        [
            ("Candidate ID", candidate_id),
        ],
    )

    add_heading(document, "Basic Candidate Information")

    add_info_table(
        document,
        [
            ("Candidate Name", candidate_data.get("full_name")),
            ("Current Location", candidate_data.get("current_location")),
            ("Highest Education", candidate_data.get("highest_education")),
            ("Total Experience", candidate_data.get("total_experience")),
            ("Current / Latest Job Title", candidate_data.get("current_job_title")),
            ("Current / Latest Employer", candidate_data.get("current_employer")),
        ],
    )

    if has_value(candidate_data.get("professional_summary")):
        add_heading(document, "Professional Summary")
        add_paragraph_text(document, candidate_data.get("professional_summary"))

    if has_value(candidate_data.get("key_skills")):
        add_heading(document, "Core Skills")
        add_bullets(document, candidate_data.get("key_skills"))

    add_work_experience(document, candidate_data.get("work_experience"))

    add_education(document, candidate_data.get("education"))

    if has_value(candidate_data.get("achievements")):
        add_heading(document, "Achievements")
        add_bullets(document, candidate_data.get("achievements"))

    if has_value(candidate_data.get("certifications")):
        add_heading(document, "Certifications")
        add_bullets(document, candidate_data.get("certifications"))

    if has_value(candidate_data.get("languages")):
        add_heading(document, "Languages")
        add_bullets(document, candidate_data.get("languages"))

    document.add_paragraph()

    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run(
        "This candidate profile has been prepared by Megamind Business Consult Pvt. Ltd. for client review."
    )
    run.font.name = "Arial"
    run.font.size = Pt(8)
    run.font.color.rgb = RGBColor.from_string(MEDIUM_TEXT)

    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run(
        "Candidate personal contact details are not included in this client-facing profile."
    )
    run.font.name = "Arial"
    run.font.size = Pt(8)
    run.font.color.rgb = RGBColor.from_string(MEDIUM_TEXT)

    document.save(output_path)

    return output_path