import pandas as pd
import streamlit as st
from pathlib import Path

from utils.db import (
    init_db,
    search_candidates,
    get_candidate_detail,
    update_candidate_dashboard_fields,
    delete_candidate_record,
)

APP_TITLE = "Candidate Dashboard"
COMPANY_NAME = "Megamind Business Consultant Pvt. Ltd."

BASE_DIR = Path(__file__).resolve().parent.parent
LOGO_PATH = BASE_DIR / "assets" / "megamind_logo.png"


st.set_page_config(
    page_title=APP_TITLE,
    page_icon="📊",
    layout="wide",
)


STATUS_OPTIONS = [
    "New",
    "Reviewed",
    "Shortlisted",
    "Submitted to Client",
    "Interviewed",
    "Selected",
    "Rejected",
    "Currently Employed",
    "Employment Completed",
    "Left Company",
    "Replacement Required",
    "Inactive",
]

SUBMISSION_STATUS_OPTIONS = [
    "Prepared",
    "Shared",
    "Interview Requested",
    "Interviewed",
    "Selected",
    "Rejected",
    "On Hold",
]


def show_sidebar():
    if LOGO_PATH.exists():
        st.sidebar.image(str(LOGO_PATH), use_container_width=True)

    st.sidebar.title("Megamind")
    st.sidebar.caption(COMPANY_NAME)
    st.sidebar.markdown("---")
    st.sidebar.info(
        "Search, review, download, edit, and delete candidate records."
    )


def safe_text(value):
    if value is None:
        return ""
    return str(value)


def show_download_button(file_path_text, label, file_name, mime_type, key):
    if not file_path_text:
        st.warning(f"{label} file path not found.")
        return

    file_path = Path(file_path_text)

    if not file_path.exists():
        st.error(f"{label} file does not exist in folder.")
        return

    with open(file_path, "rb") as file:
        st.download_button(
            label=label,
            data=file.read(),
            file_name=file_name,
            mime=mime_type,
            key=key,
            type="primary" if "PDF" in label else "secondary",
        )


def show_list(title, values):
    st.markdown(f"**{title}**")

    if not values:
        st.write("Not specified")
        return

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


def main():
    init_db()
    show_sidebar()

    st.title("📊 Candidate Dashboard")
    st.caption("Internal Megamind candidate database and submission tracker.")

    search_text = st.text_input(
        "Search by Candidate ID, name, phone, email, skills, client company, or role"
    )

    records = search_candidates(search_text)

    st.markdown(f"### Search Results: {len(records)} candidate(s)")

    if not records:
        st.warning("No candidate records found.")
        return

    table_rows = []

    for item in records:
        table_rows.append(
            {
                "Candidate ID": item.get("candidate_id"),
                "Name": item.get("full_name"),
                "Phone": item.get("phone"),
                "Email": item.get("email"),
                "Client Company": item.get("client_company_name"),
                "Role Requested": item.get("role_requested_by_client"),
                "Status": item.get("status"),
                "Submission Status": item.get("submission_status"),
                "Uploaded Date": item.get("uploaded_at"),
                "Skills": item.get("key_skills"),
            }
        )

    df = pd.DataFrame(table_rows)

    st.dataframe(df, use_container_width=True, hide_index=True)

    candidate_options = [item["candidate_id"] for item in records]

    selected_candidate_id = st.selectbox(
        "Select Candidate ID to view / edit / download",
        candidate_options,
    )

    if not selected_candidate_id:
        return

    detail = get_candidate_detail(selected_candidate_id)

    if not detail:
        st.error("Candidate detail not found.")
        return

    st.markdown("---")
    st.markdown(f"## Candidate Detail: {selected_candidate_id}")

    col1, col2 = st.columns(2)

    with col1:
        st.write("**Full Name:**", detail.get("full_name"))
        st.write("**Phone:**", detail.get("phone"))
        st.write("**Email:**", detail.get("email"))
        st.write("**Current Location:**", detail.get("current_location"))
        st.write("**Highest Education:**", detail.get("highest_education"))

    with col2:
        st.write("**Total Experience:**", detail.get("total_experience"))
        st.write("**Current / Latest Job Title:**", detail.get("current_job_title"))
        st.write("**Current / Latest Employer:**", detail.get("current_employer"))
        st.write("**Uploaded Date:**", detail.get("uploaded_at"))
        st.write("**Status:**", detail.get("status"))

    st.markdown("### Downloads")

    file_info = detail.get("file") or {}

    download_col1, download_col2 = st.columns(2)

    with download_col1:
        show_download_button(
            file_path_text=file_info.get("stored_file_path"),
            label="⬇️ Download Original CV",
            file_name=file_info.get("original_file_name") or f"{selected_candidate_id}_Original_CV",
            mime_type="application/octet-stream",
            key=f"original_{selected_candidate_id}",
        )

    with download_col2:
        generated_pdf_path = file_info.get("generated_pdf_path")
        generated_pdf_name = (
            Path(generated_pdf_path).name
            if generated_pdf_path
            else f"{selected_candidate_id}_Candidate_Profile.pdf"
        )

        show_download_button(
            file_path_text=generated_pdf_path,
            label="⬇️ Download Megamind PDF",
            file_name=generated_pdf_name,
            mime_type="application/pdf",
            key=f"pdf_{selected_candidate_id}",
        )

    st.markdown("### Professional Summary")
    st.write(detail.get("professional_summary") or "Not specified")

    col3, col4 = st.columns(2)

    with col3:
        show_list("Core Skills", detail.get("key_skills") or [])
        show_list("Achievements", detail.get("achievements") or [])
        show_list("Certifications", detail.get("certifications") or [])

    with col4:
        show_list("Languages", detail.get("languages") or [])

    with st.expander("View Work Experience", expanded=False):
        show_work_experience(detail.get("work_experience") or [])

    with st.expander("View Education", expanded=False):
        show_education(detail.get("education") or [])

    st.markdown("---")
    st.markdown("## Edit Tracking Details")

    submission = detail.get("submission") or {}

    current_status = detail.get("status") or "New"
    current_submission_status = submission.get("submission_status") or "Prepared"

    edit_col1, edit_col2 = st.columns(2)

    with edit_col1:
        status = st.selectbox(
            "Candidate Status",
            STATUS_OPTIONS,
            index=STATUS_OPTIONS.index(current_status)
            if current_status in STATUS_OPTIONS
            else 0,
        )

        client_company_name = st.text_input(
            "Client Company Name",
            value=safe_text(submission.get("client_company_name")),
        )

        shared_date = st.date_input(
            "Shared Date",
            value=None,
        )

    with edit_col2:
        submission_status = st.selectbox(
            "Submission Status",
            SUBMISSION_STATUS_OPTIONS,
            index=SUBMISSION_STATUS_OPTIONS.index(current_submission_status)
            if current_submission_status in SUBMISSION_STATUS_OPTIONS
            else 0,
        )

        role_requested_by_client = st.text_input(
            "Role Requested by Client",
            value=safe_text(submission.get("role_requested_by_client")),
        )

        comments = st.text_area(
            "Comments",
            value=safe_text(detail.get("comments")),
        )

    if st.button("💾 Save Changes", type="primary"):
        shared_date_text = shared_date.strftime("%Y-%m-%d") if shared_date else None

        update_candidate_dashboard_fields(
            candidate_id=selected_candidate_id,
            status=status,
            comments=comments,
            client_company_name=client_company_name,
            role_requested_by_client=role_requested_by_client,
            submission_status=submission_status,
            shared_date=shared_date_text,
        )

        st.success("Candidate tracking details updated. Refresh the page to see latest values.")

    st.markdown("---")
    st.markdown("## Delete Record")

    st.warning(
        "Use delete only for wrong uploads or test records. "
        "This will remove the candidate from the database."
    )

    confirm_delete = st.checkbox(
        f"I confirm I want to delete candidate {selected_candidate_id}"
    )

    delete_files = st.checkbox(
        "Also delete original CV and generated PDF files from folders",
        value=True,
    )

    if st.button("🗑️ Delete Candidate Record", type="secondary"):
        if not confirm_delete:
            st.error("Please tick the confirmation checkbox before deleting.")
        else:
            delete_candidate_record(
                candidate_id=selected_candidate_id,
                delete_files=delete_files,
            )
            st.success(
                f"Candidate {selected_candidate_id} deleted. Refresh the page to update the dashboard."
            )


if __name__ == "__main__":
    main()