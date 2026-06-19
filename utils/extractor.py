import json
import os
from pathlib import Path
from typing import Any, Dict

from dotenv import load_dotenv
from openai import OpenAI
from pypdf import PdfReader
from docx import Document

load_dotenv()

client = OpenAI()


def extract_text_from_pdf(file_path: Path) -> str:
    """Extract text from a PDF file."""
    text_parts = []

    try:
        reader = PdfReader(str(file_path))

        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)

    except Exception as e:
        raise RuntimeError(f"Failed to extract text from PDF: {file_path.name}. Error: {e}")

    return "\n".join(text_parts).strip()


def extract_text_from_docx(file_path: Path) -> str:
    """Extract text from a DOCX file."""
    text_parts = []

    try:
        document = Document(str(file_path))

        for paragraph in document.paragraphs:
            if paragraph.text.strip():
                text_parts.append(paragraph.text.strip())

        for table in document.tables:
            for row in table.rows:
                row_text = []
                for cell in row.cells:
                    if cell.text.strip():
                        row_text.append(cell.text.strip())
                if row_text:
                    text_parts.append(" | ".join(row_text))

    except Exception as e:
        raise RuntimeError(f"Failed to extract text from DOCX: {file_path.name}. Error: {e}")

    return "\n".join(text_parts).strip()


def extract_text_from_file(file_path: Path) -> str:
    """Detect file type and extract text."""
    suffix = file_path.suffix.lower()

    if suffix == ".pdf":
        return extract_text_from_pdf(file_path)

    if suffix == ".docx":
        return extract_text_from_docx(file_path)

    raise ValueError(f"Unsupported file type: {suffix}")


def safe_json_loads(raw_text: str) -> Dict[str, Any]:
    """Safely parse JSON returned by the AI."""
    try:
        return json.loads(raw_text)
    except json.JSONDecodeError:
        cleaned = raw_text.strip()

        if cleaned.startswith("```json"):
            cleaned = cleaned.replace("```json", "", 1).strip()

        if cleaned.startswith("```"):
            cleaned = cleaned.replace("```", "", 1).strip()

        if cleaned.endswith("```"):
            cleaned = cleaned[:-3].strip()

        return json.loads(cleaned)


def empty_candidate_data() -> Dict[str, Any]:
    return {
        "full_name": None,
        "email": None,
        "phone": None,
        "current_location": None,
        "highest_education": None,
        "total_experience": None,
        "current_job_title": None,
        "current_employer": None,
        "key_skills": [],
        "work_experience": [],
        "education": [],
        "languages": [],
        "certifications": [],
        "achievements": [],
        "professional_summary": None,
    }


def extract_candidate_data_with_openai(cv_text: str) -> Dict[str, Any]:
    """
    Use OpenAI API to extract structured candidate data from CV text.
    The model must return valid JSON only.
    """

    if not cv_text or len(cv_text.strip()) < 50:
        return empty_candidate_data()

    prompt = f"""
You are an expert recruitment CV parser for a consulting firm.

Extract structured candidate information from the CV text below.

Very important rules:
- Return valid JSON only.
- Do not include markdown.
- Do not invent or assume information.
- Only use information clearly available in the CV text.
- If a field is missing, use null.
- For list fields, use an empty list if missing.
- Phone number and email are for internal database only.
- Do not include candidate phone number or email in summaries.
- Do not include home address unless it is clearly shown as current location.
- Do not extract nationality.
- Do not extract expected salary.
- Do not extract notice period.

Professional summary rules:
- Write a short, professional 2 to 3 sentence summary.
- The summary must be based only on facts from the CV.
- Do not add fake years, fake skills, fake industries, fake achievements, or fake employers.
- If the CV has very limited information, write a conservative summary only.

Work experience rules:
- Extract every work experience record available in the CV.
- If the CV has 3 jobs, return 3 work experience records.
- If the CV has 10 jobs, return 10 work experience records.
- Do not merge separate jobs into one summary.
- For each role, capture job title, company, dates, duration, location, and responsibilities only if present.
- Responsibilities must be specific bullet points from the CV where possible.
- If responsibilities are not clearly listed, use an empty list.
- Do not create responsibilities from imagination.

Education rules:
- Extract every education record available in the CV.
- Capture degree, institution, year, specialization, and location only if present.

Achievements rules:
- Extract awards, scholarships, competitions, honors, publications, recognition, or notable achievements if available.
- Do not create achievements if they are not present.

Required JSON format:
{{
  "full_name": null,
  "email": null,
  "phone": null,
  "current_location": null,
  "highest_education": null,
  "total_experience": null,
  "current_job_title": null,
  "current_employer": null,
  "key_skills": [],
  "work_experience": [
    {{
      "job_title": null,
      "company_name": null,
      "start_date": null,
      "end_date": null,
      "duration": null,
      "location": null,
      "responsibilities": []
    }}
  ],
  "education": [
    {{
      "degree": null,
      "institution": null,
      "year": null,
      "specialization": null,
      "location": null
    }}
  ],
  "languages": [],
  "certifications": [],
  "achievements": [],
  "professional_summary": null
}}

CV TEXT:
{cv_text[:12000]}
"""

    model_name = os.getenv("OPENAI_MODEL", "gpt-5-mini")

    response = client.responses.create(
        model=model_name,
        input=prompt,
    )

    raw_output = response.output_text.strip()
    return safe_json_loads(raw_output)