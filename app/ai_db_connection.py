
import logging
import os
import socket
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg import Connection
from psycopg.conninfo import make_conninfo


# Resolve project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load environment variables
load_dotenv(PROJECT_ROOT / ".env")

logger = logging.getLogger(__name__)


def get_ai_database_connection() -> Connection:
    """
    Create a secure, read-only PostgreSQL connection.

    - Uses restricted database credentials.
    - Prefers IPv4 to avoid IPv6 network timeouts.
    - Preserves original hostname for SSL verification.
    - Enforces read-only transactions.
    - Applies a 15-second SQL statement timeout.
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

    db_host = os.getenv("AI_DB_HOST")
    db_port = int(os.getenv("AI_DB_PORT", "5432"))

    try:
        # Resolve IPv4 address
        addresses = socket.getaddrinfo(
            db_host,
            db_port,
            family=socket.AF_INET,
            type=socket.SOCK_STREAM,
        )

        if not addresses:
            raise RuntimeError(
                "No IPv4 address found for AI database."
            )

        ipv4_address = addresses[0][4][0]

        # Build PostgreSQL connection string
        connection_string = make_conninfo(
            host=db_host,
            hostaddr=ipv4_address,
            port=db_port,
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

        connection = psycopg.connect(
            connection_string,
            autocommit=False,
        )

        logger.info(
            "AI read-only database connection established."
        )

        return connection

    except (psycopg.Error, OSError):
        logger.exception(
            "AI database connection failed."
        )
        raise
