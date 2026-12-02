
from pathlib import Path
from decimal import Decimal
from datetime import date
from uuid import UUID
import json

import pandas as pd

from sqlalchemy import select, func, text
from sqlalchemy.orm import Session

from app.database.connection import engine
from app.models import User, Category, Transaction


# ==========================================
# PROJECT PATHS
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_ROOT / "data" / "processed"
REPORT_DIR = PROJECT_ROOT / "data" / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def read_csv(filename):

    path = DATA_DIR / filename

    if not path.is_file():
        raise FileNotFoundError(
            f"Required file not found: {path}"
        )

    df = pd.read_csv(
        path,
        dtype=str,
        keep_default_na=False,
        encoding="utf-8-sig",
    )

    if df.empty:
        raise ValueError(
            f"File is empty: {filename}"
        )

    return df


def optional(value):

    return value if value != "" else None


def calculate_totals(df):

    totals = {
        "income": Decimal("0.00"),
        "expense": Decimal("0.00"),
    }

    for row in df.itertuples(index=False):

        amount = Decimal(row.amount)

        if (
            not amount.is_finite()
            or amount <= 0
            or amount > Decimal("999999999999.99")
            or amount != amount.quantize(
                Decimal("0.01")
            )
        ):
            raise ValueError(
                f"Invalid amount: {row.external_id}"
            )

        if row.transaction_type not in totals:
            raise ValueError(
                "Invalid transaction type."
            )

        totals[row.transaction_type] += amount

    return totals


# ==========================================
# VALIDATE IMPORT FILES
# ==========================================

def validate_files(users, categories, transactions):

    for df in [users, categories, transactions]:

        if df["id"].duplicated().any():
            raise ValueError(
                "Duplicate primary keys detected."
            )

        for value in df["id"]:
            UUID(value)

    if not users["account_type"].eq("demo").all():
        raise ValueError(
            "Import must contain demo accounts only."
        )

    for column in [
        "email",
        "password_hash",
        "google_id",
    ]:

        if not users[column].eq("").all():
            raise ValueError(
                "Demo accounts must not contain credentials."
            )

    if not transactions["source"].eq("dataset").all():
        raise ValueError(
            "Unexpected transaction source."
        )

    user_ids = set(users["id"])

    if not set(categories["user_id"]).issubset(user_ids):
        raise ValueError(
            "Invalid category user reference."
        )

    if not set(transactions["user_id"]).issubset(user_ids):
        raise ValueError(
            "Invalid transaction user reference."
        )

    category_references = set(
        zip(
            categories["id"],
            categories["user_id"],
            categories["transaction_type"],
        )
    )

    transaction_references = set(
        zip(
            transactions["category_id"],
            transactions["user_id"],
            transactions["transaction_type"],
        )
    )

    if not transaction_references.issubset(
        category_references
    ):
        raise ValueError(
            "Invalid category ownership."
        )

    if transactions.duplicated(
        subset=[
            "user_id",
            "source",
            "external_id",
        ]
    ).any():
        raise ValueError(
            "Duplicate external transaction IDs."
        )

    for value in transactions["transaction_date"]:
        date.fromisoformat(value)

    print("Import file validation passed.")


# ==========================================
# MAIN IMPORT FUNCTION
# ==========================================

def import_dataset():

    print("\n" + "=" * 65)
    print("SMARTLENDEN - POSTGRESQL DATASET IMPORT")
    print("=" * 65)

    users = read_csv("database_users.csv")
    categories = read_csv("database_categories.csv")
    transactions = read_csv("database_transactions.csv")

    validate_files(
        users,
        categories,
        transactions,
    )

    expected_totals = calculate_totals(transactions)

    expected_counts = {
        "users": len(users),
        "categories": len(categories),
        "transactions": len(transactions),
    }

    print("\nRecords ready for import:")
    print(json.dumps(expected_counts, indent=4))

    # One atomic database transaction.
    # Any failure before commit rolls back the import.

    with Session(engine) as session:

        with session.begin():

            database_name = session.execute(
                text("SELECT current_database()")
            ).scalar_one()

            if database_name != "smartlenden_db":
                raise RuntimeError(
                    "Incorrect database selected."
                )

            # Prevent concurrent writes during initial import.

            session.execute(
                text(
                    "LOCK TABLE users, categories, transactions "
                    "IN SHARE ROW EXCLUSIVE MODE"
                )
            )

            existing_counts = {
                "users": session.scalar(
                    select(func.count()).select_from(User)
                ),
                "categories": session.scalar(
                    select(func.count()).select_from(Category)
                ),
                "transactions": session.scalar(
                    select(func.count()).select_from(Transaction)
                ),
            }

            if any(existing_counts.values()):
                raise RuntimeError(
                    "Database already contains records. "
                    "Import stopped to prevent duplicates. "
                    "No existing data was deleted."
                )

            # ----------------------------------
            # IMPORT DEMO USERS
            # ----------------------------------

            user_objects = []

            for row in users.itertuples(index=False):

                user_objects.append(
                    User(
                        id=UUID(row.id),
                        full_name=row.full_name,
                        email=None,
                        password_hash=None,
                        google_id=None,
                        account_type="demo",
                        theme="system",
                        is_active=True,
                    )
                )

            session.add_all(user_objects)
            session.flush()

            print(
                f"Users staged: {len(user_objects)}"
            )

            # ----------------------------------
            # IMPORT CATEGORIES
            # ----------------------------------

            category_objects = []

            for row in categories.itertuples(index=False):

                category_objects.append(
                    Category(
                        id=UUID(row.id),
                        user_id=UUID(row.user_id),
                        name=row.name,
                        transaction_type=row.transaction_type,
                        icon=optional(row.icon),
                        color=optional(row.color),
                    )
                )

            session.add_all(category_objects)
            session.flush()

            print(
                f"Categories staged: {len(category_objects)}"
            )

            # ----------------------------------
            # IMPORT TRANSACTIONS
            # ----------------------------------

            transaction_objects = []

            for row in transactions.itertuples(index=False):

                transaction_objects.append(
                    Transaction(
                        id=UUID(row.id),
                        user_id=UUID(row.user_id),
                        category_id=UUID(row.category_id),
                        transaction_type=row.transaction_type,
                        amount=Decimal(row.amount),
                        transaction_date=date.fromisoformat(
                            row.transaction_date
                        ),
                        payment_mode=optional(
                            row.payment_mode
                        ),
                        location=optional(row.location),
                        notes=optional(row.notes),
                        source="dataset",
                        external_id=row.external_id,
                    )
                )

            session.add_all(transaction_objects)
            session.flush()

            print(
                "Transactions staged: "
                f"{len(transaction_objects)}"
            )

            # ----------------------------------
            # VERIFY IMPORTED RECORD COUNTS
            # ----------------------------------

            actual_counts = {
                "users": session.scalar(
                    select(func.count()).select_from(User)
                ),
                "categories": session.scalar(
                    select(func.count()).select_from(Category)
                ),
                "transactions": session.scalar(
                    select(func.count()).select_from(Transaction)
                ),
            }

            if actual_counts != expected_counts:
                raise RuntimeError(
                    "Database count reconciliation failed."
                )

            # ----------------------------------
            # VERIFY FINANCIAL TOTALS
            # ----------------------------------

            totals_query = (
                select(
                    Transaction.transaction_type,
                    func.sum(Transaction.amount),
                )
                .group_by(Transaction.transaction_type)
            )

            actual_totals = {
                "income": Decimal("0.00"),
                "expense": Decimal("0.00"),
            }

            for transaction_type, amount in session.execute(
                totals_query
            ):
                actual_totals[transaction_type] = amount

            if actual_totals != expected_totals:
                raise RuntimeError(
                    "Financial reconciliation failed."
                )

            print("Record reconciliation passed.")
            print("Financial reconciliation passed.")

        # Commit happens here after all checks pass.

    summary = {
        "database": database_name,
        "import_status": "success",
        "users_imported": actual_counts["users"],
        "categories_imported": actual_counts["categories"],
        "transactions_imported": actual_counts["transactions"],
        "total_income": str(actual_totals["income"]),
        "total_expense": str(actual_totals["expense"]),
        "net_cash_flow": str(
            actual_totals["income"]
            - actual_totals["expense"]
        ),
        "record_reconciliation": "passed",
        "financial_reconciliation": "passed",
        "account_type": "demo",
    }

    report_path = (
        REPORT_DIR / "database_import_summary.json"
    )

    try:

        with report_path.open(
            "w", encoding="utf-8"
        ) as file:

            json.dump(summary, file, indent=4)

    except OSError as error:

        print(
            "Database committed, but report could not be saved:",
            error,
        )

    print("\n" + json.dumps(summary, indent=4))

    print("\n" + "=" * 65)
    print("DATASET IMPORT COMPLETED SUCCESSFULLY")
    print("=" * 65)


if __name__ == "__main__":
    import_dataset()
