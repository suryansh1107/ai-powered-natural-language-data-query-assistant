
import logging
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg import Connection
from psycopg.conninfo import make_conninfo


# Resolve project root independently of current working directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load environment variables
load_dotenv(PROJECT_ROOT / ".env")

logger = logging.getLogger(__name__)


def get_ai_database_connection() -> Connection:
    """
    Create a PostgreSQL connection dedicated to AI analytics.

    Security:
    - Uses a separate restricted database account.
    - Enforces read-only transactions by default.
    - Applies a 15-second statement timeout.
    - Does not expose database credentials in logs.
    """

    required_variables = [
        "AI_DB_HOST",
        "AI_DB_PORT",
        "AI_DB_NAME",
        "AI_DB_USER",
        "AI_DB_PASSWORD",
    ]

    missing = [
        variable
        for variable in required_variables
        if not os.getenv(variable)
    ]

    if missing:
        raise RuntimeError(
            "Missing AI database configuration: "
            + ", ".join(missing)
        )

    connection_string = make_conninfo(
        host=os.getenv("AI_DB_HOST"),
        port=os.getenv("AI_DB_PORT", "5432"),
        dbname=os.getenv("AI_DB_NAME"),
        user=os.getenv("AI_DB_USER"),
        password=os.getenv("AI_DB_PASSWORD"),
        connect_timeout=10,
        application_name="AI_Data_Query_Assistant_ReadOnly",
        options=(
            "-c default_transaction_read_only=on "
            "-c statement_timeout=15000"
        ),
    )

    try:
        connection = psycopg.connect(
            connection_string,
            autocommit=False,
        )

        logger.info(
            "AI read-only database connection established."
        )

        return connection

    except psycopg.Error:
        logger.exception(
            "AI database connection failed."
        )
        raise
