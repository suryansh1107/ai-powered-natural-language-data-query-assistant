
import os
import logging
import socket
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


def get_database_connection() -> Connection:
    """
    Create and return a PostgreSQL connection.

    Security:
    - Credentials are read from environment variables.
    - No database password is hardcoded.
    - Uses IPv4 address to avoid IPv6 connection delays.
    - Preserves the original hostname for SSL verification.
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

    db_host = os.getenv("DB_HOST")
    db_port = int(os.getenv("DB_PORT", "5432"))

    try:
        # Resolve IPv4 address
        ipv4_addresses = socket.getaddrinfo(
            db_host,
            db_port,
            family=socket.AF_INET,
            type=socket.SOCK_STREAM,
        )

        if not ipv4_addresses:
            raise RuntimeError(
                "No IPv4 address found for database host."
            )

        ipv4_address = ipv4_addresses[0][4][0]

        # Build connection string
        connection_string = make_conninfo(
            host=db_host,
            hostaddr=ipv4_address,
            port=db_port,
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            connect_timeout=10,
            application_name="AI_Data_Query_Assistant",
        )

        connection = psycopg.connect(
            connection_string,
            autocommit=True,
        )

        logger.info(
            "PostgreSQL connection established."
        )

        return connection

    except (psycopg.Error, OSError):
        logger.exception(
            "PostgreSQL connection failed."
        )
        raise
