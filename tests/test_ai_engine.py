
import unittest
from unittest.mock import patch, MagicMock

from app.ai_engine import (
    validate_question,
    get_gemini_client,
    generate_sql,
    MAX_QUESTION_LENGTH,
)


class TestAIEngine(unittest.TestCase):

    def test_valid_question(self):
        question = "Show total customers"
        self.assertEqual(validate_question(question), question)

    def test_question_whitespace_removed(self):
        self.assertEqual(
            validate_question("  Show revenue  "),
            "Show revenue"
        )

    def test_empty_question_rejected(self):
        with self.assertRaises(ValueError):
            validate_question("   ")

    def test_non_string_question_rejected(self):
        with self.assertRaises(TypeError):
            validate_question(123)

    def test_question_length_rejected(self):
        question = "A" * (MAX_QUESTION_LENGTH + 1)

        with self.assertRaises(ValueError):
            validate_question(question)

    @patch("app.ai_engine.os.getenv", return_value=None)
    def test_missing_api_key_rejected(self, mock_env):
        with self.assertRaises(RuntimeError):
            get_gemini_client()

    @patch("app.ai_engine.get_gemini_client")
    def test_successful_sql_generation(self, mock_client):
        client = MagicMock()
        mock_client.return_value = client

        response = MagicMock()
        response.text = "SELECT COUNT(*) FROM customers LIMIT 1"

        client.models.generate_content.return_value = response

        result = generate_sql("Show total customers")

        self.assertEqual(
            result,
            "SELECT COUNT(*) FROM customers LIMIT 1"
        )

        client.models.generate_content.assert_called_once()

    @patch("app.ai_engine.get_gemini_client")
    def test_empty_gemini_response_rejected(self, mock_client):
        client = MagicMock()
        mock_client.return_value = client

        response = MagicMock()
        response.text = ""

        client.models.generate_content.return_value = response

        with self.assertRaises(RuntimeError):
            generate_sql("Show total customers")


if __name__ == "__main__":
    unittest.main()

