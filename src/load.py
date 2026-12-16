
from logger import logger
import pandas as pd
import pyodbc
import os
from pathlib import Path
from dotenv import load_dotenv


# Load environment variables
project_folder = Path(__file__).resolve().parent.parent
load_dotenv(project_folder / ".env")


# STEP 1: Connect to SQL Server

# STEP 1: Connect to SQL Server
def connect_database():

    driver = os.getenv("DB_DRIVER")
    server = os.getenv("DB_SERVER")
    database = os.getenv("DB_NAME")

    trusted_connection = os.getenv(
        "DB_TRUSTED_CONNECTION", "yes"
    ).strip().lower()

    encrypt = os.getenv("DB_ENCRYPT", "yes")

    trust_certificate = os.getenv(
        "DB_TRUST_SERVER_CERTIFICATE", "no"
    )

    # Validate database configuration
    if not all([driver, server, database]):
        raise ValueError(
            "Missing required database environment variables!"
        )

    # Common connection settings
    connection_string = (
        f"DRIVER={{{driver}}};"
        f"SERVER={server};"
        f"DATABASE={database};"
        f"Encrypt={encrypt};"
        f"TrustServerCertificate={trust_certificate};"
    )

    # Windows Authentication
    if trusted_connection == "yes":

        connection_string += "Trusted_Connection=yes;"

        logger.info("Using Windows Authentication")

    # SQL Server Authentication
    elif trusted_connection == "no":

        username = os.getenv("DB_USER")
        password = os.getenv("DB_PASSWORD")

        if not all([username, password]):
            raise ValueError(
                "Missing database username or password!"
            )

        username = username.replace("}", "}}")
        password = password.replace("}", "}}")

        connection_string += (
            "Trusted_Connection=no;"
            f"UID={{{username}}};"
            f"PWD={{{password}}};"
        )

        logger.info("Using SQL Server Authentication")

    else:

        raise ValueError(
            "DB_TRUSTED_CONNECTION must be yes or no!"
        )

    connection = pyodbc.connect(
        connection_string,
        timeout=30
    )

    logger.info("SQL Server connection successful!")

    return connection



# STEP 2: Prepare data for SQL Server
def prepare_data(df):

    prepared_jobs = df.copy()

    # Convert missing values to Python None
    prepared_jobs = (
        prepared_jobs.astype(object)
        .where(pd.notna(prepared_jobs), None)
    )

    # Convert posted_date to Python date
    prepared_jobs["posted_date"] = (
        prepared_jobs["posted_date"].apply(
            lambda x: x.date() if x is not None else None
        )
    )

    # Convert fetched_at to ISO timestamp
    prepared_jobs["fetched_at"] = (
        prepared_jobs["fetched_at"].apply(
            lambda x: x.isoformat() if x is not None else None
        )
    )

    return prepared_jobs


# STEP 3: Load data into SQL Server
def load_data(df, connection):

    columns = [
        "id", "source", "source_url", "license", "provenance",
        "fetched_at", "posted_date", "lang", "title", "employer",
        "region", "nuts_code", "esco_occupation", "esco_skills",
        "is_green", "kldb_2010", "seniority", "salary_range"
    ]

    df = df[columns]

    cursor = connection.cursor()

    upsert_query = """
    MERGE dbo.JobPostings WITH (HOLDLOCK) AS target

    USING (
        SELECT
            ? AS id,
            ? AS source,
            ? AS source_url,
            ? AS license,
            ? AS provenance,
            CONVERT(DATETIMEOFFSET(7), ?, 127) AS fetched_at,
            ? AS posted_date,
            ? AS lang,
            ? AS title,
            ? AS employer,
            ? AS region,
            ? AS nuts_code,
            ? AS esco_occupation,
            ? AS esco_skills,
            ? AS is_green,
            ? AS kldb_2010,
            ? AS seniority,
            ? AS salary_range
    ) AS source

    ON target.id = source.id

    WHEN MATCHED AND (
        source.fetched_at > target.fetched_at
        OR (
            target.fetched_at IS NULL
            AND source.fetched_at IS NOT NULL
        )
    )

    THEN UPDATE SET
        target.source = source.source,
        target.source_url = source.source_url,
        target.license = source.license,
        target.provenance = source.provenance,
        target.fetched_at = source.fetched_at,
        target.posted_date = source.posted_date,
        target.lang = source.lang,
        target.title = source.title,
        target.employer = source.employer,
        target.region = source.region,
        target.nuts_code = source.nuts_code,
        target.esco_occupation = source.esco_occupation,
        target.esco_skills = source.esco_skills,
        target.is_green = source.is_green,
        target.kldb_2010 = source.kldb_2010,
        target.seniority = source.seniority,
        target.salary_range = source.salary_range

    WHEN NOT MATCHED BY TARGET THEN

        INSERT (
            id, source, source_url, license, provenance,
            fetched_at, posted_date, lang, title, employer,
            region, nuts_code, esco_occupation, esco_skills,
            is_green, kldb_2010, seniority, salary_range
        )

        VALUES (
            source.id,
            source.source,
            source.source_url,
            source.license,
            source.provenance,
            source.fetched_at,
            source.posted_date,
            source.lang,
            source.title,
            source.employer,
            source.region,
            source.nuts_code,
            source.esco_occupation,
            source.esco_skills,
            source.is_green,
            source.kldb_2010,
            source.seniority,
            source.salary_range
        )

    OUTPUT $action;
    """

    inserted = 0
    updated = 0
    skipped = 0

    try:

        for row in df.itertuples(index=False, name=None):

            cursor.execute(upsert_query, row)

            result = cursor.fetchone()

            if result is None:
                skipped += 1

            elif result[0] == "INSERT":
                inserted += 1

            elif result[0] == "UPDATE":
                updated += 1

        connection.commit()

        logger.info("Incremental database load completed!")
        logger.info("Inserted records: %d", inserted)
        logger.info("Updated records: %d", updated)
        logger.info("Skipped records: %d", skipped)

    except Exception as e:

        connection.rollback()
        logger.error("Database load failed: %s", e)
        raise

    finally:

        cursor.close()


# STEP 4: Test the complete loading process
if __name__ == "__main__":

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

    project_folder = Path(__file__).resolve().parent.parent
    csv_path = project_folder / "german_jobs.csv"

    # Extract
    df = extract_data(csv_path)

    # Transform
    it_jobs = filter_it_jobs(df)
    cleaned_jobs = clean_job_data(it_jobs)
    german_jobs = filter_german_regions(cleaned_jobs)

    # Validate
    validate_job_ids(german_jobs)
    validate_required_columns(german_jobs)
    validate_blank_values(german_jobs)

    # Prepare
    prepared_jobs = prepare_data(german_jobs)

    # Load
    connection = connect_database()

    try:
        load_data(prepared_jobs, connection)

    finally:
        connection.close()

    logger.info("Load process finished!")