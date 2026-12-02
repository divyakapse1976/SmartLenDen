
from pathlib import Path
from decimal import Decimal
import json

import pandas as pd

from sqlalchemy import text, inspect, select
from sqlalchemy.orm import Session

from app.database.connection import engine, Base
from app.models import User, Category, Transaction


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_ROOT / "data" / "processed"
REPORT_DIR = PROJECT_ROOT / "data" / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)


def verify_database():

    results = []

    def check(name, condition):

        passed = bool(condition)

        results.append({
            "test": name,
            "status": "passed" if passed else "failed",
        })

        print(
            f"[{'PASS' if passed else 'FAIL'}] {name}"
        )

    print("\n" + "=" * 65)
    print("SMARTLENDEN - DATABASE VERIFICATION")
    print("=" * 65)

    users_csv = pd.read_csv(
        DATA_DIR / "database_users.csv",
        dtype=str,
        keep_default_na=False,
    )

    categories_csv = pd.read_csv(
        DATA_DIR / "database_categories.csv",
        dtype=str,
        keep_default_na=False,
    )

    transactions_csv = pd.read_csv(
        DATA_DIR / "database_transactions.csv",
        dtype=str,
        keep_default_na=False,
    )

    with Session(engine) as session:

        def scalar(sql):
            return session.execute(
                text(sql)
            ).scalar_one()

        # 1. Correct database

        check(
            "Correct PostgreSQL database",
            scalar("SELECT current_database()")
            == "smartlenden_db",
        )

        # 2. All required tables

        actual_tables = set(
            inspect(engine).get_table_names()
        )

        expected_tables = (
            set(Base.metadata.tables.keys())
            | {"alembic_version"}
        )

        check(
            "All application tables available",
            expected_tables.issubset(actual_tables),
        )

        # 3. Demo user count

        check(
            "Demo user count matches CSV",
            scalar(
                "SELECT COUNT(*) FROM users "
                "WHERE account_type = 'demo'"
            ) == len(users_csv),
        )

        # 4. Category count

        check(
            "Category count matches CSV",
            scalar(
                "SELECT COUNT(*) FROM categories c "
                "JOIN users u ON c.user_id = u.id "
                "WHERE u.account_type = 'demo'"
            ) == len(categories_csv),
        )

        # 5. Transaction count

        check(
            "Transaction count matches CSV",
            scalar(
                "SELECT COUNT(*) FROM transactions "
                "WHERE source = 'dataset'"
            ) == len(transactions_csv),
        )

        # 6. Demo credentials

        check(
            "Demo users contain no login credentials",
            scalar(
                """
                SELECT COUNT(*)
                FROM users
                WHERE account_type = 'demo'
                AND (
                    password_hash IS NOT NULL
                    OR email IS NOT NULL
                    OR google_id IS NOT NULL
                )
                """
            ) == 0,
        )

        # 7. Demo account isolation

        check(
            "Dataset transactions belong to demo users",
            scalar(
                """
                SELECT COUNT(*)
                FROM transactions t
                JOIN users u ON t.user_id = u.id
                WHERE t.source = 'dataset'
                AND u.account_type <> 'demo'
                """
            ) == 0,
        )

        # 8. Positive and finite financial amounts

        check(
            "No invalid transaction amounts",
            scalar(
                """
                SELECT COUNT(*)
                FROM transactions
                WHERE amount <= 0
                OR amount = 'NaN'::numeric
                """
            ) == 0,
        )

        # 9. Transaction types

        check(
            "All transaction types valid",
            scalar(
                """
                SELECT COUNT(*)
                FROM transactions
                WHERE transaction_type
                NOT IN ('income', 'expense')
                """
            ) == 0,
        )

        # 10. Category ownership

        check(
            "Transaction category ownership valid",
            scalar(
                """
                SELECT COUNT(*)
                FROM transactions t
                JOIN categories c
                ON t.category_id = c.id
                WHERE t.user_id <> c.user_id
                OR t.transaction_type <> c.transaction_type
                """
            ) == 0,
        )

        # 11. Duplicate transactions

        check(
            "No duplicate dataset transaction references",
            scalar(
                """
                SELECT COUNT(*)
                FROM (
                    SELECT user_id, source, external_id
                    FROM transactions
                    WHERE source = 'dataset'
                    GROUP BY user_id, source, external_id
                    HAVING COUNT(*) > 1
                ) duplicates
                """
            ) == 0,
        )

        # 12. Required transaction fields

        check(
            "Dataset transactions contain required fields",
            scalar(
                """
                SELECT COUNT(*)
                FROM transactions
                WHERE source = 'dataset'
                AND (
                    user_id IS NULL
                    OR category_id IS NULL
                    OR amount IS NULL
                    OR transaction_date IS NULL
                    OR external_id IS NULL
                )
                """
            ) == 0,
        )

        # 13. Exact user identity reconciliation

        actual_users = {
            str(value)
            for value in session.scalars(
                select(User.id).where(
                    User.account_type == "demo"
                )
            )
        }

        check(
            "Demo user UUIDs match source files",
            actual_users == set(users_csv["id"]),
        )

        # 14. Exact category reconciliation

        actual_categories = {
            (
                str(row.id),
                str(row.user_id),
                row.name,
                row.transaction_type,
            )
            for row in session.scalars(
                select(Category).join(User).where(
                    User.account_type == "demo"
                )
            )
        }

        expected_categories = {
            (
                row.id,
                row.user_id,
                row.name,
                row.transaction_type,
            )
            for row in categories_csv.itertuples(
                index=False
            )
        }

        check(
            "Category records match source files",
            actual_categories == expected_categories,
        )

        # 15. Exact transaction reconciliation

        actual_transactions = {
            (
                str(row.id),
                str(row.user_id),
                str(row.category_id),
                row.transaction_type,
                row.amount,
                row.transaction_date.isoformat(),
                row.payment_mode or "",
                row.location or "",
                row.notes or "",
                row.external_id,
            )
            for row in session.scalars(
                select(Transaction).where(
                    Transaction.source == "dataset"
                )
            )
        }

        expected_transactions = {
            (
                row.id,
                row.user_id,
                row.category_id,
                row.transaction_type,
                Decimal(row.amount),
                row.transaction_date,
                row.payment_mode,
                row.location,
                row.notes,
                row.external_id,
            )
            for row in transactions_csv.itertuples(
                index=False
            )
        }

        check(
            "All imported transaction values match CSV",
            actual_transactions == expected_transactions,
        )

        # 16. Income reconciliation

        expected_income = sum(
            (
                Decimal(row.amount)
                for row in transactions_csv.itertuples(
                    index=False
                )
                if row.transaction_type == "income"
            ),
            Decimal("0.00"),
        )

        actual_income = scalar(
            """
            SELECT COALESCE(SUM(amount), 0)
            FROM transactions
            WHERE source = 'dataset'
            AND transaction_type = 'income'
            """
        )

        check(
            "Total income reconciliation",
            actual_income == expected_income,
        )

        # 17. Expense reconciliation

        expected_expense = sum(
            (
                Decimal(row.amount)
                for row in transactions_csv.itertuples(
                    index=False
                )
                if row.transaction_type == "expense"
            ),
            Decimal("0.00"),
        )

        actual_expense = scalar(
            """
            SELECT COALESCE(SUM(amount), 0)
            FROM transactions
            WHERE source = 'dataset'
            AND transaction_type = 'expense'
            """
        )

        check(
            "Total expense reconciliation",
            actual_expense == expected_expense,
        )

        # 18. Date range reconciliation

        earliest_date = scalar(
            """
            SELECT MIN(transaction_date)
            FROM transactions
            WHERE source = 'dataset'
            """
        )

        latest_date = scalar(
            """
            SELECT MAX(transaction_date)
            FROM transactions
            WHERE source = 'dataset'
            """
        )

        check(
            "Transaction date range matches CSV",
            str(earliest_date)
            == transactions_csv["transaction_date"].min()
            and str(latest_date)
            == transactions_csv["transaction_date"].max(),
        )

    passed = sum(
        item["status"] == "passed"
        for item in results
    )

    failed = len(results) - passed

    report = {
        "total_tests": len(results),
        "passed": passed,
        "failed": failed,
        "results": results,
    }

    with (
        REPORT_DIR / "database_test_report.json"
    ).open("w", encoding="utf-8") as file:

        json.dump(report, file, indent=4)

    print("\n" + "=" * 65)
    print(f"Total tests: {len(results)}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print("=" * 65)

    if failed:
        raise SystemExit(
            "DATABASE VERIFICATION FAILED"
        )

    print("ALL DATABASE VERIFICATION TESTS PASSED")


if __name__ == "__main__":
    verify_database()
