
import json
import logging

from pglast.parser import parse_sql_json

logger = logging.getLogger(__name__)


# =========================================================
# 1. SECURITY CONFIGURATION
# =========================================================

ALLOWED_TABLES = {
    "customers",
    "products",
    "orders",
    "order_items",
    "payments",
}

ALLOWED_COLUMNS = {
    "customers": {
        "customer_id", "name", "city", "state",
        "segment", "signup_date",
    },
    "products": {
        "product_id", "product_name", "category",
        "subcategory", "price", "unit_cost",
    },
    "orders": {
        "order_id", "customer_id", "order_date",
        "region", "sales_channel", "order_status",
    },
    "order_items": {
        "order_item_id", "order_id", "product_id",
        "quantity", "unit_price", "discount",
    },
    "payments": {
        "payment_id", "order_id", "amount",
        "payment_method", "payment_status",
    },
}

ALLOWED_SCHEMA = "public"
MAX_ROWS = 500

ALLOWED_FUNCTIONS = {
    "sum",
    "count",
    "avg",
    "min",
    "max",
    "round",
    "coalesce",
    "nullif",
    "lower",
    "upper",
    "trim",
    "concat",
    "date_trunc",
    "extract",
}

BLOCKED_NODE_TYPES = {
    "WithClause",
    "SubLink",
    "RangeSubselect",
    "RangeFunction",
    "RangeTableSample",
    "SQLValueFunction",
    "IntoClause",
    "LockingClause",
    "WindowDef",
    "WindowClause",
}


class SQLValidationError(ValueError):
    """Raised when SQL violates validation rules."""


# =========================================================
# 2. AST UTILITIES
# =========================================================

def walk_ast(node):
    """Recursively traverse AST dictionaries and lists."""

    if isinstance(node, dict):
        for key, value in node.items():
            if isinstance(value, (dict, list)):
                yield key, value
                yield from walk_ast(value)

    elif isinstance(node, list):
        for item in node:
            yield from walk_ast(item)


# =========================================================
# 3. BLOCKED STRUCTURE CHECK
# =========================================================

def validate_blocked_structures(ast):
    """Reject unsupported or potentially unsafe AST structures."""

    for node_type, _ in walk_ast(ast):
        if node_type in BLOCKED_NODE_TYPES:
            raise SQLValidationError(
                f"Unsupported SQL structure: {node_type}"
            )


# =========================================================
# 4. TABLE VALIDATION
# =========================================================

def validate_tables(ast):
    """Validate all physical table references."""

    table_count = 0

    for node_type, node in walk_ast(ast):
        if node_type != "RangeVar":
            continue

        table_count += 1

        table_name = node.get("relname")
        schema_name = node.get("schemaname")

        if table_name not in ALLOWED_TABLES:
            raise SQLValidationError(
                f"Unauthorized table: {table_name}"
            )

        if schema_name not in (None, ALLOWED_SCHEMA):
            raise SQLValidationError(
                f"Unauthorized schema: {schema_name}"
            )

    if table_count == 0:
        raise SQLValidationError(
            "Query must reference an approved database table."
        )


# =========================================================
# 5. COLUMN VALIDATION
# =========================================================

def validate_columns(ast):
    """Validate columns and safely support SELECT aliases in ORDER BY."""

    statements = ast.get("stmts", [])

    if len(statements) != 1:
        raise SQLValidationError(
            "Exactly one SQL statement is required."
        )

    select_stmt = (
        statements[0]
        .get("stmt", {})
        .get("SelectStmt", {})
    )

    table_aliases = {}

    # Step 1: Collect approved tables and their aliases.
    for node_type, node in walk_ast(ast):
        if node_type != "RangeVar":
            continue

        table_name = node.get("relname")

        if table_name not in ALLOWED_COLUMNS:
            raise SQLValidationError(
                f"Unauthorized table: {table_name}"
            )

        table_aliases[table_name] = table_name

        alias = node.get("alias")

        if alias:
            alias_name = alias.get("aliasname")

            if alias_name:
                table_aliases[alias_name] = table_name

    # Step 2: Collect aliases declared in SELECT.
    select_aliases = set()

    for target_item in select_stmt.get("targetList") or []:
        target = target_item.get("ResTarget", {})
        alias_name = target.get("name")

        if alias_name:
            select_aliases.add(alias_name.lower())

    # Step 3: Identify column references in ORDER BY.
    order_by_alias_ids = set()

    for sort_item in select_stmt.get("sortClause") or []:
        sort_by = sort_item.get("SortBy", {})
        sort_expression = sort_by.get("node", {})

        for node_type, node in walk_ast(sort_expression):
            if node_type == "ColumnRef":
                order_by_alias_ids.add(id(node))

    # Step 4: Validate all column references.
    for node_type, node in walk_ast(ast):
        if node_type != "ColumnRef":
            continue

        fields = node.get("fields", [])

        if not fields:
            raise SQLValidationError(
                "Invalid column reference."
            )

        if any(
            "A_Star" in field
            for field in fields
            if isinstance(field, dict)
        ):
            raise SQLValidationError(
                "Wildcard column selection is not allowed."
            )

        names = [
            field.get("String", {}).get("sval")
            for field in fields
            if isinstance(field, dict) and "String" in field
        ]

        if not names:
            raise SQLValidationError(
                "Invalid column reference."
            )

        column_name = names[-1].lower()

        # Allow declared SELECT aliases only in ORDER BY.
        if (
            id(node) in order_by_alias_ids
            and len(names) == 1
            and column_name in select_aliases
        ):
            continue

        # Validate qualified references: alias.column
        if len(names) >= 2:
            table_reference = names[-2]
            actual_table = table_aliases.get(table_reference)

            if actual_table is None:
                raise SQLValidationError(
                    f"Unauthorized table reference: {table_reference}"
                )

            allowed_columns = ALLOWED_COLUMNS[actual_table]

        else:
            # Validate unqualified columns against approved tables.
            allowed_columns = set().union(
                *(
                    ALLOWED_COLUMNS[table]
                    for table in set(table_aliases.values())
                )
            )

        if column_name not in allowed_columns:
            raise SQLValidationError(
                f"Unauthorized column: {column_name}"
            )


# =========================================================
# 6. FUNCTION VALIDATION
# =========================================================

def validate_functions(ast):
    """Allow only approved unqualified SQL functions."""

    for node_type, node in walk_ast(ast):
        if node_type != "FuncCall":
            continue

        function_nodes = node.get("funcname", [])

        function_names = [
            item.get("String", {}).get("sval")
            for item in function_nodes
            if isinstance(item, dict)
        ]

        if len(function_names) != 1:
            raise SQLValidationError(
                "Schema-qualified or unidentified functions are forbidden."
            )

        function_name = function_names[0].lower()

        if function_name not in ALLOWED_FUNCTIONS:
            raise SQLValidationError(
                f"Unauthorized function: {function_name}"
            )


# =========================================================
# 7. SELECT STRUCTURE VALIDATION
# =========================================================

def validate_select_structure(ast, select_stmt):
    """Validate SELECT query structure."""

    if select_stmt.get("withClause"):
        raise SQLValidationError(
            "CTEs are not allowed."
        )

    if select_stmt.get("intoClause"):
        raise SQLValidationError(
            "SELECT INTO is not allowed."
        )

    if select_stmt.get("lockingClause"):
        raise SQLValidationError(
            "Locking clauses are not allowed."
        )

    if select_stmt.get("op") != "SETOP_NONE":
        raise SQLValidationError(
            "Set operations are not allowed."
        )

    select_count = sum(
        1
        for node_type, _ in walk_ast(ast)
        if node_type == "SelectStmt"
    )

    if select_count != 1:
        raise SQLValidationError(
            "Nested or multiple SELECT structures are not allowed."
        )


# =========================================================
# 8. LIMIT VALIDATION
# =========================================================

def validate_limit(select_stmt):
    """Require a literal integer LIMIT between 1 and MAX_ROWS."""

    limit_node = select_stmt.get("limitCount")

    if limit_node is None:
        raise SQLValidationError(
            "LIMIT is mandatory."
        )

    limit_value = limit_node.get("A_Const")

    if not limit_value:
        raise SQLValidationError(
            "LIMIT must be a literal integer."
        )

    value_node = limit_value.get("ival")

    if not value_node:
        raise SQLValidationError(
            "LIMIT must be a literal integer."
        )

    limit_number = value_node.get("ival")

    if not isinstance(limit_number, int):
        raise SQLValidationError(
            "Invalid LIMIT."
        )

    if not 1 <= limit_number <= MAX_ROWS:
        raise SQLValidationError(
            f"LIMIT must be between 1 and {MAX_ROWS}."
        )


# =========================================================
# 9. MAIN VALIDATION ENTRY POINT
# =========================================================

def validate_sql(sql: str) -> str:
    """Parse and validate a read-only SELECT query."""

    if not isinstance(sql, str):
        raise SQLValidationError(
            "SQL must be a string."
        )

    sql = sql.strip()

    if not sql:
        raise SQLValidationError(
            "SQL cannot be empty."
        )

    try:
        parsed_json = parse_sql_json(sql)
        ast = json.loads(parsed_json)

    except Exception as exc:
        logger.warning("SQL parsing failed.")

        raise SQLValidationError(
            "Invalid SQL syntax."
        ) from exc

    statements = ast.get("stmts", [])

    if len(statements) != 1:
        raise SQLValidationError(
            "Exactly one SQL statement is required."
        )

    statement = statements[0].get("stmt", {})
    select_stmt = statement.get("SelectStmt")

    if not select_stmt:
        raise SQLValidationError(
            "Only SELECT statements are allowed."
        )

    validate_blocked_structures(ast)
    validate_select_structure(ast, select_stmt)
    validate_limit(select_stmt)
    validate_tables(ast)
    validate_functions(ast)
    validate_columns(ast)

    logger.info("SQL validation passed.")

    return sql
