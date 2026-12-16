from logger import logger
from pathlib import Path
import pandas as pd

def extract_data(file_path):
    df = pd.read_csv(file_path)
    return df

if __name__ == "__main__":
    project_folder = Path(__file__).resolve().parent.parent
    csv_path = project_folder / "german_jobs.csv"

    df = extract_data(csv_path)

    logger.info("Extraction successful!")
    logger.info("Dataset shape: %s", df.shape)
    logger.info("First few rows:\n%s", df.head())