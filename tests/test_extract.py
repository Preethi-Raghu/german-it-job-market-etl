
import pytest
import pandas as pd

from extract import extract_data


# TEST 1: Successful CSV extraction
def test_extract_data_success(tmp_path):

    file_path = tmp_path / "sample_jobs.csv"

    sample_data = pd.DataFrame({
        "id": [1, 2, 3],
        "title": [
            "Data Engineer",
            "Data Analyst",
            "Software Developer"
        ],
        "region": ["Berlin", "Hamburg", "Bayern"]
    })

    sample_data.to_csv(file_path, index=False)

    result = extract_data(file_path)

    pd.testing.assert_frame_equal(result, sample_data)


# TEST 2: Missing CSV file
def test_extract_missing_file(tmp_path):

    file_path = tmp_path / "missing.csv"

    with pytest.raises(FileNotFoundError):
        extract_data(file_path)


# TEST 3: Empty CSV file
def test_extract_empty_file(tmp_path):

    file_path = tmp_path / "empty.csv"

    file_path.write_text("", encoding="utf-8")

    with pytest.raises(pd.errors.EmptyDataError):
        extract_data(file_path)


# TEST 4: CSV containing only headers
def test_extract_headers_only(tmp_path):

    file_path = tmp_path / "headers_only.csv"

    file_path.write_text(
        "id,title,region\n",
        encoding="utf-8"
    )

    result = extract_data(file_path)

    assert result.empty
    assert list(result.columns) == [
        "id", "title", "region"
    ]


# TEST 5: CSV containing missing values
def test_extract_missing_values(tmp_path):

    file_path = tmp_path / "missing_values.csv"

    file_path.write_text(
        "id,title,region\n"
        "1,Data Engineer,Berlin\n"
        "2,Data Analyst,\n",
        encoding="utf-8"
    )

    result = extract_data(file_path)

    assert len(result) == 2
    assert pd.isna(result.loc[1, "region"])
