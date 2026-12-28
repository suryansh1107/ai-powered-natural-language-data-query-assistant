import unittest

from app.sql_validator import validate_sql, SQLValidationError


class TestSQLValidator(unittest.TestCase):

    # -------------------------
    # VALID QUERY TESTS
    # -------------------------

    def test_valid_select(self):
        sql = "SELECT category FROM products LIMIT 5"
        self.assertEqual(validate_sql(sql), sql)

    def test_valid_aggregate_query(self):
        sql = "SELECT category, SUM(price) AS total FROM products GROUP BY category LIMIT 10 "
        self.assertEqual(validate_sql(sql), sql.strip())

    # -------------------------
    # SECURITY REJECTION TESTS
    # -------------------------

    def test_delete_rejected(self):
        sql = "DELETE FROM orders"
        with self.assertRaises(SQLValidationError):
            validate_sql(sql)

    def test_multiple_statements_rejected(self):
        sql = "SELECT category FROM products LIMIT 5; SELECT 1"
        with self.assertRaises(SQLValidationError):
            validate_sql(sql)

    def test_missing_limit_rejected(self):
        sql = "SELECT category FROM products"
        with self.assertRaises(SQLValidationError):
            validate_sql(sql)

    def test_unauthorized_table_rejected(self):
        sql = "SELECT * FROM pg_catalog.pg_tables LIMIT 5"
        with self.assertRaises(SQLValidationError):
            validate_sql(sql)

    def test_select_into_rejected(self):
        sql = "SELECT category INTO new_table FROM products LIMIT 5"
        with self.assertRaises(SQLValidationError):
            validate_sql(sql)

    def test_cte_rejected(self):
        sql = """
        WITH data AS (
            SELECT category FROM products
        )
        SELECT category FROM data LIMIT 5
        """
        with self.assertRaises(SQLValidationError):
            validate_sql(sql)

    def test_nested_select_rejected(self):
        sql = """
        SELECT category FROM products
        WHERE product_id IN (
            SELECT product_id FROM products LIMIT 5
        )
        LIMIT 5
        """
        with self.assertRaises(SQLValidationError):
            validate_sql(sql)

    def test_unsafe_function_rejected(self):
        sql = "SELECT pg_sleep(5) FROM products LIMIT 5"
        with self.assertRaises(SQLValidationError):
            validate_sql(sql)

    def test_oversized_limit_rejected(self):
        sql = "SELECT category FROM products LIMIT 10000"
        with self.assertRaises(SQLValidationError):
            validate_sql(sql)
    def test_union_rejected(self):
        sql = "SELECT category FROM products LIMIT 5 UNION SELECT city FROM customers LIMIT 5"
        with self.assertRaises(SQLValidationError):
            validate_sql(sql)

    def test_schema_qualified_function_rejected(self):
        sql = "SELECT pg_catalog.count(*) FROM products LIMIT 5"
        with self.assertRaises(SQLValidationError):
            validate_sql(sql)

    def test_expression_limit_rejected(self):
        sql = "SELECT category FROM products LIMIT 5 + 5"
        with self.assertRaises(SQLValidationError):
            validate_sql(sql)

    def test_zero_limit_rejected(self):
        sql = "SELECT category FROM products LIMIT 0"
        with self.assertRaises(SQLValidationError):
            validate_sql(sql)

    def test_window_function_rejected(self):
        sql = "SELECT category, ROW_NUMBER() OVER() FROM products LIMIT 5"
        with self.assertRaises(SQLValidationError):
            validate_sql(sql)
    def test_current_user_rejected(self):
        with self.assertRaises(SQLValidationError):
            validate_sql(
            "SELECT current_user FROM customers LIMIT 1"
        )

    def test_tablesample_rejected(self):
        with self.assertRaises(SQLValidationError):
            validate_sql(
            "SELECT customer_id FROM customers "
            "TABLESAMPLE SYSTEM (10) LIMIT 1"
        )
    def test_unauthorized_column_rejected(self):
        with self.assertRaises(SQLValidationError):
            validate_sql(
                "SELECT password FROM customers LIMIT 1"
            )

    def test_valid_qualified_column_allowed(self):
        self.assertEqual(
            validate_sql(
                "SELECT customers.customer_id FROM customers LIMIT 1"
            ),
            "SELECT customers.customer_id FROM customers LIMIT 1"
        )
    def test_valid_join_with_aliases(self):
        sql = (
            "SELECT c.name, o.order_id "
            "FROM customers c "
            "JOIN orders o "
            "ON c.customer_id = o.customer_id "
            "LIMIT 10"
        )
        self.assertEqual(validate_sql(sql), sql)



    def test_wildcard_column_rejected(self):
        with self.assertRaises(SQLValidationError):
            validate_sql(
                "SELECT * FROM customers LIMIT 1"
            )
if __name__ == "__main__":
    unittest.main()
