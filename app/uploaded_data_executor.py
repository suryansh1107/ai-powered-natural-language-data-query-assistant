
import logging
import sqlite3
import time

import pandas as pd

from app.uploaded_data_validator import validate_uploaded_sql

logger = logging.getLogger(__name__)

MAX_RESULT_ROWS = 500
MAX_UPLOAD_ROWS = 100_000
MAX_UPLOAD_COLUMNS = 200
MAX_QUERY_SECONDS = 5


def execute_uploaded_sql(
    sql: str,
    dataframe: pd.DataFrame
) -> pd.DataFrame:

    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")

    if dataframe.empty:
        raise ValueError("Uploaded dataset is empty.")

    if len(dataframe) > MAX_UPLOAD_ROWS:
        raise ValueError("Maximum upload limit is 100,000 rows.")

    if len(dataframe.columns) > MAX_UPLOAD_COLUMNS:
        raise ValueError("Maximum upload limit is 200 columns.")

    if dataframe.columns.duplicated().any():
        raise ValueError("Duplicate column names are not supported.")

    validated_sql = validate_uploaded_sql(sql, dataframe.columns)

    connection = None

    try:
        connection = sqlite3.connect(":memory:")

        connection.execute("PRAGMA trusted_schema = OFF")

        # Load data before enabling read-only mode.
        dataframe.to_sql(
            name="uploaded_data",
            con=connection,
            index=False,
            if_exists="replace",
            chunksize=1000
        )

        # Prevent writes after loading the dataset.
        connection.execute("PRAGMA query_only = ON")

        start = time.perf_counter()

        connection.set_progress_handler(
            lambda: int(
                time.perf_counter() - start > MAX_QUERY_SECONDS
            ),
            1000
        )

        result = pd.read_sql_query(
            validated_sql,
            connection
        )

        logger.info(
            "Uploaded-data query completed. Rows: %s",
            len(result)
        )

        return result.head(MAX_RESULT_ROWS)

    except sqlite3.Error as exc:
        logger.exception("Uploaded-data SQL execution failed.")

        raise RuntimeError(
            "Unable to execute query on uploaded data."
        ) from exc

    finally:
        if connection is not None:
            connection.close()
