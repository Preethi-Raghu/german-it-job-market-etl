import sys
from pathlib import Path
from datetime import timedelta

import pendulum

from airflow.sdk import dag, task

PROJECT_ROOT = Path("/app")
SRC_PATH = PROJECT_ROOT / "src"

sys.path.insert(0, str(SRC_PATH))

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

RAW_PARQUET = PROCESSED_DIR / "airflow_raw.parquet"
TRANSFORMED_PARQUET = PROCESSED_DIR / "airflow_transformed.parquet"
FINAL_PARQUET = PROCESSED_DIR / "german_it_jobs.parquet"


@dag(
    dag_id="german_it_job_market_etl",
    description="End-to-end German IT Job Market ETL pipeline",
    schedule="0 6 * * *",
    start_date=pendulum.datetime(2026, 12, 16, tz="Europe/Berlin"),
    catchup=False,
    max_active_runs=1,
    max_active_tasks=1,
    default_args={
        "owner": "data_engineering",
        "retries": 2,
        "retry_delay": timedelta(minutes=5)
    },
    tags=["etl", "sql-server", "data-engineering"]
)
def german_it_job_market_etl():

    @task
    def extract_data():

        from extract import extract_data as extract

        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

        csv_path = PROJECT_ROOT / "german_jobs.csv"

        df = extract(csv_path)

        if df.empty:
            raise ValueError("Source dataset is empty!")

        df.to_parquet(
            RAW_PARQUET,
            engine="pyarrow",
            compression="snappy",
            index=False
        )

        print(f"Extracted records: {len(df)}")


    @task
    def transform_data():

        from storage import read_parquet

        from transform import (
            filter_it_jobs,
            clean_job_data,
            filter_german_regions
        )

        df = read_parquet(RAW_PARQUET)

        it_jobs = filter_it_jobs(df)
        cleaned_jobs = clean_job_data(it_jobs)
        german_jobs = filter_german_regions(cleaned_jobs)

        german_jobs = german_jobs.reset_index(drop=True)

        german_jobs.to_parquet(
            TRANSFORMED_PARQUET,
            engine="pyarrow",
            compression="snappy",
            index=False
        )

        print(f"Transformed records: {len(german_jobs)}")


    @task
    def validate_data():

        from storage import read_parquet

        from validate import (
            validate_job_ids,
            validate_required_columns,
            validate_blank_values
        )

        df = read_parquet(TRANSFORMED_PARQUET)

        if df.empty:
            raise ValueError("Transformed dataset is empty!")

        validate_job_ids(df)
        validate_required_columns(df)
        validate_blank_values(df)

        print("All data validation checks passed!")


    @task
    def save_parquet():

        from storage import (
            save_parquet as save_processed,
            read_parquet
        )

        df = read_parquet(TRANSFORMED_PARQUET)

        parquet_path = save_processed(df)

        processed_jobs = read_parquet(parquet_path)

        if not df.equals(processed_jobs):
            raise ValueError("Parquet data integrity check failed!")

        print("Parquet data integrity check passed!")


    @task
    def load_staging():

        from storage import read_parquet

        from load import (
            connect_database,
            prepare_data,
            load_data
        )

        df = read_parquet(FINAL_PARQUET)
        prepared_jobs = prepare_data(df)

        connection = connect_database()

        try:
            load_data(prepared_jobs, connection)

        finally:
            connection.close()

        print("Staging table loaded successfully!")


    @task
    def load_warehouse():

        from load import connect_database
        from warehouse import load_warehouse as load_dw

        connection = connect_database()

        try:
            load_dw(connection)

        finally:
            connection.close()

        print("Data warehouse loaded successfully!")


    @task
    def validate_warehouse():

        from load import connect_database

        connection = connect_database()
        cursor = connection.cursor()

        try:

            cursor.execute("""
                SELECT COUNT(*), COUNT(DISTINCT id)
                FROM dbo.JobPostings
            """)

            staging_count, staging_unique = cursor.fetchone()

            cursor.execute("""
                SELECT COUNT(*), COUNT(DISTINCT job_id)
                FROM dw.FactJobPostings
            """)

            fact_count, fact_unique = cursor.fetchone()

            if staging_count != staging_unique:
                raise ValueError("Duplicate staging records detected!")

            if fact_count != fact_unique:
                raise ValueError("Duplicate fact records detected!")

            if staging_count != fact_count:
                raise ValueError("Staging and fact counts do not match!")

            cursor.execute("""
                SELECT COUNT(*)
                FROM dbo.JobPostings s
                LEFT JOIN dw.FactJobPostings f
                    ON s.id = f.job_id
                WHERE f.job_id IS NULL
            """)

            missing_jobs = cursor.fetchone()[0]

            if missing_jobs != 0:
                raise ValueError("Missing warehouse records detected!")

            print(f"Staging records: {staging_count}")
            print(f"Warehouse records: {fact_count}")
            print(f"Missing warehouse records: {missing_jobs}")
            print("Warehouse validation passed!")

        finally:
            cursor.close()
            connection.close()


    (
        extract_data()
        >> transform_data()
        >> validate_data()
        >> save_parquet()
        >> load_staging()
        >> load_warehouse()
        >> validate_warehouse()
    )


german_it_job_market_etl()