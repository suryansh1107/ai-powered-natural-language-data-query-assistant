
import pandas as pd
import pytest
from unittest.mock import patch

from app.query_pipeline import answer_business_question


VALID_SQL = "SELECT customer_id FROM customers LIMIT 10"


def test_successful_pipeline():
    expected_df = pd.DataFrame({"customer_id": [1, 2]})

    with patch("app.query_pipeline.generate_sql", return_value=VALID_SQL), \
         patch("app.query_pipeline.validate_sql", return_value=VALID_SQL), \
         patch("app.query_pipeline.execute_sql", return_value=expected_df):

        result = answer_business_question("Show customers")

    assert result["success"] is True
    assert result["question"] == "Show customers"
    assert result["sql"] == VALID_SQL
    assert result["data"].equals(expected_df)
    assert result["error"] is None


def test_question_is_trimmed():
    with patch("app.query_pipeline.generate_sql", return_value=VALID_SQL), \
         patch("app.query_pipeline.validate_sql", return_value=VALID_SQL), \
         patch("app.query_pipeline.execute_sql", return_value=pd.DataFrame()):

        result = answer_business_question("  Show customers  ")

    assert result["question"] == "Show customers"


def test_non_string_question_rejected():
    with pytest.raises(TypeError):
        answer_business_question(123)


def test_empty_question_rejected():
    with pytest.raises(ValueError):
        answer_business_question("   ")


def test_generation_error_handled():
    with patch(
        "app.query_pipeline.generate_sql",
        side_effect=RuntimeError("Gemini error")
    ):
        result = answer_business_question("Show customers")

    assert result["success"] is False
    assert result["sql"] is None
    assert result["data"].empty
    assert result["error"] is not None


def test_validation_error_handled():
    with patch("app.query_pipeline.generate_sql", return_value=VALID_SQL), \
         patch(
             "app.query_pipeline.validate_sql",
             side_effect=ValueError("Unsafe SQL")
         ):

        result = answer_business_question("Show customers")

    assert result["success"] is False
    assert result["sql"] is None
    assert result["data"].empty


def test_execution_error_handled():
    with patch("app.query_pipeline.generate_sql", return_value=VALID_SQL), \
         patch("app.query_pipeline.validate_sql", return_value=VALID_SQL), \
         patch(
             "app.query_pipeline.execute_sql",
             side_effect=RuntimeError("Database error")
         ):

        result = answer_business_question("Show customers")

    assert result["success"] is False
    assert result["sql"] is None
    assert result["data"].empty


def test_pipeline_calls_steps_in_order():
    with patch(
        "app.query_pipeline.generate_sql",
        return_value=VALID_SQL
    ) as generate, patch(
        "app.query_pipeline.validate_sql",
        return_value=VALID_SQL
    ) as validate, patch(
        "app.query_pipeline.execute_sql",
        return_value=pd.DataFrame()
    ) as execute:

        answer_business_question("Show customers")

    generate.assert_called_once_with("Show customers")
    validate.assert_called_once_with(VALID_SQL)
    execute.assert_called_once_with(VALID_SQL)
