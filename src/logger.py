import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler


def setup_logger():

    project_folder = Path(__file__).resolve().parent.parent

    log_folder = project_folder / "logs"
    log_folder.mkdir(parents=True, exist_ok=True)

    log_file = log_folder / "pipeline.log"

    logger = logging.getLogger("job_market_etl")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # File handler
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8"
    )

    file_handler.setFormatter(formatter)

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


logger = setup_logger()