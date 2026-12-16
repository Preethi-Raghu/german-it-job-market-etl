
from pathlib import Path
from time import perf_counter
from logger import logger

from extract import extract_data

from transform import (
    filter_it_jobs,
    clean_job_data,
    filter_german_regions
)

from validate import (
    validate_job_ids,
    validate_required_columns,
    validate_blank_values
)

from load import (
    connect_database,
    prepare_data,
    load_data
)

from warehouse import load_warehouse
from storage import save_parquet, read_parquet


def run_pipeline():

    start_time = perf_counter()
    connection = None

    logger.info("=" * 60)
    logger.info("Starting German IT Job Market ETL pipeline")

    try:

        project_folder = Path(__file__).resolve().parent.parent
        csv_path = project_folder / "german_jobs.csv"

        # STEP 1: Extract
        logger.info("Starting extraction...")
        df = extract_data(csv_path)
        logger.info("Extracted records: %d", len(df))

        # STEP 2: Transform
        logger.info("Starting transformation...")

        it_jobs = filter_it_jobs(df)
        cleaned_jobs = clean_job_data(it_jobs)
        german_jobs = filter_german_regions(cleaned_jobs)

        german_jobs = german_jobs.reset_index(drop=True)

        logger.info("Transformed records: %d", len(german_jobs))

        # STEP 3: Validate
        logger.info("Starting validation...")

        validate_job_ids(german_jobs)
        validate_required_columns(german_jobs)
        validate_blank_values(german_jobs)

        logger.info("Data validation completed successfully!")

        # STEP 4: Save Parquet
        logger.info("Saving processed data...")
        parquet_path = save_parquet(german_jobs)

        # STEP 5: Read Parquet
        logger.info("Reading processed Parquet data...")
        processed_jobs = read_parquet(parquet_path)

        # Verify Parquet integrity
        if not german_jobs.equals(processed_jobs):
            raise ValueError("Parquet data integrity check failed!")

        logger.info("Parquet data integrity check passed!")

        # STEP 6: Prepare data
        logger.info("Preparing data for database load...")
        prepared_jobs = prepare_data(processed_jobs)

        # STEP 7: Load staging table
        logger.info("Starting database load...")
        connection = connect_database()

        load_data(prepared_jobs, connection)

        # STEP 8: Load data warehouse
        logger.info("Starting data warehouse load...")
        load_warehouse(connection)

        logger.info("ETL pipeline completed successfully!")

    except Exception:
        logger.exception("ETL pipeline failed!")
        raise

    finally:

        if connection is not None:
            connection.close()
            logger.info("Database connection closed.")

        execution_time = perf_counter() - start_time

        logger.info(
            "Total execution time: %.2f seconds",
            execution_time
        )

        logger.info("=" * 60)


if __name__ == "__main__":
    run_pipeline()
