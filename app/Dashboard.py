import streamlit as st
import pandas as pd
import psycopg
import os
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="AI Data Query Assistant",
    page_icon="📊",
    layout="wide"
)

st.title("AI-Powered Natural Language Data Query Assistant")
st.write("Explore business data using analytics and natural language queries.")

# Database connection
@st.cache_resource
def get_connection():
    return psycopg.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "ai_data_assistant"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD")
    )

try:
    conn = get_connection()

    # KPI Queries
    revenue_query = """
        SELECT COALESCE(SUM(oi.quantity * oi.unit_price * (1 - oi.discount)), 0)
        FROM orders o
        JOIN order_items oi ON o.order_id = oi.order_id
        WHERE o.order_status = 'Completed';
    """

    orders_query = """
        SELECT COUNT(DISTINCT order_id)
        FROM orders
        WHERE order_status = 'Completed';
    """

    customers_query = """
        SELECT COUNT(DISTINCT customer_id)
        FROM customers;
    """

    revenue = pd.read_sql_query(revenue_query, conn).iloc[0, 0]
    total_orders = pd.read_sql_query(orders_query, conn).iloc[0, 0]
    total_customers = pd.read_sql_query(customers_query, conn).iloc[0, 0]

    # KPI Display
    col1, col2, col3 = st.columns(3)

    col1.metric("Total Revenue", f"₹{revenue:,.2f}")
    col2.metric("Completed Orders", f"{total_orders:,}")
    col3.metric("Total Customers", f"{total_customers:,}")

    st.success("PostgreSQL connected successfully!")

except Exception as e:
    st.error(f"Database connection failed: {e}")