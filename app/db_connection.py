
import logging
import socket

import psycopg
from psycopg import Connection
from psycopg.conninfo import make_conninfo

from app.config import get_required_config, get_config

logger = logging.getLogger(__name__)


def get_database_connection() -> Connection:
    """
    Create a PostgreSQL connection using secure configuration.

    Supports local .env and Streamlit Cloud Secrets.
    Uses IPv4 to avoid IPv6 connection delays.
    """

    db_host = get_required_config("DB_HOST")
    db_port = int(get_config("DB_PORT", "5432"))

    try:
        addresses = socket.getaddrinfo(
            db_host,
            db_port,
            family=socket.AF_INET,
            type=socket.SOCK_STREAM,
        )

        if not addresses:
            raise RuntimeError("No IPv4 address found.")

        ipv4_address = addresses[0][4][0]

        connection_string = make_conninfo(
            host=db_host,
            hostaddr=ipv4_address,
            port=db_port,
            dbname=get_required_config("DB_NAME"),
            user=get_required_config("DB_USER"),
            password=get_required_config("DB_PASSWORD"),
            connect_timeout=10,
            application_name="AI_Data_Query_Assistant",
        )

        connection = psycopg.connect(
            connection_string,
            autocommit=True,
        )

        logger.info("PostgreSQL connection established.")
        return connection

    except (psycopg.Error, OSError):
        logger.exception("PostgreSQL connection failed.")
        raise
