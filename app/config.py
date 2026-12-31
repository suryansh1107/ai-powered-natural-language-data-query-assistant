
import os
import logging

from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load local .env (Cloud environment variables take priority)
load_dotenv(PROJECT_ROOT / ".env")

logger = logging.getLogger(__name__)


def get_config(key: str, default: str | None = None) -> str | None:
    """
    Read configuration from environment variables or Streamlit Secrets.

    Environment variables have priority.
    Streamlit Secrets are used as a cloud fallback.
    """

    value = os.getenv(key)

    if value:
        return value

    try:
        import streamlit as st

        value = st.secrets.get(key, default)

        if value is not None:
            return str(value)

    except Exception:
        # Streamlit Secrets may not exist in local environments.
        pass

    return default


def get_required_config(key: str) -> str:
    """Return a required configuration value or raise an error."""

    value = get_config(key)

    if not value:
        raise RuntimeError(
            f"Missing required configuration: {key}"
        )

    return value
