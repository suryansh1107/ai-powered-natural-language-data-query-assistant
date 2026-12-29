
import logging
import time

import pandas as pd

from app.ai_engine import generate_sql
from app.sql_validator import validate_sql
from app.sql_executor import execute_sql

logger = logging.getLogger(__name__)


def answer_business_question(question: str) -> dict:
    """
    Business question -> SQL generation -> validation
    -> execution -> DataFrame results.
    """

    if not isinstance(question, str):
        raise TypeError("Question must be a string.")

    question = question.strip()

    if not question:
        raise ValueError("Question cannot be empty.")

    total_start = time.perf_counter()

    try:
        # Step 1: Gemini SQL generation
        step_start = time.perf_counter()
        generated_sql = generate_sql(question)
        gemini_time = time.perf_counter() - step_start

        print(f"[PERFORMANCE] Gemini: {gemini_time:.2f}s", flush=True)

        # Step 2: SQL validation
        step_start = time.perf_counter()
        validated_sql = validate_sql(generated_sql)
        validation_time = time.perf_counter() - step_start

        print(
            f"[PERFORMANCE] Validation: {validation_time:.2f}s",
            flush=True
        )

        # Step 3: Database execution
        step_start = time.perf_counter()
        dataframe = execute_sql(validated_sql)
        execution_time = time.perf_counter() - step_start

        print(
            f"[PERFORMANCE] Database execution: {execution_time:.2f}s",
            flush=True
        )

        total_time = time.perf_counter() - total_start

        print(
            f"[PERFORMANCE] TOTAL: {total_time:.2f}s",
            flush=True
        )

        return {
            "success": True,
            "question": question,
            "sql": validated_sql,
            "data": dataframe,
            "error": None,
        }

    except Exception:
        total_time = time.perf_counter() - total_start

        print(
            f"[PERFORMANCE] Failed after: {total_time:.2f}s",
            flush=True
        )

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
