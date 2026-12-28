
import unittest
from unittest.mock import MagicMock, patch

import pandas as pd

from app.sql_executor import execute_sql
from app.sql_validator import SQLValidationError


class TestSQLExecutor(unittest.TestCase):

    @patch("app.sql_executor.get_ai_database_connection")
    @patch("app.sql_executor.validate_sql")
    def test_invalid_sql_rejected_before_connection(
        self, mock_validate, mock_connection
    ):
        mock_validate.side_effect = SQLValidationError("Invalid SQL")

        with self.assertRaises(SQLValidationError):
            execute_sql("INVALID SQL")

        mock_connection.assert_not_called()

    @patch("app.sql_executor.get_ai_database_connection")
    @patch("app.sql_executor.validate_sql")
    def test_successful_execution_returns_dataframe(
        self, mock_validate, mock_connection
    ):
        mock_validate.return_value = "SELECT customer_id FROM customers LIMIT 1"

        connection = MagicMock()
        cursor = MagicMock()
        mock_connection.return_value = connection

        cursor.description = [MagicMock(name="customer_id")]
        cursor.description[0].name = "customer_id"
        cursor.fetchmany.return_value = [(1,)]

        connection.cursor.return_value.__enter__.return_value = cursor

        result = execute_sql("SELECT customer_id FROM customers LIMIT 1")

        self.assertIsInstance(result, pd.DataFrame)
        self.assertEqual(len(result), 1)
        self.assertEqual(result.iloc[0, 0], 1)
        cursor.fetchmany.assert_called_once_with(500)
        connection.commit.assert_called_once()
        connection.close.assert_called_once()

    @patch("app.sql_executor.get_ai_database_connection")
    @patch("app.sql_executor.validate_sql")
    def test_execution_error_rolls_back_and_closes(
        self, mock_validate, mock_connection
    ):
        mock_validate.return_value = "SELECT customer_id FROM customers LIMIT 1"

        connection = MagicMock()
        connection.cursor.return_value.__enter__.side_effect = RuntimeError(
            "Database error"
        )
        mock_connection.return_value = connection

        with self.assertRaises(RuntimeError):
            execute_sql("SELECT customer_id FROM customers LIMIT 1")

        connection.rollback.assert_called_once()
        connection.close.assert_called_once()

    @patch("app.sql_executor.get_ai_database_connection")
    @patch("app.sql_executor.validate_sql")
    def test_query_without_result_description_rejected(
        self, mock_validate, mock_connection
    ):
        mock_validate.return_value = "SELECT customer_id FROM customers LIMIT 1"

        connection = MagicMock()
        cursor = MagicMock()
        cursor.description = None

        connection.cursor.return_value.__enter__.return_value = cursor
        mock_connection.return_value = connection

        with self.assertRaises(RuntimeError):
            execute_sql("SELECT customer_id FROM customers LIMIT 1")

        connection.rollback.assert_called_once()
        connection.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
