# AI-Powered Natural Language Data Query Assistant

An AI-powered business analytics application that allows users to explore business data using interactive dashboards and natural-language questions.

Users can ask business questions in plain English. The application uses Google Gemini to generate SQL, validates the generated query, executes it against PostgreSQL, and displays the results through a Streamlit interface.

## Project Overview

The **AI-Powered Natural Language Data Query Assistant** bridges the gap between business users and structured databases.

It combines traditional business analytics with an AI-powered Natural Language to SQL pipeline.

The application supports:
- Interactive business analytics dashboards.
- Natural-language business questions.
- AI-generated SQL queries using Google Gemini.
- SQL validation before execution.
- Restricted PostgreSQL query execution.
- Tabular results using Pandas.

## Features

### Business Analytics Dashboard
- Business performance KPIs.
- Revenue analytics.
- Completed orders tracking.
- Customer analytics.
- Interactive data visualizations.
- PostgreSQL integration.

### AI-Powered Natural Language Queries
- Convert natural-language questions into SQL.
- Generate SQL using Google Gemini.
- Validate generated SQL before execution.
- Restrict queries to approved database tables and operations.
- Execute validated queries against PostgreSQL.
- Display query results as Pandas DataFrames.

### Security and Reliability
- Environment-based configuration.
- Restricted database access.
- Read-only SQL validation.
- Approved-table and column restrictions.
- Query row limits.
- Database statement timeout.
- Automated tests for core components.

## Project Architecture

```text
                  User
                   |
                   v
          Streamlit Dashboard
                   |
          Business Question
                   |
                   v
             AI Engine
           (Google Gemini)
                   |
             Generated SQL
                   |
                   v
             SQL Validator
                   |
             Validated SQL
                   |
                   v
             SQL Executor
                   |
                   v
          PostgreSQL Database
                   |
                   v
             Pandas DataFrame
                   |
                   v
          Results on Dashboard
```

The application separates AI generation, SQL validation, database execution, and presentation into independent components.

## Tech Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| AI Integration | Google Gemini API |
| Data Analysis | Pandas, NumPy |
| Database | PostgreSQL |
| Database Connectivity | Psycopg |
| SQL Parsing | pglast |
| Frontend & Dashboard | Streamlit |
| Data Visualization | Plotly |
| Environment Management | Python Virtual Environment, python-dotenv |
| Testing | Pytest |
| Version Control | Git & GitHub |

## Dataset and Database

The project uses a synthetic business dataset designed for analytics and testing.

### Dataset Summary

| Dataset | Records |
|---|---:|
| Customers | 1,000 |
| Products | 1,000 |
| Orders | 5,000 |
| Order Items | 12,000 |
| Payments | 5,000 |
| **Total** | **24,000** |

### Database Tables

The PostgreSQL database contains five related tables:

- `customers` — Customer details and segmentation.
- `products` — Product information, categories, and pricing.
- `orders` — Order dates, regions, sales channels, and status.
- `order_items` — Products and quantities associated with orders.
- `payments` — Payment amounts, methods, and statuses.

### Data Quality

Database integrity checks cover:
- Primary key uniqueness.
- Foreign key integrity.
- Duplicate records.
- Missing values.
- Orders without associated items.

## Installation and Setup

### Prerequisites

- Python 3.10+
- PostgreSQL
- Git
- Google Gemini API key

### 1. Clone the Repository

```bash
git clone https://github.com/suryansh1107/ai-powered-natural-language-data-query-assistant.git

cd ai-powered-natural-language-data-query-assistant
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root using `.env.example` as a reference.

Configure the PostgreSQL and Gemini credentials:

```env
DB_PASSWORD=your_postgresql_password
GEMINI_API_KEY=your_gemini_api_key

AI_DB_HOST=localhost
AI_DB_PORT=5432
AI_DB_NAME=ai_data_assistant
AI_DB_USER=ai_readonly
AI_DB_PASSWORD=your_readonly_database_password
```

Use your actual database credentials. Never commit `.env` or expose API keys publicly.

The AI database account should have only the permissions required by the application.

### 5. Launch the Application

```bash
python -m streamlit run app/Dashboard.py
```

Open the local URL provided by Streamlit:

```text
http://localhost:8501
```

**Note:** PostgreSQL must be running, the database must be initialized, and the required tables and data must be available before using the application.

## Running Tests

Run the automated test suite:

```bash
python -m pytest -v
```

The current test suite covers:
- SQL validation.
- SQL execution.
- AI SQL generation.
- End-to-end query pipeline behavior.

**Latest verified result:** 42 tests passed.

## Security Architecture

The application applies multiple layers of protection before executing AI-generated SQL:

1. Natural-language input validation.
2. SQL generation through Google Gemini.
3. SQL parsing and validation using pglast.
4. Approved database table and column restrictions.
5. Read-only query enforcement.
6. Restricted PostgreSQL database credentials.
7. Maximum result row limit.
8. Database statement timeout.

AI-generated SQL is treated as untrusted input and must pass validation before execution.

## Project Structure

```text
AI-DATA-QUERY-ASSISTANT/
│
├── app/
│   ├── Dashboard.py
│   ├── ai_engine.py
│   ├── ai_db_connection.py
│   ├── db_connection.py
│   ├── sql_validator.py
│   ├── sql_executor.py
│   ├── query_pipeline.py
│   └── analytics.py
│
├── data/
├── database/
├── docs/
├── evaluation/
├── frontend/
├── scripts/
│
├── tests/
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Current Project Status

The core dashboard and AI-powered natural-language query pipeline have been implemented.

| Component | Status |
|---|---|
| PostgreSQL Integration | Implemented |
| Business Analytics Dashboard | Implemented |
| Gemini SQL Generation | Implemented |
| SQL Validation | Implemented |
| Restricted SQL Execution | Implemented |
| Query Pipeline | Implemented |
| Automated Test Suite | 42 Tests Passing |
| Live Cloud Deployment | Pending |
| Large-Scale Query Evaluation | Pending |

## Future Improvements

- Cloud deployment and public live demo.
- Evaluation against 50–100 realistic business questions.
- Improved query performance and optimization.
- Advanced business insights.
- More interactive analytics and visualizations.
- Improved error handling and user experience.

## Disclaimer

This project is developed for educational purposes and as a portfolio project to demonstrate Python development, data analytics, database management, and AI integration.

The dataset is synthetic and does not represent actual business transactions or customers.

## Dashboard Preview

The dashboard provides business KPIs, analytics, and natural-language query functionality.

![AI Data Query Assistant Dashboard](Assets/Screenshots/dashboard.png)
