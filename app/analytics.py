
"""
Business Analytics Engine
AI-Powered Natural Language Data Query Assistant

Responsibilities:
- PostgreSQL analytics queries
- Dashboard filter options
- Parameterized SQL filters
- Business KPI calculations
- Revenue and customer analytics
"""

from datetime import date
from typing import Any

import logging
import pandas as pd
import psycopg
import streamlit as st

from app.db_connection import get_database_connection


logger = logging.getLogger(__name__)

# Database query timeout
QUERY_TIMEOUT_MS = 15000

# Supported order statuses in the current database
ALLOWED_STATUSES = {
    "Completed",
    "Cancelled",
    "Returned",
}


# ============================================================
# DATABASE QUERY HELPER
# ============================================================

def _configure_connection(conn: psycopg.Connection) -> None:
    """
    Apply session-level safety settings.

    These settings provide defense-in-depth.
    They do not replace database-level read-only permissions.
    """

    conn.execute(
        "SET default_transaction_read_only = on"
    )

    conn.execute(
        f"SET statement_timeout = {QUERY_TIMEOUT_MS}"
    )


def _fetch_dataframe(
    conn: psycopg.Connection,
    query: str,
    params: tuple = (),
) -> pd.DataFrame:
    """
    Execute a parameterized SELECT query.

    Uses an existing connection to avoid opening
    a new PostgreSQL connection for every query.
    """

    with conn.cursor() as cursor:
        cursor.execute(query, params)

        if cursor.description is None:
            raise RuntimeError(
                "Analytics query returned no result set."
            )

        columns = [
            column.name
            for column in cursor.description
        ]

        rows = cursor.fetchall()

    return pd.DataFrame(rows, columns=columns)


# ============================================================
# DASHBOARD FILTER OPTIONS
# ============================================================
@st.cache_data(ttl=600)
def get_filter_options() -> dict[str, Any]:
    """
    Retrieve available dashboard filter values.
    """

    try:
        with get_database_connection() as conn:

            _configure_connection(conn)

            dates = _fetch_dataframe(
                conn,
                """
                SELECT
                    MIN(order_date)::date AS min_date,
                    MAX(order_date)::date AS max_date
                FROM orders;
                """
            )

            regions = _fetch_dataframe(
                conn,
                """
                SELECT DISTINCT region
                FROM orders
                WHERE region IS NOT NULL
                ORDER BY region;
                """
            )["region"].tolist()

            categories = _fetch_dataframe(
                conn,
                """
                SELECT DISTINCT category
                FROM products
                WHERE category IS NOT NULL
                ORDER BY category;
                """
            )["category"].tolist()

            statuses = _fetch_dataframe(
                conn,
                """
                SELECT DISTINCT order_status
                FROM orders
                WHERE order_status IS NOT NULL
                ORDER BY order_status;
                """
            )["order_status"].tolist()

        return {
            "min_date": dates.iloc[0]["min_date"],
            "max_date": dates.iloc[0]["max_date"],
            "regions": regions,
            "categories": categories,
            "statuses": statuses,
        }

    except (psycopg.Error, ValueError, IndexError):
        logger.exception(
            "Unable to retrieve dashboard filter options."
        )
        raise


# ============================================================
# FILTER VALIDATION
# ============================================================

def _normalize_selection(values, field_name: str) -> tuple:
    """
    Normalize multi-select values into unique tuples.
    """

    if values is None:
        return ()

    if isinstance(values, str):
        values = (values,)

    normalized = tuple(dict.fromkeys(values))

    if any(
        not isinstance(value, str) or not value.strip()
        for value in normalized
    ):
        raise ValueError(
            f"Invalid selection for {field_name}."
        )

    return normalized


def build_analytics_query(
    start_date: date,
    end_date: date,
    regions: tuple = (),
    categories: tuple = (),
    statuses: tuple = ("Completed",),
):
    """
    Build validated CTEs and parameterized SQL filters.

    Category filtering is applied at two levels:
    1. Orders containing the selected category.
    2. Individual order items belonging to that category.

    This prevents unrelated product revenue from being
    included in category-filtered analytics.
    """

    if (
        not isinstance(start_date, date)
        or not isinstance(end_date, date)
    ):
        raise ValueError(
            "Valid start and end dates are required."
        )

    if start_date > end_date:
        raise ValueError(
            "Start date cannot be after end date."
        )

    regions = _normalize_selection(
        regions, "regions"
    )

    categories = _normalize_selection(
        categories, "categories"
    )

    statuses = _normalize_selection(
        statuses, "statuses"
    )

    if not statuses:
        raise ValueError(
            "Select at least one order status."
        )

    invalid_statuses = (
        set(statuses) - ALLOWED_STATUSES
    )

    if invalid_statuses:
        raise ValueError(
            "Unsupported order status selected."
        )

    conditions = [
        "o.order_date >= %s",
        "o.order_date < (%s::date + INTERVAL '1 day')",
        "o.order_status = ANY(%s)",
    ]

    params = [
        start_date,
        end_date,
        list(statuses),
    ]

    if regions:
        conditions.append(
            "o.region = ANY(%s)"
        )
        params.append(list(regions))

    category_order_filter = ""
    category_item_filter = ""

    if categories:

        category_order_filter = """
            AND EXISTS (
                SELECT 1
                FROM order_items filter_oi
                JOIN products filter_p
                    ON filter_p.product_id =
                       filter_oi.product_id
                WHERE filter_oi.order_id = o.order_id
                  AND filter_p.category = ANY(%s)
            )
        """

        category_item_filter = """
            WHERE p.category = ANY(%s)
        """

        params.extend([
            list(categories),
            list(categories),
        ])

    where_clause = " AND ".join(conditions)

    query_ctes = f"""
        WITH filtered_orders AS (

            SELECT
                o.order_id,
                o.customer_id,
                o.order_date,
                o.region,
                o.sales_channel,
                o.order_status

            FROM orders o

            WHERE {where_clause}
            {category_order_filter}
        ),

        filtered_items AS (

            SELECT
                fo.order_id,
                fo.customer_id,
                fo.order_date,
                fo.region,
                fo.sales_channel,

                oi.order_item_id,
                oi.product_id,
                oi.quantity,
                oi.unit_price,
                oi.discount,

                p.product_name,
                p.category

            FROM filtered_orders fo

            JOIN order_items oi
                ON oi.order_id = fo.order_id

            JOIN products p
                ON p.product_id = oi.product_id

            {category_item_filter}
        )
    """

    return query_ctes, tuple(params)


# ============================================================
# MAIN BUSINESS ANALYTICS ENGINE
# ============================================================

def get_analytics(
    start_date: date,
    end_date: date,
    regions: tuple = (),
    categories: tuple = (),
    statuses: tuple = ("Completed",),
) -> dict[str, pd.DataFrame]:
    """
    Execute all dashboard analytics using one connection.

    Returns:
        kpis
        monthly
        category
        regional
        segments
        top_products
        payments
        channels
    """

    ctes, params = build_analytics_query(
        start_date=start_date,
        end_date=end_date,
        regions=regions,
        categories=categories,
        statuses=statuses,
    )

    revenue_expression = """
        SUM(
            fi.quantity *
            fi.unit_price *
            (1 - fi.discount)
        )
    """

    try:
        with get_database_connection() as conn:

            _configure_connection(conn)

            # ------------------------------------------------
            # 1. KPI SUMMARY
            # ------------------------------------------------

            kpis = _fetch_dataframe(
                conn,
                ctes + f"""
                SELECT

                    COALESCE(
                        {revenue_expression},
                        0
                    )::numeric AS total_revenue,

                    COUNT(
                        DISTINCT fo.order_id
                    ) AS total_orders,

                    COUNT(
                        DISTINCT fo.customer_id
                    ) AS total_customers,

                    CASE
                        WHEN COUNT(
                            DISTINCT fo.order_id
                        ) > 0

                        THEN COALESCE(
                            {revenue_expression},
                            0
                        ) / COUNT(
                            DISTINCT fo.order_id
                        )

                        ELSE 0
                    END AS average_order_value

                FROM filtered_orders fo

                LEFT JOIN filtered_items fi
                    ON fi.order_id = fo.order_id;
                """,
                params,
            )

            # ------------------------------------------------
            # 2. MONTHLY REVENUE
            # ------------------------------------------------

            monthly = _fetch_dataframe(
                conn,
                ctes + f"""
                SELECT
                    DATE_TRUNC(
                        'month',
                        fi.order_date
                    )::date AS month,

                    {revenue_expression} AS revenue

                FROM filtered_items fi

                GROUP BY 1
                ORDER BY 1;
                """,
                params,
            )

            # ------------------------------------------------
            # 3. CATEGORY REVENUE
            # ------------------------------------------------

            category = _fetch_dataframe(
                conn,
                ctes + f"""
                SELECT
                    fi.category,

                    {revenue_expression} AS revenue

                FROM filtered_items fi

                GROUP BY fi.category
                ORDER BY revenue DESC;
                """,
                params,
            )

            # ------------------------------------------------
            # 4. REGIONAL REVENUE
            # ------------------------------------------------

            regional = _fetch_dataframe(
                conn,
                ctes + f"""
                SELECT
                    fi.region,

                    {revenue_expression} AS revenue

                FROM filtered_items fi

                GROUP BY fi.region
                ORDER BY revenue DESC;
                """,
                params,
            )

            # ------------------------------------------------
            # 5. CUSTOMER SEGMENTS
            # ------------------------------------------------

            segments = _fetch_dataframe(
                conn,
                ctes + f"""
                SELECT
                    c.segment,

                    {revenue_expression} AS revenue,

                    COUNT(
                        DISTINCT fi.customer_id
                    ) AS customers

                FROM filtered_items fi

                JOIN customers c
                    ON c.customer_id = fi.customer_id

                GROUP BY c.segment
                ORDER BY revenue DESC;
                """,
                params,
            )

            # ------------------------------------------------
            # 6. TOP 10 PRODUCTS
            # ------------------------------------------------

            top_products = _fetch_dataframe(
                conn,
                ctes + f"""
                SELECT
                    fi.product_id,
                    fi.product_name,

                    SUM(fi.quantity) AS units_sold,

                    {revenue_expression} AS revenue

                FROM filtered_items fi

                GROUP BY
                    fi.product_id,
                    fi.product_name

                ORDER BY revenue DESC
                LIMIT 10;
                """,
                params,
            )

            # ------------------------------------------------
            # 7. PAYMENT STATUS
            # ------------------------------------------------

            payments = _fetch_dataframe(
                conn,
                ctes + """
                SELECT
                    p.payment_status,

                    COUNT(
                        DISTINCT p.payment_id
                    ) AS payment_count,

                    COALESCE(
                        SUM(p.amount),
                        0
                    ) AS payment_amount

                FROM filtered_orders fo

                JOIN payments p
                    ON p.order_id = fo.order_id

                GROUP BY p.payment_status
                ORDER BY payment_count DESC;
                """,
                params,
            )

            # ------------------------------------------------
            # 8. SALES CHANNEL
            # ------------------------------------------------

            channels = _fetch_dataframe(
                conn,
                ctes + f"""
                SELECT
                    fi.sales_channel,

                    COUNT(
                        DISTINCT fi.order_id
                    ) AS total_orders,

                    {revenue_expression} AS revenue

                FROM filtered_items fi

                GROUP BY fi.sales_channel
                ORDER BY revenue DESC;
                """,
                params,
            )

        return {
            "kpis": kpis,
            "monthly": monthly,
            "category": category,
            "regional": regional,
            "segments": segments,
            "top_products": top_products,
            "payments": payments,
            "channels": channels,
        }

    except psycopg.Error:
        logger.exception(
            "PostgreSQL analytics execution failed."
        )
        raise
