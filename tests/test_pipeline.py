
import sqlite3
import subprocess
import sys
import re
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = PROJECT_ROOT / "warehouse" / "crm_warehouse.db"


# TEST 1: Data cleaning validation
def test_cleaning_logic():

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        # Check that every accepted lead has a valid email.
        emails = connection.execute(
            "SELECT email_clean FROM leads"
        ).fetchall()

        email_pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

        for (email,) in emails:
            assert email is not None
            assert re.match(email_pattern, email), (
                f"Invalid cleaned email: {email}"
            )

        # Check that every rejected record has a reason.
        missing_reasons = connection.execute(
            """
            SELECT COUNT(*)
            FROM rejects
            WHERE reason IS NULL OR TRIM(reason) = ''
            """
        ).fetchone()[0]

        assert missing_reasons == 0

        # Check that child records reference existing leads.
        for table in ["activities", "opportunities", "orders", "tickets"]:

            orphan_count = connection.execute(
                f"""
                SELECT COUNT(*)
                FROM {table} child
                LEFT JOIN leads parent
                    ON child.lead_id = parent.lead_id
                WHERE parent.lead_id IS NULL
                """
            ).fetchone()[0]

            assert orphan_count == 0, (
                f"Orphan records found in {table}"
            )

    finally:
        connection.close()


# TEST 2: High-severity ticket routing
def test_high_severity_ticket_routing():

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        incorrect_routes = connection.execute(
            """
            SELECT COUNT(DISTINCT t.lead_id)
            FROM tickets t
            JOIN lead_lifecycle ll
                ON t.lead_id = ll.lead_id
            WHERE LOWER(t.severity_clean) = 'high'
              AND LOWER(t.status_clean)
                  IN ('open', 'pending', 'escalated')
              AND (
                  ll.lifecycle_stage != 'At Risk'
                  OR ll.assigned_team != 'Service'
              )
            """
        ).fetchone()[0]

        assert incorrect_routes == 0

    finally:
        connection.close()


# TEST 3: Pipeline idempotency
def test_pipeline_is_idempotent():

    # First pipeline execution
    first_run = subprocess.run(
        [sys.executable, "run.py"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True
    )

    assert first_run.returncode == 0, first_run.stderr

    connection = sqlite3.connect(DATABASE_PATH)

    first_count = connection.execute(
        "SELECT COUNT(*) FROM lead_lifecycle"
    ).fetchone()[0]

    first_unique = connection.execute(
        "SELECT COUNT(DISTINCT lead_id) FROM lead_lifecycle"
    ).fetchone()[0]

    connection.close()

    # Second pipeline execution
    second_run = subprocess.run(
        [sys.executable, "run.py"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True
    )

    assert second_run.returncode == 0, second_run.stderr

    connection = sqlite3.connect(DATABASE_PATH)

    second_count = connection.execute(
        "SELECT COUNT(*) FROM lead_lifecycle"
    ).fetchone()[0]

    second_unique = connection.execute(
        "SELECT COUNT(DISTINCT lead_id) FROM lead_lifecycle"
    ).fetchone()[0]

    connection.close()

    # Verify that both executions produce identical results.
    assert first_count == second_count

    # Verify that every lead has exactly one lifecycle record.
    assert first_count == first_unique
    assert second_count == second_unique
