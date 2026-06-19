import streamlit as st
from pathlib import Path

APP_TITLE = "Megamind CV Template Extractor"
COMPANY_NAME = "Megamind Business Consultant Pvt. Ltd."
WEBSITE = "https://megamindbiz.com/"

BASE_DIR = Path(__file__).resolve().parent
LOGO_PATH = BASE_DIR / "assets" / "megamind_logo.png"


st.set_page_config(
    page_title=APP_TITLE,
    page_icon="🧠",
    layout="wide",
)


def show_sidebar():
    if LOGO_PATH.exists():
        st.sidebar.image(str(LOGO_PATH), use_container_width=True)

    st.sidebar.title("Megamind")
    st.sidebar.caption(COMPANY_NAME)
    st.sidebar.caption(WEBSITE)

    st.sidebar.markdown("---")
    st.sidebar.info(
        "Use this app to upload CVs, extract candidate data, "
        "generate client-safe candidate profiles, and manage the candidate database."
    )


def main():
    show_sidebar()

    st.title("🧠 Megamind CV Template Extractor")
    st.subheader("Candidate Profile Generator & Internal Database")

    st.markdown(
        """
        Welcome to the **Megamind Business Consultant Pvt. Ltd.** CV management system.

        This app will help you:

        - Upload multiple candidate CVs
        - Extract candidate information
        - Generate Megamind-branded client profile PDFs
        - Hide candidate phone numbers from client-facing templates
        - Maintain an internal searchable candidate database
        """
    )

    st.warning(
        "Important: Candidate phone numbers will be stored only in the internal database. "
        "They will not appear in client-facing PDF profiles."
    )

    st.success("Step 1 setup is complete if you can see this page running.")


if __name__ == "__main__":
    main()