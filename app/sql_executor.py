import logging

import pandas as pd

from app.ai_db_connection import get_ai_database_connection
from app.sql_validator import validate_sql

logger = logging.getLogger(__name__)

MAX_RESULT_ROWS = 500


def execute_sql(sql: str) -> pd.DataFrame:
    """
    Validate and execute SQL using the restricted AI database
    connection. Returns results as a Pandas DataFrame.
    """

    # 1. Validate generated SQL before execution
    validated_sql = validate_sql(sql)

    connection = None

    try:
        # 2. Open restricted database connection
        connection = get_ai_database_connection()

        # 3. Execute only the validated query
        with connection.cursor() as cursor:
            cursor.execute(validated_sql)

            # Ensure the statement returns tabular results
            if cursor.description is None:
                raise RuntimeError(
                    "SQL query did not return tabular results."
                )

            column_names = [
                column.name for column in cursor.description
            ]

            # 4. Fetch at most MAX_RESULT_ROWS
            rows = cursor.fetchmany(MAX_RESULT_ROWS)

            # 5. Convert results into DataFrame
            dataframe = pd.DataFrame(
                rows,
                columns=column_names,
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