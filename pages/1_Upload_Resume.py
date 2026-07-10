import streamlit as st
from pathlib import Path
from datetime import datetime

from utils.extractor import extract_text_from_file, extract_candidate_data_with_openai
from utils.pdf_generator import generate_candidate_profile_pdf
from utils.docx_generator import generate_candidate_profile_docx
from utils.db import init_db, get_next_candidate_id, save_candidate_record, get_candidate_count

APP_TITLE = "Upload Resume"
COMPANY_NAME = "Megamind Business Consultant Pvt. Ltd."

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "data" / "uploads"
LOGO_PATH = BASE_DIR / "assets" / "megamind_logo.png"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


st.set_page_config(
    page_title=APP_TITLE,
    page_icon="📤",
    layout="wide",
)


def show_sidebar():
    if LOGO_PATH.exists():
        st.sidebar.image(str(LOGO_PATH), use_container_width=True)

    st.sidebar.title("Megamind")
    st.sidebar.caption(COMPANY_NAME)
    st.sidebar.markdown("---")
    st.sidebar.info(
        "Upload candidate CVs, extract data, generate client-safe PDFs, and save records to the database."
    )


def save_uploaded_file(uploaded_file):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_file_name = uploaded_file.name.replace(" ", "_")
    file_path = UPLOAD_DIR / f"{timestamp}_{safe_file_name}"

    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())

    return file_path


def show_list(title, values):
    if not values:
        st.write(f"**{title}:** Not specified")
        return

    st.write(f"**{title}:**")
    for item in values:
        if item:
            st.write(f"- {item}")


def show_work_experience(work_experience):
    st.markdown("**Work Experience**")

    if not work_experience:
        st.write("Not specified")
        return

    for index, job in enumerate(work_experience, start=1):
        if not isinstance(job, dict):
            continue

        job_title = job.get("job_title") or "Not specified"
        company_name = job.get("company_name") or "Not specified"
        start_date = job.get("start_date") or "Not specified"
        end_date = job.get("end_date") or "Not specified"
        duration = job.get("duration") or "Not specified"

        st.write(f"**{index}. {job_title} - {company_name}**")
        st.write(f"Start Date: {start_date}")
        st.write(f"End Date: {end_date}")
        st.write(f"Duration: {duration}")

        responsibilities = job.get("responsibilities") or []
        if responsibilities:
            st.write("Responsibilities:")
            for responsibility in responsibilities:
                st.write(f"- {responsibility}")


def show_education(education):
    st.markdown("**Education**")

    if not education:
        st.write("Not specified")
        return

    for index, edu in enumerate(education, start=1):
        if not isinstance(edu, dict):
            continue

        degree = edu.get("degree") or "Not specified"
        institution = edu.get("institution") or "Not specified"
        year = edu.get("year") or "Not specified"
        specialization = edu.get("specialization") or "Not specified"

        st.write(f"**{index}. {degree} - {institution}**")
        st.write(f"Year: {year}")
        st.write(f"Specialization: {specialization}")


def show_candidate_data(candidate_data, candidate_id):
    st.markdown("#### Internal Extracted Candidate Data")

    st.info(f"Candidate ID: **{candidate_id}**")

    col1, col2 = st.columns(2)

    with col1:
        st.write("**Full Name:**", candidate_data.get("full_name"))
        st.write("**Email:**", candidate_data.get("email"))
        st.write("**Phone:**", candidate_data.get("phone"))
        st.write("**Current Location:**", candidate_data.get("current_location"))
        st.write("**Highest Education:**", candidate_data.get("highest_education"))

    with col2:
        st.write("**Total Experience:**", candidate_data.get("total_experience"))
        st.write("**Current / Latest Job Title:**", candidate_data.get("current_job_title"))
        st.write("**Current / Latest Employer:**", candidate_data.get("current_employer"))

    st.markdown("**Professional Summary**")
    st.write(candidate_data.get("professional_summary") or "Not specified")

    show_list("Core Skills", candidate_data.get("key_skills") or [])
    show_work_experience(candidate_data.get("work_experience") or [])
    show_education(candidate_data.get("education") or [])
    show_list("Achievements", candidate_data.get("achievements") or [])
    show_list("Certifications", candidate_data.get("certifications") or [])
    show_list("Languages", candidate_data.get("languages") or [])


def show_pdf_download_button(pdf_path, candidate_id):
    if not pdf_path.exists():
        st.error("PDF was not generated. Please check the PDF generator.")
        return

    st.success(f"PDF ready: {pdf_path.name}")

    with open(pdf_path, "rb") as pdf_file:
        st.download_button(
            label="⬇️ Download Megamind Candidate Profile PDF",
            data=pdf_file.read(),
            file_name=pdf_path.name,
            mime="application/pdf",
            key=f"download_pdf_{candidate_id}",
            type="primary",
        )


def main():
    init_db()
    show_sidebar()

    st.title("📤 Upload Resume")
    st.caption("Upload candidate CVs and generate Megamind client-facing profile PDFs.")

    total_candidates = get_candidate_count()
    st.info(f"Total candidates currently saved in database: **{total_candidates}**")

    st.markdown("### Client Requirement Details")

    col1, col2 = st.columns(2)

    with col1:
        client_company_name = st.text_input("Client Company Name")

    with col2:
        role_requested_by_client = st.text_input("Role Requested by Client")

    st.caption(
        "These client details are saved internally for tracking. They are not shown in the client-facing PDF."
    )

    st.markdown("### Upload CV Files")

    uploaded_files = st.file_uploader(
        "Upload PDF or DOCX CV files",
        type=["pdf", "docx"],
        accept_multiple_files=True,
    )

    process_button = st.button("Process CVs, Generate Profiles, and Save to Database", type="primary")

    if process_button:
        if not uploaded_files:
            st.error("Please upload at least one CV file.")
            return

        st.markdown("### Processing Result")

        for uploaded_file in uploaded_files:
            try:
                st.markdown("---")

                with st.spinner(f"Processing {uploaded_file.name}..."):
                    file_path = save_uploaded_file(uploaded_file)
                    extracted_text = extract_text_from_file(file_path)

                    if not extracted_text:
                        st.warning(
                            f"No readable text found in {uploaded_file.name}. "
                            "This may be a scanned CV. OCR can be added later."
                        )
                        continue

                    candidate_data = extract_candidate_data_with_openai(extracted_text)
                    candidate_id = get_next_candidate_id()

                    pdf_path = generate_candidate_profile_pdf(
                        candidate_data=candidate_data,
                        candidate_id=candidate_id,
                        role_requested_by_client=role_requested_by_client,
                        client_company_name=client_company_name,
                    )
                    docx_path = generate_candidate_profile_docx(
                        candidate_data=candidate_data,
                        candidate_id=candidate_id,
                        role_requested_by_client=role_requested_by_client,
                        client_company_name=client_company_name,
                    )
                    save_candidate_record(
                        candidate_id=candidate_id,
                        candidate_data=candidate_data,
                        original_file_name=uploaded_file.name,
                        stored_file_path=file_path,
                        generated_pdf_path=pdf_path,
                        client_company_name=client_company_name,
                        role_requested_by_client=role_requested_by_client,
                    )

                st.success(
                    f"Saved to database and generated profile for {uploaded_file.name}"
                )

                show_pdf_download_button(pdf_path, candidate_id)

                if docx_path.exists():
                    with open(docx_path, "rb") as docx_file:
                        st.download_button(
                            label="⬇️ Download Megamind Candidate Profile Word",
                            data=docx_file.read(),
                            file_name=docx_path.name,
                            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                            key=f"download_docx_{candidate_id}",
                        )

                with st.expander(f"View internal extracted details: {uploaded_file.name}"):
                    show_candidate_data(candidate_data, candidate_id)

            except Exception as e:
                st.error(f"Error processing {uploaded_file.name}: {e}")

        st.info(
            "Step 6 complete: Candidate records are now saved in SQLite database. "
            "The dashboard will be created in the next step."
        )


if __name__ == "__main__":
    main()