# AI-Powered Natural Language Data Query Assistant

An interactive business analytics application that helps users explore commercial data through analytics dashboards and natural-language queries.

## Project Overview

The AI-Powered Natural Language Data Query Assistant is designed to simplify business data analysis by connecting structured data with intuitive analytics and natural-language interaction.

The project currently provides a Streamlit dashboard connected to PostgreSQL, with business KPIs calculated directly from the database.

## Current Features

- PostgreSQL database integration
- Interactive Streamlit dashboard
- Business KPI visualization
- Revenue analytics
- Completed orders tracking
- Customer analytics
- Synthetic business dataset
- Data validation and integrity checks

## Project Status

**Current Stage:** Dashboard and database integration

Natural-language AI query functionality is planned for future development.


## Tech Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Data Analysis | Pandas, NumPy |
| Database | PostgreSQL |
| Database Connectivity | Psycopg |
| Frontend & Dashboard | Streamlit |
| Data Visualization | Streamlit Metrics |
| Environment Management | Python Virtual Environment, dotenv |
| Version Control | Git & GitHub |

## Project Architecture

```text
Business Dataset (CSV)
        |
        v
PostgreSQL Database
        |
        v
Python + Pandas + SQL
        |
        v
Streamlit Dashboard
        |
        v
Business KPIs & Analytics
```

The architecture separates data storage, analytical processing, and user-facing visualization to support future expansion.



## Dataset & Database Schema

The project uses a synthetic business dataset generated for analytics and testing.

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

- `customers` — Customer details and segmentation
- `products` — Product information, categories, and pricing
- `orders` — Order dates, regions, sales channels, and status
- `order_items` — Products and quantities associated with orders
- `payments` — Payment amounts, methods, and statuses

### Data Quality

The dataset includes validation checks for:

- Missing values
- Duplicate records
- Primary key uniqueness
- Foreign key integrity
- Orders without associated items




## Installation & Setup

### Prerequisites

- Python 3.10+
- PostgreSQL
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/suryansh1107/ai-powered-natural-language-data-query-assistant.git
cd ai-powered-natural-language-data-query-assistant
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root using `.env.example` as a reference.

Add your PostgreSQL connection settings:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=ai_data_assistant
DB_USER=postgres
DB_PASSWORD=your_postgresql_password
```

Replace the placeholder with your own PostgreSQL password.

### 5. Launch the Dashboard

```bash
python -m streamlit run app/dashboard.py
```

Open the local URL provided by Streamlit in your browser.




## Usage

### Run the Dashboard

Start the Streamlit application:

```bash
python -m streamlit run app/dashboard.py
```

The dashboard will open in your browser at:

```text
http://localhost:8501
```

### Dashboard Features

- View key business performance indicators (KPIs).
- Analyze revenue and completed orders.
- Explore customer and business analytics.
- Connect to PostgreSQL for data retrieval.

> **Note:** The database schema and dataset must be initialized before running the dashboard. Database initialization steps will be documented separately.





## Database Setup

The project uses PostgreSQL to store and manage business data.

### Database Configuration

Create a PostgreSQL database named:

```sql
CREATE DATABASE ai_data_assistant;
```

Configure the database connection details in the `.env` file.

### Dataset Generation

Generate the synthetic business dataset using:

```bash
python scripts/generate_data.py
```

Validate the generated dataset:

```bash
python scripts/validate_data.py
```

**Note:** Database schema creation and CSV import must be completed before running the dashboard.



## Current Limitations

- Natural Language to SQL functionality is not implemented yet.
- AI-generated SQL validation and execution controls are under development.
- Automated database initialization is not currently available.
- The application currently focuses on PostgreSQL integration and business analytics.

## Future Enhancements

- Natural Language to SQL using an LLM.
- Secure SQL validation and execution.
- Interactive Plotly visualizations.
- Advanced business intelligence and insights.
- Query evaluation using realistic business questions.
- Automated testing and error handling.
- Cloud deployment and live demo.
- Performance optimization and query cost controls.



## Disclaimer

This project is developed for educational purposes and as a portfolio project to demonstrate data analytics, database management, and AI integration concepts.

The dataset used in this project is synthetic and does not represent actual business transactions or customers.

The project is actively under development, and features listed in the Future Enhancements section are planned rather than currently implemented.


## Dashboard Preview

The current dashboard connects to PostgreSQL and displays key business metrics.

![AI Data Query Assistant Dashboard](assets/screenshots/dashboard.png)