import json
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Any, Dict, Optional, List


BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "megamind_candidates.db"

DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def to_json(value: Any) -> str:
    if value is None:
        return json.dumps([])
    return json.dumps(value, ensure_ascii=False)


def from_json(value: Optional[str]) -> Any:
    if not value:
        return []
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return []


def init_db():
    """Create database tables if they do not already exist."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS app_sequence (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            last_candidate_number INTEGER NOT NULL DEFAULT 0
        )
        """
    )

    cursor.execute(
        """
        INSERT OR IGNORE INTO app_sequence (id, last_candidate_number)
        VALUES (1, 0)
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id TEXT UNIQUE NOT NULL,
            full_name TEXT,
            email TEXT,
            phone TEXT,
            current_location TEXT,
            highest_education TEXT,
            total_experience TEXT,
            current_job_title TEXT,
            current_employer TEXT,
            key_skills_json TEXT,
            work_experience_json TEXT,
            education_json TEXT,
            languages_json TEXT,
            certifications_json TEXT,
            achievements_json TEXT,
            professional_summary TEXT,
            status TEXT DEFAULT 'New',
            comments TEXT,
            is_interviewed INTEGER DEFAULT 0,
            is_selected INTEGER DEFAULT 0,
            is_currently_employed INTEGER DEFAULT 0,
            employer_company_name TEXT,
            contract_start_date TEXT,
            contract_end_date TEXT,
            employment_left_date TEXT,
            left_reason TEXT,
            replacement_required INTEGER DEFAULT 0,
            uploaded_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS candidate_files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id TEXT NOT NULL,
            original_file_name TEXT,
            stored_file_path TEXT,
            generated_pdf_path TEXT,
            uploaded_at TEXT NOT NULL,
            FOREIGN KEY (candidate_id) REFERENCES candidates(candidate_id)
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS candidate_submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id TEXT NOT NULL,
            client_company_name TEXT,
            role_requested_by_client TEXT,
            submission_status TEXT DEFAULT 'Prepared',
            shared_date TEXT,
            notes TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (candidate_id) REFERENCES candidates(candidate_id)
        )
        """
    )

    conn.commit()
    conn.close()


def get_next_candidate_id() -> str:
    """
    Generate Candidate ID from database.

    Format:
    MBC-MMYY-500

    Example:
    MBC-0626-500
    MBC-0626-501

    The sequence starts from 500.
    """

    now = datetime.now()
    month_year = now.strftime("%m%y")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT last_candidate_number FROM app_sequence WHERE id = 1")
    row = cursor.fetchone()

    last_number = row["last_candidate_number"] if row else 0

    if last_number < 499:
        last_number = 499

    next_number = last_number + 1

    cursor.execute(
        """
        UPDATE app_sequence
        SET last_candidate_number = ?
        WHERE id = 1
        """,
        (next_number,),
    )

    conn.commit()
    conn.close()

    return f"MBC-{month_year}-{next_number}"


def save_candidate_record(
    candidate_id: str,
    candidate_data: Dict[str, Any],
    original_file_name: str,
    stored_file_path: Path,
    generated_pdf_path: Path,
    client_company_name: Optional[str],
    role_requested_by_client: Optional[str],
):
    """Save candidate, file details, and client submission tracking."""

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO candidates (
            candidate_id,
            full_name,
            email,
            phone,
            current_location,
            highest_education,
            total_experience,
            current_job_title,
            current_employer,
            key_skills_json,
            work_experience_json,
            education_json,
            languages_json,
            certifications_json,
            achievements_json,
            professional_summary,
            status,
            uploaded_at,
            updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            candidate_id,
            candidate_data.get("full_name"),
            candidate_data.get("email"),
            candidate_data.get("phone"),
            candidate_data.get("current_location"),
            candidate_data.get("highest_education"),
            candidate_data.get("total_experience"),
            candidate_data.get("current_job_title"),
            candidate_data.get("current_employer"),
            to_json(candidate_data.get("key_skills")),
            to_json(candidate_data.get("work_experience")),
            to_json(candidate_data.get("education")),
            to_json(candidate_data.get("languages")),
            to_json(candidate_data.get("certifications")),
            to_json(candidate_data.get("achievements")),
            candidate_data.get("professional_summary"),
            "New",
            now,
            now,
        ),
    )

    cursor.execute(
        """
        INSERT INTO candidate_files (
            candidate_id,
            original_file_name,
            stored_file_path,
            generated_pdf_path,
            uploaded_at
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            candidate_id,
            original_file_name,
            str(stored_file_path),
            str(generated_pdf_path),
            now,
        ),
    )

    cursor.execute(
        """
        INSERT INTO candidate_submissions (
            candidate_id,
            client_company_name,
            role_requested_by_client,
            submission_status,
            shared_date,
            notes,
            created_at,
            updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            candidate_id,
            client_company_name,
            role_requested_by_client,
            "Prepared",
            None,
            None,
            now,
            now,
        ),
    )

    conn.commit()
    conn.close()


def get_candidate_count() -> int:
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) AS total FROM candidates")
    row = cursor.fetchone()

    conn.close()

    return row["total"] if row else 0


def search_candidates(search_text: str = "") -> List[Dict[str, Any]]:
    """Search candidates for dashboard."""

    init_db()

    search_text = (search_text or "").strip()

    conn = get_connection()
    cursor = conn.cursor()

    base_query = """
        SELECT
            c.candidate_id,
            c.full_name,
            c.email,
            c.phone,
            c.current_location,
            c.highest_education,
            c.total_experience,
            c.current_job_title,
            c.current_employer,
            c.key_skills_json,
            c.status,
            c.comments,
            c.uploaded_at,
            cs.client_company_name,
            cs.role_requested_by_client,
            cs.submission_status,
            cs.shared_date,
            cf.original_file_name,
            cf.stored_file_path,
            cf.generated_pdf_path
        FROM candidates c
        LEFT JOIN candidate_submissions cs
            ON c.candidate_id = cs.candidate_id
        LEFT JOIN candidate_files cf
            ON c.candidate_id = cf.candidate_id
    """

    if search_text:
        like_text = f"%{search_text}%"
        query = (
            base_query
            + """
            WHERE
                c.candidate_id LIKE ?
                OR c.full_name LIKE ?
                OR c.email LIKE ?
                OR c.phone LIKE ?
                OR c.current_location LIKE ?
                OR c.current_job_title LIKE ?
                OR c.current_employer LIKE ?
                OR c.key_skills_json LIKE ?
                OR cs.client_company_name LIKE ?
                OR cs.role_requested_by_client LIKE ?
            ORDER BY c.uploaded_at DESC
            """
        )

        cursor.execute(
            query,
            (
                like_text,
                like_text,
                like_text,
                like_text,
                like_text,
                like_text,
                like_text,
                like_text,
                like_text,
                like_text,
            ),
        )
    else:
        query = base_query + " ORDER BY c.uploaded_at DESC"
        cursor.execute(query)

    rows = cursor.fetchall()
    conn.close()

    results = []

    for row in rows:
        item = dict(row)
        skills = from_json(item.get("key_skills_json"))
        item["key_skills"] = ", ".join(skills[:8]) if skills else ""
        results.append(item)

    return results


def get_candidate_detail(candidate_id: str) -> Optional[Dict[str, Any]]:
    """Get full candidate details."""

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT *
        FROM candidates
        WHERE candidate_id = ?
        """,
        (candidate_id,),
    )

    candidate = cursor.fetchone()

    if not candidate:
        conn.close()
        return None

    cursor.execute(
        """
        SELECT *
        FROM candidate_files
        WHERE candidate_id = ?
        ORDER BY uploaded_at DESC
        LIMIT 1
        """,
        (candidate_id,),
    )
    file_row = cursor.fetchone()

    cursor.execute(
        """
        SELECT *
        FROM candidate_submissions
        WHERE candidate_id = ?
        ORDER BY created_at DESC
        LIMIT 1
        """,
        (candidate_id,),
    )
    submission_row = cursor.fetchone()

    conn.close()

    data = dict(candidate)

    data["key_skills"] = from_json(data.get("key_skills_json"))
    data["work_experience"] = from_json(data.get("work_experience_json"))
    data["education"] = from_json(data.get("education_json"))
    data["languages"] = from_json(data.get("languages_json"))
    data["certifications"] = from_json(data.get("certifications_json"))
    data["achievements"] = from_json(data.get("achievements_json"))

    data["file"] = dict(file_row) if file_row else {}
    data["submission"] = dict(submission_row) if submission_row else {}

    return data


def update_candidate_dashboard_fields(
    candidate_id: str,
    status: str,
    comments: Optional[str],
    client_company_name: Optional[str],
    role_requested_by_client: Optional[str],
    submission_status: Optional[str],
    shared_date: Optional[str],
):
    """Update dashboard-editable fields."""

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        UPDATE candidates
        SET status = ?,
            comments = ?,
            updated_at = ?
        WHERE candidate_id = ?
        """,
        (
            status,
            comments,
            now,
            candidate_id,
        ),
    )

    cursor.execute(
        """
        UPDATE candidate_submissions
        SET client_company_name = ?,
            role_requested_by_client = ?,
            submission_status = ?,
            shared_date = ?,
            updated_at = ?
        WHERE candidate_id = ?
        """,
        (
            client_company_name,
            role_requested_by_client,
            submission_status,
            shared_date,
            now,
            candidate_id,
        ),
    )

    conn.commit()
    conn.close()


def delete_candidate_record(candidate_id: str, delete_files: bool = True):
    """Delete candidate record completely from database, and optionally delete files."""

    detail = get_candidate_detail(candidate_id)

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM candidate_submissions WHERE candidate_id = ?", (candidate_id,))
    cursor.execute("DELETE FROM candidate_files WHERE candidate_id = ?", (candidate_id,))
    cursor.execute("DELETE FROM candidates WHERE candidate_id = ?", (candidate_id,))

    conn.commit()
    conn.close()

    if delete_files and detail:
        file_info = detail.get("file") or {}

        for path_key in ["stored_file_path", "generated_pdf_path"]:
            file_path_text = file_info.get(path_key)

            if file_path_text:
                file_path = Path(file_path_text)

                try:
                    if file_path.exists():
                        file_path.unlink()
                except Exception:
                    pass