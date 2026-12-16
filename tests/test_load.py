
import pandas as pd
import pytest

from datetime import date
from unittest.mock import MagicMock

from load import prepare_data, load_data


@pytest.fixture
def sample_jobs():

    return pd.DataFrame({
        "id": ["JOB001"],
        "source": ["test"],
        "source_url": ["https://example.com"],
        "license": ["test"],
        "provenance": ["test"],
        "fetched_at": pd.to_datetime(
            ["2026-06-06T10:00:00Z"], utc=True
        ),
        "posted_date": pd.to_datetime(["2026-06-01"]),
        "lang": ["de"],
        "title": ["Data Engineer"],
        "employer": ["Test Company"],
        "region": ["Berlin"],
        "nuts_code": ["DE300"],
        "esco_occupation": ["Data Engineer"],
        "esco_skills": ["Python, SQL"],
        "is_green": [False],
        "kldb_2010": ["43101"],
        "seniority": ["junior"],
        "salary_range": [None]
    })


@pytest.fixture
def mock_database():

    connection = MagicMock()
    cursor = connection.cursor.return_value

    return connection, cursor


# TEST 1: Data preparation
def test_prepare_data(sample_jobs):

    result = prepare_data(sample_jobs)

    assert len(result) == 1
    assert result.loc[0, "id"] == "JOB001"


# TEST 2: Missing values
def test_prepare_missing_values(sample_jobs):

    result = prepare_data(sample_jobs)

    assert result.loc[0, "salary_range"] is None


# TEST 3: Posted date conversion
def test_posted_date_conversion(sample_jobs):

    result = prepare_data(sample_jobs)

    assert result.loc[0, "posted_date"] == date(
        2026, 6, 1
    )


# TEST 4: Timestamp conversion
def test_fetched_at_conversion(sample_jobs):

    result = prepare_data(sample_jobs)

    assert result.loc[0, "fetched_at"] == (
        "2026-06-06T10:00:00+00:00"
    )


# TEST 5: Original data preservation
def test_original_data_unchanged(sample_jobs):

    original = sample_jobs.copy(deep=True)

    prepare_data(sample_jobs)

    pd.testing.assert_frame_equal(
        sample_jobs, original
    )


# TEST 6: Insert operation
def test_insert_operation(sample_jobs, mock_database):

    connection, cursor = mock_database

    cursor.fetchone.return_value = ("INSERT",)

    prepared = prepare_data(sample_jobs)

    load_data(prepared, connection)

    cursor.execute.assert_called_once()
    connection.commit.assert_called_once()
    connection.rollback.assert_not_called()
    cursor.close.assert_called_once()


# TEST 7: Update operation
def test_update_operation(sample_jobs, mock_database):

    connection, cursor = mock_database

    cursor.fetchone.return_value = ("UPDATE",)

    prepared = prepare_data(sample_jobs)

    load_data(prepared, connection)

    cursor.execute.assert_called_once()
    connection.commit.assert_called_once()
    connection.rollback.assert_not_called()


# TEST 8: Skip unchanged records
def test_skip_operation(sample_jobs, mock_database):

    connection, cursor = mock_database

    cursor.fetchone.return_value = None

    prepared = prepare_data(sample_jobs)

    load_data(prepared, connection)

    cursor.execute.assert_called_once()
    connection.commit.assert_called_once()
    connection.rollback.assert_not_called()


# TEST 9: Rollback on database failure
def test_database_rollback(sample_jobs, mock_database):

    connection, cursor = mock_database

    cursor.execute.side_effect = RuntimeError(
        "Simulated database failure"
    )

    prepared = prepare_data(sample_jobs)

    with pytest.raises(
        RuntimeError,
        match="Simulated database failure"
    ):
        load_data(prepared, connection)

    connection.rollback.assert_called_once()
    connection.commit.assert_not_called()
    cursor.close.assert_called_once()


# TEST 10: Empty dataset loading
def test_empty_dataset(sample_jobs, mock_database):

    connection, cursor = mock_database

    empty_jobs = sample_jobs.iloc[0:0].copy()

    prepared = prepare_data(empty_jobs)

    load_data(prepared, connection)

    cursor.execute.assert_not_called()
    connection.commit.assert_called_once()
    cursor.close.assert_called_once()
