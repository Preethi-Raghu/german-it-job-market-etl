
import pandas as pd
import pytest
import pyarrow.parquet as pq
import storage

from storage import save_parquet, read_parquet


# Sample dataset
@pytest.fixture
def sample_jobs():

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
        ]),
        "is_green": [True, False, True],
        "salary": [50000.0, None, 60000.0]
    })


# Redirect storage to a temporary directory
@pytest.fixture
def temporary_storage(tmp_path, monkeypatch):

    fake_src = tmp_path / "src"
    fake_src.mkdir()

    monkeypatch.setattr(
        storage,
        "__file__",
        str(fake_src / "storage.py")
    )

    return tmp_path


# TEST 1: Parquet file creation
def test_save_parquet(sample_jobs, temporary_storage):

    file_path = save_parquet(sample_jobs)

    assert file_path.exists()
    assert file_path.suffix == ".parquet"
    assert file_path.stat().st_size > 0


# TEST 2: Correct output location
def test_parquet_output_path(sample_jobs, temporary_storage):

    file_path = save_parquet(sample_jobs)

    expected_path = (
        temporary_storage
        / "data"
        / "processed"
        / "german_it_jobs.parquet"
    )

    assert file_path == expected_path


# TEST 3: Read Parquet file
def test_read_parquet(sample_jobs, temporary_storage):

    file_path = save_parquet(sample_jobs)

    result = read_parquet(file_path)

    assert isinstance(result, pd.DataFrame)
    assert len(result) == 3


# TEST 4: Data integrity
def test_parquet_data_integrity(
    sample_jobs, temporary_storage
):

    file_path = save_parquet(sample_jobs)

    result = read_parquet(file_path)

    pd.testing.assert_frame_equal(result, sample_jobs)


# TEST 5: Data type preservation
def test_parquet_dtype_preservation(
    sample_jobs, temporary_storage
):

    file_path = save_parquet(sample_jobs)

    result = read_parquet(file_path)

    assert result.dtypes.equals(sample_jobs.dtypes)


# TEST 6: Missing values preservation
def test_parquet_missing_values(
    sample_jobs, temporary_storage
):

    file_path = save_parquet(sample_jobs)

    result = read_parquet(file_path)

    assert pd.isna(result.loc[1, "salary"])


# TEST 7: Missing Parquet file
def test_missing_parquet_file(tmp_path):

    file_path = tmp_path / "missing.parquet"

    with pytest.raises(FileNotFoundError):
        read_parquet(file_path)


# TEST 8: Empty DataFrame
def test_empty_dataframe(sample_jobs, temporary_storage):

    empty_df = sample_jobs.iloc[0:0].copy()

    file_path = save_parquet(empty_df)

    result = read_parquet(file_path)

    pd.testing.assert_frame_equal(result, empty_df)


# TEST 9: Snappy compression
def test_snappy_compression(
    sample_jobs, temporary_storage
):

    file_path = save_parquet(sample_jobs)

    metadata = pq.ParquetFile(file_path).metadata

    for row_group in range(metadata.num_row_groups):

        group = metadata.row_group(row_group)

        for column in range(group.num_columns):

            assert group.column(column).compression == "SNAPPY"


# TEST 10: Original DataFrame remains unchanged
def test_original_dataframe_unchanged(
    sample_jobs, temporary_storage
):

    original = sample_jobs.copy(deep=True)

    save_parquet(sample_jobs)

    pd.testing.assert_frame_equal(sample_jobs, original)


# TEST 11: Repeated Parquet writes
def test_parquet_overwrite(
    sample_jobs, temporary_storage
):

    first_path = save_parquet(sample_jobs)

    updated_jobs = sample_jobs.iloc[:2].copy()

    second_path = save_parquet(updated_jobs)

    result = read_parquet(second_path)

    assert first_path == second_path

    pd.testing.assert_frame_equal(result, updated_jobs)
