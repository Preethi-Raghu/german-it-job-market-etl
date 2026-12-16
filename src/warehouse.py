from logger import logger
from pathlib import Path
import re


def load_warehouse(connection):

    project_folder = Path(__file__).resolve().parent.parent
    sql_path = project_folder / "sql" / "load_warehouse.sql"

    sql_script = sql_path.read_text(encoding="utf-8-sig")

    batches = re.split(
        r"^\s*GO\s*$",
        sql_script,
        flags=re.MULTILINE | re.IGNORECASE
    )

    cursor = connection.cursor()

    try:
        for batch in batches:
            if batch.strip():
                cursor.execute(batch)

                while cursor.nextset():
                    pass

        connection.commit()
        logger.info("Data warehouse loaded successfully!")

    except Exception as e:
        connection.rollback()
        logger.error("Data warehouse loading failed: %s", e)
        raise

    finally:
        cursor.close()