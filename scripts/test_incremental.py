import sys
from pathlib import Path
from uuid import uuid4

import pandas as pd

project_folder = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_folder / "src"))

from load import connect_database, load_data
from warehouse import load_warehouse


def test_incremental():

    connection = connect_database()
    cursor = connection.cursor()

    test_id = f"TEST_{uuid4().hex}"

    test_job = {
        "id": test_id,
        "source": "test",
        "source_url": None,
        "license": None,
        "provenance": "incremental_test",
        "fetched_at": "2026-12-15T10:00:00+00:00",
        "posted_date": pd.Timestamp("2026-06-01").date(),
        "lang": "en",
        "title": "Junior Data Engineer",
        "employer": "Test Company",
        "region": "Berlin",
        "nuts_code": "DE3",
        "esco_occupation": None,
        "esco_skills": None,
        "is_green": False,
        "kldb_2010": None,
        "seniority": "junior",
        "salary_range": None
    }

    df = pd.DataFrame([test_job])

    try:

        # TEST 1: Insert new record
        print("\nTEST 1: New record insertion")

        load_data(df, connection)

        cursor.execute(
            "SELECT COUNT(*) FROM dbo.JobPostings WHERE id = ?",
            test_id
        )

        assert cursor.fetchone()[0] == 1

        print("TEST 1 PASSED!")

        # TEST 2: Update existing record
        print("\nTEST 2: Newer record update")

        df.loc[0, "title"] = "Senior Data Engineer"
        df.loc[0, "seniority"] = "senior"
        df.loc[0, "fetched_at"] = "2026-12-15T12:00:00+00:00"

        load_data(df, connection)

        cursor.execute(
            "SELECT title FROM dbo.JobPostings WHERE id = ?",
            test_id
        )

        assert cursor.fetchone()[0] == "Senior Data Engineer"

        print("TEST 2 PASSED!")

        # TEST 3: Reject older record
        print("\nTEST 3: Older record rejection")

        df.loc[0, "title"] = "Junior Data Engineer"
        df.loc[0, "fetched_at"] = "2026-12-15T09:00:00+00:00"

        load_data(df, connection)

        cursor.execute(
            "SELECT title FROM dbo.JobPostings WHERE id = ?",
            test_id
        )

        assert cursor.fetchone()[0] == "Senior Data Engineer"

        print("TEST 3 PASSED!")

        # TEST 4: Warehouse synchronization
        print("\nTEST 4: Warehouse synchronization")

        load_warehouse(connection)

        cursor.execute("""
            SELECT j.job_title, j.seniority
            FROM dw.FactJobPostings AS f
            JOIN dw.DimJob AS j
                ON f.job_key = j.job_key
            WHERE f.job_id = ?
        """, test_id)

        result = cursor.fetchone()

        assert result is not None
        assert result[0] == "Senior Data Engineer"
        assert result[1] == "senior"

        print("TEST 4 PASSED!")

        print("\nALL INCREMENTAL TESTS PASSED!")

    finally:

        connection.rollback()

        # Remove synthetic test records
        cursor.execute(
            "DELETE FROM dw.FactJobPostings WHERE job_id = ?",
            test_id
        )

        cursor.execute(
            "DELETE FROM dbo.JobPostings WHERE id = ?",
            test_id
        )

        connection.commit()

        cursor.close()
        connection.close()

        print("Test job records cleaned up!")


if __name__ == "__main__":
    test_incremental()