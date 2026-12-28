import logging

import pandas as pd

from app.ai_engine import generate_sql
from app.sql_validator import validate_sql
from app.sql_executor import execute_sql

logger = logging.getLogger(__name__)


def answer_business_question(question: str) -> dict:
    """
    End-to-end pipeline:
    Business question -> SQL generation -> validation
    -> execution -> DataFrame results.
    """

    if not isinstance(question, str):
        raise TypeError("Question must be a string.")

    question = question.strip()

    if not question:
        raise ValueError("Question cannot be empty.")

    try:
        # Step 1: Generate SQL using Gemini
        generated_sql = generate_sql(question)

        # Step 2: Independently validate generated SQL
        validated_sql = validate_sql(generated_sql)

        # Step 3: Execute validated SQL
        dataframe = execute_sql(validated_sql)

        # Step 4: Return structured response
        return {
            "success": True,
            "question": question,
            "sql": validated_sql,
            "data": dataframe,
            "error": None,
        }

    except Exception:
        logger.exception("Business question pipeline failed.")

        return {
            "success": False,
            "question": question,
            "sql": None,
            "data": pd.DataFrame(),
            "error": (
                "Unable to process the question safely. "
                "Please try a different question."
            ),
        }