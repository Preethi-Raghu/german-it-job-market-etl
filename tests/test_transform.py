
import pandas as pd
import pytest

from transform import (
    filter_it_jobs,
    clean_job_data,
    filter_german_regions
)


# Sample dataset
@pytest.fixture
def sample_jobs():

    return pd.DataFrame({
        "id": [1, 2, 3, 4, 5, 6, 7],

        "title": [
            " Data Engineer ",
            "DATA ANALYST",
            "Softwareentwickler",
            "Sales Manager",
            "DevOps Engineer",
            None,
            "Cloud Engineer"
        ],

        "region": [
            " Berlin ",
            "Hamburg",
            "Bayern",
            "Berlin",
            "London",
            "Hessen",
            None
        ],

        "description_derived": ["Description"] * 7,

        "posted_date": [
            "2026-01-01",
            "2026-01-02",
            "invalid",
            "2026-01-04",
            "2026-01-05",
            "2026-01-06",
            "2026-01-07"
        ],

        "fetched_at": ["2026-06-06T10:00:00Z"] * 7,

        "seniority": [
            " Junior ",
            "SENIOR",
            " Entry ",
            "mid",
            " Lead ",
            "unknown",
            "junior"
        ],

        "kldb_2010": [
            43101.0,
            43201.0,
            None,
            43301.0,
            43401.0,
            43501.0,
            43601.0
        ]
    })


# TEST 1: Filter IT jobs
def test_filter_it_jobs(sample_jobs):

    result = filter_it_jobs(sample_jobs)

    assert len(result) == 5
    assert result["id"].tolist() == [1, 2, 3, 5, 7]


# TEST 2: Case-insensitive filtering
def test_case_insensitive_filtering():

    df = pd.DataFrame({
        "title": [
            "DATA ENGINEER",
            "data engineer",
            "Data Engineer"
        ]
    })

    result = filter_it_jobs(df)

    assert len(result) == 3


# TEST 3: Missing job titles
def test_missing_job_titles():

    df = pd.DataFrame({
        "title": ["Data Engineer", None]
    })

    result = filter_it_jobs(df)

    assert len(result) == 1


# TEST 4: Remove unnecessary column
def test_remove_description_column(sample_jobs):

    result = clean_job_data(sample_jobs)

    assert "description_derived" not in result.columns


# TEST 5: Handle missing regions
def test_missing_regions(sample_jobs):

    result = clean_job_data(sample_jobs)

    assert result.loc[6, "region"] == "unknown"


# TEST 6: Clean text values
def test_clean_text_columns(sample_jobs):

    result = clean_job_data(sample_jobs)

    assert result.loc[0, "title"] == "Data Engineer"
    assert result.loc[0, "region"] == "Berlin"
    assert result.loc[0, "seniority"] == "junior"
    assert result.loc[1, "seniority"] == "senior"


# TEST 7: Convert date columns
def test_date_conversion(sample_jobs):

    result = clean_job_data(sample_jobs)

    assert pd.api.types.is_datetime64_any_dtype(
        result["posted_date"]
    )

    assert str(result["fetched_at"].dt.tz) == "UTC"


# TEST 8: Handle invalid dates
def test_invalid_dates(sample_jobs):

    result = clean_job_data(sample_jobs)

    assert pd.isna(result.loc[2, "posted_date"])


# TEST 9: Filter German regions
def test_filter_german_regions(sample_jobs):

    cleaned = clean_job_data(sample_jobs)

    result = filter_german_regions(cleaned)

    assert len(result) == 5
    assert "London" not in result["region"].values
    assert "unknown" not in result["region"].values


# TEST 10: Convert KLDB codes
def test_kldb_conversion(sample_jobs):

    cleaned = clean_job_data(sample_jobs)

    result = filter_german_regions(cleaned)

    assert str(result["kldb_2010"].dtype) == "string"
    assert result.loc[0, "kldb_2010"] == "43101"
    assert pd.isna(result.loc[2, "kldb_2010"])


# TEST 11: Complete transformation process
def test_complete_transformation(sample_jobs):

    it_jobs = filter_it_jobs(sample_jobs)

    cleaned_jobs = clean_job_data(it_jobs)

    german_jobs = filter_german_regions(cleaned_jobs)

    assert len(german_jobs) == 3
    assert german_jobs["id"].tolist() == [1, 2, 3]


# TEST 12: Original dataset remains unchanged
def test_original_data_unchanged(sample_jobs):

    original = sample_jobs.copy(deep=True)

    it_jobs = filter_it_jobs(sample_jobs)

    cleaned_jobs = clean_job_data(it_jobs)

    filter_german_regions(cleaned_jobs)

    pd.testing.assert_frame_equal(
        sample_jobs,
        original
    )
