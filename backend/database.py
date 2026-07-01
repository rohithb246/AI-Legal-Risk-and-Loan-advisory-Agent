import sqlite3
from pathlib import Path
from typing import Dict, Any


DB_PATH = Path(__file__).resolve().parent / "advisory.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS evaluations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            applicant_name TEXT NOT NULL,
            property_id TEXT NOT NULL,
            document_status TEXT NOT NULL,
            legal_level TEXT NOT NULL,
            loan_eligibility TEXT NOT NULL,
            final_result TEXT NOT NULL,
            annual_income REAL NOT NULL,
            loan_required REAL NOT NULL,
            cibil_score INTEGER NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()
    conn.close()


def save_evaluation(row: Dict[str, Any]) -> None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO evaluations (
            applicant_name,
            property_id,
            document_status,
            legal_level,
            loan_eligibility,
            final_result,
            annual_income,
            loan_required,
            cibil_score
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            row["applicant_name"],
            row["property_id"],
            row["document_status"],
            row["legal_level"],
            row["loan_eligibility"],
            row["final_result"],
            row["annual_income"],
            row["loan_required"],
            row["cibil_score"],
        ),
    )
    conn.commit()
    conn.close()
