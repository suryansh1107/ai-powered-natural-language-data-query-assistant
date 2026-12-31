
import logging

import sqlglot
from sqlglot import exp

logger = logging.getLogger(__name__)

MAX_ROWS = 500
ALLOWED_TABLE = "uploaded_data"

class UploadedSQLValidationError(ValueError):
    """Raised when uploaded-data SQL is unsafe."""

def validate_uploaded_sql(sql: str, dataframe_columns) -> str:
    """
    Validate read-only SQLite SQL for an uploaded DataFrame.
    """

    if not isinstance(sql, str) or not sql.strip():
        raise UploadedSQLValidationError("SQL cannot be empty.")

    if len(sql) > 10000:
        raise UploadedSQLValidationError("SQL is too long.")

    try:
        statements = sqlglot.parse(sql, read="sqlite")
    except Exception as exc:
        raise UploadedSQLValidationError(
            "Invalid SQL syntax."
        ) from exc

    if len(statements) != 1 or statements[0] is None:
        raise UploadedSQLValidationError(
            "Exactly one SQL statement is allowed."
        )

    query = statements[0]

    if not isinstance(query, exp.Select):
        raise UploadedSQLValidationError(
            "Only SELECT queries are allowed."
        )

    # Reject CTEs, subqueries, and SELECT INTO.
    if query.args.get("with_"):
        raise UploadedSQLValidationError("CTEs are not allowed.")

    if query.find(exp.Subquery):
        raise UploadedSQLValidationError(
            "Subqueries are not allowed."
        )

    if query.args.get("into"):
        raise UploadedSQLValidationError(
            "SELECT INTO is not allowed."
        )

    # Reject joins and additional table references.
    tables = list(query.find_all(exp.Table))

    if not tables:
        raise UploadedSQLValidationError(
            "Query must reference uploaded_data."
        )

    for table in tables:
        if table.name.lower() != ALLOWED_TABLE:
            raise UploadedSQLValidationError(
                f"Unauthorized table: {table.name}"
            )

        if table.db or table.catalog:
            raise UploadedSQLValidationError(
                "Qualified table references are not allowed."
            )

        # Allow actual dataset columns and SELECT aliases in ORDER BY.
    allowed_columns = {
        str(column).lower()
        for column in dataframe_columns
    }

    select_aliases = {
        expression.alias.lower()
        for expression in query.expressions
        if isinstance(expression, exp.Alias)
        and expression.alias
    }

    for column in query.find_all(exp.Column):

        if column.is_star:
            continue

        if column.table and column.table.lower() != ALLOWED_TABLE:
            raise UploadedSQLValidationError(
                f"Unauthorized table reference: {column.table}"
            )

        column_name = column.name.lower()

        if column_name not in allowed_columns:

            order_clause = column.find_ancestor(exp.Order)

            if (
                column.table
                or order_clause is None
                or column_name not in select_aliases
            ):
                raise UploadedSQLValidationError(
                    f"Unauthorized column: {column.name}"
                )

    # Restrict potentially dangerous or unnecessary functions.
    blocked_nodes = (
        exp.Anonymous,
        exp.Command,
        exp.Pragma,
        exp.LoadData,
    )

    for node_type in blocked_nodes:
        if query.find(node_type):
            raise UploadedSQLValidationError(
                "Unsupported SQL operation."
            )

    # Enforce a literal LIMIT between 1 and 500.
    limit = query.args.get("limit")

    if limit is None or limit.expression is None:
        raise UploadedSQLValidationError(
            "LIMIT is mandatory."
        )

    limit_expression = limit.expression

    if not isinstance(limit_expression, exp.Literal):
        raise UploadedSQLValidationError(
            "LIMIT must be a literal integer."
        )

    if limit_expression.is_string:
        raise UploadedSQLValidationError(
            "LIMIT must be an integer."
        )

    try:
        limit_value = int(limit_expression.this)
    except (TypeError, ValueError) as exc:
        raise UploadedSQLValidationError(
            "Invalid LIMIT."
        ) from exc

    if not 1 <= limit_value <= MAX_ROWS:
        raise UploadedSQLValidationError(
            f"LIMIT must be between 1 and {MAX_ROWS}."
        )

    logger.info("Uploaded-data SQL validation passed.")

    return query.sql(dialect="sqlite")