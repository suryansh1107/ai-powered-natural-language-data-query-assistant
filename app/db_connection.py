
import os
import logging

import psycopg
from dotenv import load_dotenv
from psycopg import Connection
from psycopg.conninfo import make_conninfo

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)


def get_database_connection() -> Connection:
    """
    Create and return a PostgreSQL connection.

    Credentials are read from environment variables.
    No database password is hardcoded.
    """

    required_variables = [
        "DB_HOST",
        "DB_NAME",
        "DB_USER",
        "DB_PASSWORD",
    ]

    missing = [
        variable
        for variable in required_variables
        if not os.getenv(variable)
    ]

    if missing:
        raise RuntimeError(
            "Missing database configuration: "
            + ", ".join(missing)
        )

    connection_string = make_conninfo(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        connect_timeout=10,
        application_name="AI_Data_Query_Assistant"
    )

    try:
        connection = psycopg.connect(
            connection_string,
            autocommit=True
        )

        logger.info("PostgreSQL connection established.")

        return connection

    except psycopg.Error:
        logger.exception("PostgreSQL connection failed.")
        raise
