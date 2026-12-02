
# SmartLenDen Database Architecture

## Project Information

Project: SmartLenDen
Tagline: Your Entire Financial World.
Type: AI-Powered Personal Finance Management System

## Database Technology

- PostgreSQL
- SQLAlchemy ORM
- Alembic database migrations
- Psycopg database driver
- pgAdmin administration

## Database Configuration

Database name: smartlenden_db

Database credentials are managed through environment
variables and are not committed to GitHub.

## Database Tables

1. users
2. categories
3. transactions
4. budgets
5. savings_goals
6. subscriptions
7. expense_groups
8. group_members
9. group_expenses
10. expense_splits
11. settlements
12. scanned_documents
13. predictions
14. anomalies
15. chat_history
16. notifications

Alembic maintains an additional alembic_version table.

## Dataset

Dataset: BudgetWise Personal Finance Dataset

Source:
https://github.com/nayR02/budgetwise-finance-tracker

The dataset contains synthetic financial records.

Original records: 15,900
Original users: 150
Validated candidate records: 8,687
Excluded records: 7,213
Retention rate: 54.64%

Prepared database records:

- Demo users: 150
- Categories: 1,962
- Transactions: 8,687
- Income transactions: 1,300
- Expense transactions: 7,387

Date range: 2021-01-01 to 2024-12-31

## Data Processing Pipeline

1. Dataset analysis
2. Missing value analysis
3. Duplicate detection
4. Financial amount validation
5. Category standardization
6. Payment mode normalization
7. Date validation
8. Rejected record management
9. Deterministic UUID generation
10. Database relationship mapping
11. Atomic PostgreSQL import
12. Database verification

## Data Integrity

- UUID primary keys
- Foreign key constraints
- Composite ownership constraints
- Unique transaction references
- Decimal financial precision
- Transaction rollback protection
- Demo and personal account classification
- Record-level financial reconciliation

## Privacy and Security

- Credentials stored in environment variables
- No bank credentials required
- Demo users contain no login credentials
- Dataset files excluded from Git version control
- API authentication and authorization are pending
- Demo session isolation is pending

## Database Scripts

backend/import_dataset.py
backend/verify_database.py

machine_learning/preprocessing/analyze_dataset.py
machine_learning/preprocessing/clean_dataset.py
machine_learning/preprocessing/prepare_database_data.py

## Verification

The verification script checks 18 database and
dataset integrity conditions.

Actual execution results are recorded in:

data/reports/database_test_report.json

## Pending Dataset Review

- Dataset license and redistribution permissions
- Ambiguous transaction date recovery
- Two-digit year interpretation
- Unverified currency values
- Unusually large financial amounts
- Potential selection bias from excluded records

## Feature Development

The database schema provides the foundation for
the planned SmartLenDen features.

Database readiness does not indicate that the
frontend, APIs, AI models or financial features
are fully implemented.
