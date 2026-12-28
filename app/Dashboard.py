
import streamlit as st
import plotly.express as px
import pandas as pd

from app.analytics import get_filter_options, get_analytics

from app.query_pipeline import answer_business_question


# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="AI Data Query Assistant",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("AI-Powered Natural Language Data Query Assistant")

st.caption(
    "Explore business performance using interactive analytics "
    "and natural language queries."
)

# ==================================================
# 2. HELPER FUNCTIONS
# ==================================================

def format_currency(value):
    try:
        return f"₹{float(value):,.2f}"
    except (ValueError, TypeError):
        return "₹0.00"


def get_column(df, candidates):
    if df.empty:
        return None

    normalized = {
        str(column).lower().replace(" ", "_"): column
        for column in df.columns
    }

    for candidate in candidates:
        if candidate in normalized:
            return normalized[candidate]

    return None


def get_chart_columns(df, x_candidates, y_candidates):

    x_col = get_column(df, x_candidates)
    y_col = get_column(df, y_candidates)

    if x_col is None:
        non_numeric = [
            col for col in df.columns
            if not pd.api.types.is_numeric_dtype(df[col])
        ]

        if non_numeric:
            x_col = non_numeric[0]

    if y_col is None:
        numeric = list(
            df.select_dtypes(include="number").columns
        )

        if numeric:
            y_col = numeric[0]

    return x_col, y_col


# ==================================================
# 3. CHART FUNCTION
# ==================================================

def render_bar_chart(
    df,
    title,
    x_candidates,
    y_candidates,
    horizontal=False
):

    st.subheader(title)

    if df.empty:
        st.info("No data available for this selection.")
        return

    x_col, y_col = get_chart_columns(
        df,
        x_candidates,
        y_candidates
    )

    if x_col is None or y_col is None:
        st.warning("Required chart columns were not found.")
        return

    if horizontal:

        fig = px.bar(
            df,
            x=y_col,
            y=x_col,
            orientation="h",
            title=title,
            text_auto=".2s"
        )

    else:

        fig = px.bar(
            df,
            x=x_col,
            y=y_col,
            title=title,
            text_auto=".2s"
        )

    fig.update_layout(
        template="plotly_dark",
        height=420,
        margin=dict(
            l=20,
            r=20,
            t=60,
            b=20
        ),
        xaxis_title=x_col.replace("_", " ").title(),
        yaxis_title=y_col.replace("_", " ").title()
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# ==================================================
# 4. HTML DATA TABLE FUNCTION
# ==================================================

def render_data_table(df, title):

    with st.expander(f"View {title} Data"):

        if df.empty:
            st.info("No records available.")
            return

        table_html = df.to_html(
            index=False,
            escape=True,
            border=0,
            classes="analytics-table",
            float_format=lambda x: f"{x:,.2f}"
        )

        html_content = f"""
        <style>
            .analytics-table {{
                width: 100%;
                border-collapse: collapse;
                font-size: 14px;
                color: #f5f5f5;
            }}

            .analytics-table th {{
                background-color: #262730;
                color: white;
                padding: 12px;
                text-align: left;
                border-bottom: 2px solid #555;
            }}

            .analytics-table td {{
                padding: 12px;
                border-bottom: 1px solid #444;
            }}

            .analytics-table tr:hover {{
                background-color: #292d38;
            }}
        </style>

        {table_html}
        """

        st.html(html_content)

# ==================================================
# NATURAL LANGUAGE QUERY SECTION
# ==================================================

st.divider()

st.subheader("Ask Your Business Data")

st.caption(
    "Ask business questions in plain English "
    "and get answers directly from your database."
)

business_question = st.text_area(
    "Enter your business question",
    placeholder="Example: Which 5 product categories generated the highest revenue?",
    height=100,
    max_chars=1000,
    key="business_question"
)

run_query = st.button(
    "Generate Answer",
    type="primary"
)

if run_query:

    if not business_question.strip():

        st.warning("Please enter a business question.")

    else:

        with st.spinner("AI is analyzing your question..."):

            result = answer_business_question(
                business_question.strip()
            )

        if result["success"]:

            st.success("Query executed successfully.")

            st.subheader("Answer")

            render_data_table(
    result["data"],
    "AI Query Results"
)

            with st.expander("View Generated SQL"):

                st.code(
                    result["sql"],
                    language="sql"
                )

        else:

            st.error(result["error"])

st.divider()

# ==================================================
# 5. LOAD FILTER OPTIONS
# ==================================================

try:

    filter_options = get_filter_options()

except Exception as error:

    st.error("Unable to load database filter options.")
    st.exception(error)
    st.stop()


# ==================================================
# 6. SIDEBAR FILTERS
# ==================================================

st.sidebar.title("Analytics Filters")

min_date = filter_options["min_date"]
max_date = filter_options["max_date"]

selected_dates = st.sidebar.date_input(
    "Select Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

if not isinstance(selected_dates, (tuple, list)) or len(selected_dates) != 2:

    st.warning("Please select both start and end dates.")
    st.stop()

start_date, end_date = selected_dates

if start_date > end_date:

    st.error("Start date cannot be after end date.")
    st.stop()


selected_regions = st.sidebar.multiselect(
    "Select Regions",
    options=filter_options["regions"],
    default=[]
)


selected_categories = st.sidebar.multiselect(
    "Select Categories",
    options=filter_options["categories"],
    default=[]
)


selected_statuses = st.sidebar.multiselect(
    "Order Status",
    options=filter_options["statuses"],
    default=["Completed"]
)


if not selected_statuses:

    st.warning("Please select at least one order status.")
    st.stop()


st.sidebar.divider()

st.sidebar.caption(
    "Filters are applied to all analytics reports."
)


# ==================================================
# 7. FETCH ANALYTICS
# ==================================================

try:

    with st.spinner("Loading business analytics..."):

        analytics = get_analytics(
            start_date=start_date,
            end_date=end_date,
            regions=tuple(selected_regions),
            categories=tuple(selected_categories),
            statuses=tuple(selected_statuses)
        )

except Exception as error:

    st.error("Unable to generate analytics.")
    st.exception(error)
    st.stop()


# ==================================================
# 8. KPI SECTION
# ==================================================

st.divider()

st.subheader("Business Performance Overview")

kpis = analytics["kpis"]

if kpis.empty:

    st.warning("No KPI data available.")
    st.stop()


kpi = kpis.iloc[0]

total_revenue = kpi["total_revenue"]
total_orders = kpi["total_orders"]
total_customers = kpi["total_customers"]
average_order_value = kpi["average_order_value"]


col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Revenue",
    format_currency(total_revenue)
)

col2.metric(
    "Total Orders",
    f"{int(total_orders):,}"
)

col3.metric(
    "Customers in Selected Orders",
    f"{int(total_customers):,}"
)

col4.metric(
    "Average Order Value",
    format_currency(average_order_value)
)


# ==================================================
# 9. FILTER SUMMARY
# ==================================================

st.caption(
    f"Period: {start_date} to {end_date} | "
    f"Regions: {len(selected_regions) if selected_regions else 'All'} | "
    f"Categories: {len(selected_categories) if selected_categories else 'All'} | "
    f"Statuses: {', '.join(selected_statuses)}"
)

st.divider()


# ==================================================
# 10. ANALYTICS TABS
# ==================================================

tab1, tab2, tab3, tab4 = st.tabs(
    [
        "Revenue Analysis",
        "Product Analysis",
        "Customer Analysis",
        "Operations Analysis"
    ]
)


# ==================================================
# TAB 1: REVENUE ANALYSIS
# ==================================================

with tab1:

    col1, col2 = st.columns(2)

    with col1:

        render_bar_chart(
            analytics["monthly"],
            "Monthly Revenue Trend",
            ["month", "order_month", "month_start", "date"],
            ["revenue", "total_revenue", "monthly_revenue"]
        )

        render_data_table(
            analytics["monthly"],
            "Monthly Revenue"
        )

    with col2:

        render_bar_chart(
            analytics["category"],
            "Revenue by Category",
            ["category", "product_category"],
            ["revenue", "total_revenue", "category_revenue"]
        )

        render_data_table(
            analytics["category"],
            "Category Revenue"
        )

    st.divider()

    render_bar_chart(
        analytics["regional"],
        "Regional Sales Performance",
        ["region"],
        ["revenue", "total_revenue", "sales"]
    )

    render_data_table(
        analytics["regional"],
        "Regional Analysis"
    )


# ==================================================
# TAB 2: PRODUCT ANALYSIS
# ==================================================

with tab2:

    render_bar_chart(
        analytics["top_products"],
        "Top 10 Products by Revenue",
        ["product_name", "product", "product_id"],
        ["revenue", "total_revenue", "sales"]
    )

    render_data_table(
        analytics["top_products"],
        "Top Products"
    )


# ==================================================
# TAB 3: CUSTOMER ANALYSIS
# ==================================================

with tab3:

    render_bar_chart(
        analytics["segments"],
        "Customer Segment Analysis",
        ["segment", "customer_segment"],
        [
            "revenue",
            "total_revenue",
            "total_customers",
            "customers"
        ]
    )

    render_data_table(
        analytics["segments"],
        "Customer Segments"
    )


# ==================================================
# TAB 4: OPERATIONS ANALYSIS
# ==================================================

with tab4:

    col1, col2 = st.columns(2)

    with col1:

        render_bar_chart(
            analytics["payments"],
            "Payment Status Analysis",
            ["payment_status", "status"],
            [
                "payment_count",
                "total_payments",
                "count",
                "amount"
            ]
        )

        render_data_table(
            analytics["payments"],
            "Payment Analysis"
        )

    with col2:

        render_bar_chart(
            analytics["channels"],
            "Sales Channel Performance",
            ["sales_channel", "channel"],
            [
                "revenue",
                "total_revenue",
                "total_orders",
                "orders"
            ]
        )

        render_data_table(
            analytics["channels"],
            "Sales Channels"
        )


# ==================================================
# 11. FOOTER
# ==================================================

st.divider()

st.caption(
    "AI-Powered Natural Language Data Query Assistant | "
    "Python | PostgreSQL | Pandas | Streamlit | Plotly"
)
