
import logging
import time

import pandas as pd

from app.ai_db_connection import get_ai_database_connection
from app.sql_validator import validate_sql

logger = logging.getLogger(__name__)

MAX_RESULT_ROWS = 500


def execute_sql(sql: str) -> pd.DataFrame:
    """
    Validate and execute SQL using the restricted AI database.
    Records timing for database connection, execution and fetching.
    """

    validated_sql = validate_sql(sql)
    connection = None

    try:
        # 1. Database connection
        start = time.perf_counter()
        connection = get_ai_database_connection()
        print(
            f"[DB PERFORMANCE] Connection: "
            f"{time.perf_counter() - start:.2f}s",
            flush=True
        )

        # 2. SQL execution
        with connection.cursor() as cursor:
            start = time.perf_counter()
            cursor.execute(validated_sql)
            print(
                f"[DB PERFORMANCE] SQL execution: "
                f"{time.perf_counter() - start:.2f}s",
                flush=True
            )

            if cursor.description is None:
                raise RuntimeError(
                    "SQL query did not return tabular results."
                )

            column_names = [
                column.name for column in cursor.description
            ]

            # 3. Fetch and DataFrame conversion
            start = time.perf_counter()
            rows = cursor.fetchmany(MAX_RESULT_ROWS)

            dataframe = pd.DataFrame(
                rows,
                columns=column_names,
            )

            print(
                f"[DB PERFORMANCE] Fetch + DataFrame: "
                f"{time.perf_counter() - start:.2f}s",
                flush=True
            )

        connection.commit()

        logger.info(
            "SQL query executed successfully. Rows returned: %s",
            len(dataframe),
        )

        return dataframe

    except Exception:
        if connection is not None:
            connection.rollback()

        logger.exception("SQL execution failed.")
        raise

    finally:
        if connection is not None:
            connection.close()
