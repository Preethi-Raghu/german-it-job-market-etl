import sys
from pathlib import Path

project_folder = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_folder / "src"))

from logger import logger

try:
    raise ValueError("Intentional error for logging test")

except ValueError:
    logger.exception("Error logging test")