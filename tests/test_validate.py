
import pandas as pd
import pytest

from validate import (
    validate_job_ids,
    validate_required_columns,
    validate_blank_values
)


# Sample valid dataset
@pytest.fixture
def valid_jobs():

    return pd.DataFrame({
        "id": ["JOB001", "JOB002", "JOB003"],
        "title": [
            "Data Engineer",
            "Data Analyst",
            "Cloud Engineer"
        ],
        "region": ["Berlin", "Hamburg", "Bayern"],
        "posted_date": pd.to_datetime([
            "2026-01-01",
            "2026-01-02",
            "2026-01-03"
        ])
    })


# TEST 1: Valid job IDs
def test_valid_job_ids(valid_jobs):

    assert validate_job_ids(valid_jobs) is None


# TEST 2: Duplicate job IDs
def test_duplicate_job_ids(valid_jobs):

    valid_jobs.loc[1, "id"] = "JOB001"

    with pytest.raises(ValueError, match="duplicate job IDs"):
        validate_job_ids(valid_jobs)


# TEST 3: Missing job IDs
def test_missing_job_ids(valid_jobs):

    valid_jobs.loc[1, "id"] = None

    with pytest.raises(ValueError, match="missing job IDs"):
        validate_job_ids(valid_jobs)


# TEST 4: Valid required columns
def test_valid_required_columns(valid_jobs):

    assert validate_required_columns(valid_jobs) is None


# TEST 5: Missing required values
@pytest.mark.parametrize(
    "column",
    ["id", "title", "region", "posted_date"]
)
def test_missing_required_values(valid_jobs, column):

    valid_jobs.loc[0, column] = None

    with pytest.raises(ValueError, match="missing required values"):
        validate_required_columns(valid_jobs)


# TEST 6: Missing required column
def test_missing_required_column(valid_jobs):

    invalid_jobs = valid_jobs.drop(columns=["title"])

    with pytest.raises(KeyError):
        validate_required_columns(invalid_jobs)


# TEST 7: Valid text values
def test_valid_text_values(valid_jobs):

    assert validate_blank_values(valid_jobs) is None


# TEST 8: Empty text values
@pytest.mark.parametrize(
    "column",
    ["id", "title", "region"]
)
def test_empty_text_values(valid_jobs, column):

    valid_jobs.loc[0, column] = ""

    with pytest.raises(
        ValueError,
        match=f"blank values in {column}"
    ):
        validate_blank_values(valid_jobs)


# TEST 9: Whitespace-only values
@pytest.mark.parametrize(
    "column",
    ["id", "title", "region"]
)
def test_whitespace_values(valid_jobs, column):

    valid_jobs.loc[0, column] = "   "

    with pytest.raises(
        ValueError,
        match=f"blank values in {column}"
    ):
        validate_blank_values(valid_jobs)


# TEST 10: Complete validation process
def test_complete_validation(valid_jobs):

    validate_job_ids(valid_jobs)
    validate_required_columns(valid_jobs)
    validate_blank_values(valid_jobs)


# TEST 11: Validation does not modify data
def test_validation_preserves_data(valid_jobs):

    original = valid_jobs.copy(deep=True)

    validate_job_ids(valid_jobs)
    validate_required_columns(valid_jobs)
    validate_blank_values(valid_jobs)

    pd.testing.assert_frame_equal(
        valid_jobs,
        original
    )
