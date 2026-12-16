from logger import logger
from pathlib import Path
import pandas as pd

def save_parquet(df):
    project_folder = Path(__file__).resolve().parent.parent

    output_folder = project_folder / "data" / "processed"

    output_folder.mkdir(parents=True, exist_ok=True)

    output_path = output_folder / "german_it_jobs.parquet"

    df.to_parquet(
        output_path,
        engine="pyarrow",
        compression="snappy",
        index=False
    )

    logger.info("Parquet file saved successfully!")
    logger.info("Parquet records: %d", len(df))
    logger.info("Parquet file size: %d bytes", output_path.stat().st_size)

    return output_path


def read_parquet(file_path):

    df = pd.read_parquet(
        file_path,
        engine="pyarrow"
    )

    return df