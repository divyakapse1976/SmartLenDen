
from pathlib import Path
from decimal import Decimal
from datetime import date
from uuid import UUID, uuid5
import json

import pandas as pd


# ==========================================
# 1. PROJECT PATHS
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORT_DIR = PROJECT_ROOT / "data" / "reports"

INPUT_PATH = PROCESSED_DIR / "cleaned_transactions.csv"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# 2. UUID CONFIGURATION
# ==========================================

DATASET_NAMESPACE = UUID(
    "a6f78c21-8c3d-4f50-9b21-7d45e2c81360"
)

MAX_AMOUNT = Decimal("999999999999.99")


def generate_id(entity_type, *values):

    identity = json.dumps(
        ["budgetwise", entity_type, *values],
        ensure_ascii=False,
        separators=(",", ":"),
    )

    return str(uuid5(DATASET_NAMESPACE, identity))


# ==========================================
# 3. LOAD CLEANED DATASET
# ==========================================

def load_dataset():

    if not INPUT_PATH.is_file():
        raise FileNotFoundError(
            f"Dataset not found: {INPUT_PATH}"
        )

    df = pd.read_csv(
        INPUT_PATH,
        dtype="string",
        keep_default_na=False,
        encoding="utf-8-sig",
    )

    required_columns = [
        "transaction_id",
        "user_id",
        "date",
        "transaction_type",
        "category",
        "amount",
        "payment_mode",
        "location",
        "notes",
        "source",
        "source_record_number",
        "review_flags",
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing columns: {missing_columns}"
        )

    if df.empty:
        raise ValueError("Cleaned dataset is empty.")

    return df


# ==========================================
# 4. VALIDATE CLEANED RECORDS
# ==========================================

def validate_dataset(df):

    required_fields = [
        "transaction_id",
        "user_id",
        "date",
        "transaction_type",
        "category",
        "amount",
    ]

    for column in required_fields:

        if df[column].str.strip().eq("").any():
            raise ValueError(
                f"Missing required value: {column}"
            )

    if df.duplicated(
        subset=["user_id", "transaction_id"]
    ).any():

        raise ValueError(
            "Duplicate transaction identities found."
        )

    if not df["transaction_type"].isin(
        ["income", "expense"]
    ).all():

        raise ValueError(
            "Invalid transaction type found."
        )

    if not df["source"].eq("dataset").all():

        raise ValueError(
            "Unexpected transaction source found."
        )

    for value in df["amount"]:

        amount = Decimal(value)

        if (
            not amount.is_finite()
            or amount <= 0
            or amount > MAX_AMOUNT
            or amount != amount.quantize(
                Decimal("0.01")
            )
        ):

            raise ValueError(
                f"Invalid financial amount: {value}"
            )

    for value in df["date"]:

        parsed = date.fromisoformat(value)

        if parsed.isoformat() != value:

            raise ValueError(
                f"Non-standard date: {value}"
            )

    print("Cleaned dataset validation passed.")


# ==========================================
# 5. PREPARE DEMO USERS
# ==========================================

def prepare_users(df):

    users = []

    original_user_ids = sorted(
        df["user_id"].unique()
    )

    for original_user_id in original_user_ids:

        user_uuid = generate_id(
            "user",
            original_user_id,
        )

        full_name = (
            f"Demo User {original_user_id}"
        )

        if len(full_name) > 150:
            raise ValueError(
                "Demo user name exceeds database limit."
            )

        users.append({
            "id": user_uuid,
            "dataset_user_id": original_user_id,
            "full_name": full_name,
            "email": None,
            "password_hash": None,
            "google_id": None,
            "account_type": "demo",
            "theme": "system",
            "is_active": True,
        })

    return pd.DataFrame(users)


# ==========================================
# 6. PREPARE USER-SPECIFIC CATEGORIES
# ==========================================

def prepare_categories(df, user_mapping):

    categories = []

    unique_categories = df[
        [
            "user_id",
            "category",
            "transaction_type",
        ]
    ].drop_duplicates()

    for row in unique_categories.itertuples(
        index=False
    ):

        user_uuid = user_mapping[row.user_id]

        category_uuid = generate_id(
            "category",
            row.user_id,
            row.category,
            row.transaction_type,
        )

        categories.append({
            "id": category_uuid,
            "user_id": user_uuid,
            "name": row.category,
            "transaction_type": row.transaction_type,
            "icon": None,
            "color": None,
        })

    return pd.DataFrame(categories)


# ==========================================
# 7. PREPARE TRANSACTIONS
# ==========================================

def optional_value(value):

    return value if value != "" else None


def prepare_transactions(df, user_mapping):

    transactions = []

    for row in df.itertuples(index=False):

        user_uuid = user_mapping[row.user_id]

        category_uuid = generate_id(
            "category",
            row.user_id,
            row.category,
            row.transaction_type,
        )

        transaction_uuid = generate_id(
            "transaction",
            row.user_id,
            row.transaction_id,
        )

        transactions.append({
            "id": transaction_uuid,
            "user_id": user_uuid,
            "category_id": category_uuid,
            "transaction_type": row.transaction_type,
            "amount": str(
                Decimal(row.amount).quantize(
                    Decimal("0.01")
                )
            ),
            "transaction_date": row.date,
            "payment_mode": optional_value(
                row.payment_mode
            ),
            "location": optional_value(
                row.location
            ),
            "notes": optional_value(
                row.notes
            ),
            "source": "dataset",
            "external_id": row.transaction_id,
        })

    return pd.DataFrame(transactions)


# ==========================================
# 8. VERIFY RELATIONSHIPS
# ==========================================

def verify_relationships(
    users,
    categories,
    transactions,
):

    for table in [
        users,
        categories,
        transactions,
    ]:

        if table["id"].duplicated().any():

            raise ValueError(
                "Duplicate primary key found."
            )

    valid_users = set(users["id"])

    if not set(categories["user_id"]).issubset(
        valid_users
    ):

        raise ValueError(
            "Invalid category user reference."
        )

    if not set(transactions["user_id"]).issubset(
        valid_users
    ):

        raise ValueError(
            "Invalid transaction user reference."
        )

    valid_category_references = set(
        zip(
            categories["id"],
            categories["user_id"],
            categories["transaction_type"],
        )
    )

    transaction_category_references = set(
        zip(
            transactions["category_id"],
            transactions["user_id"],
            transactions["transaction_type"],
        )
    )

    if not transaction_category_references.issubset(
        valid_category_references
    ):

        raise ValueError(
            "Invalid category ownership or type."
        )

    if transactions.duplicated(
        subset=[
            "user_id",
            "source",
            "external_id",
        ]
    ).any():

        raise ValueError(
            "Duplicate external transaction reference."
        )

    print("Primary key validation passed.")
    print("Foreign key validation passed.")
    print("Category ownership validation passed.")


# ==========================================
# 9. MAIN PREPROCESSING PIPELINE
# ==========================================

def prepare_database_data():

    print("\n" + "=" * 65)
    print("SMARTLENDEN - DATABASE DATA PREPARATION")
    print("=" * 65)

    df = load_dataset()

    validate_dataset(df)

    users = prepare_users(df)

    user_mapping = dict(
        zip(
            users["dataset_user_id"],
            users["id"],
        )
    )

    categories = prepare_categories(
        df,
        user_mapping,
    )

    transactions = prepare_transactions(
        df,
        user_mapping,
    )

    verify_relationships(
        users,
        categories,
        transactions,
    )

    if len(transactions) != len(df):

        raise RuntimeError(
            "Transaction count reconciliation failed."
        )

    # Verify that every amount remains unchanged.

    original_amounts = [
        Decimal(value)
        for value in df["amount"]
    ]

    prepared_amounts = [
        Decimal(value)
        for value in transactions["amount"]
    ]

    if original_amounts != prepared_amounts:

        raise RuntimeError(
            "Financial amount reconciliation failed."
        )

    # Save database-ready datasets.

    users.to_csv(
        PROCESSED_DIR / "database_users.csv",
        index=False,
        encoding="utf-8-sig",
    )

    categories.to_csv(
        PROCESSED_DIR / "database_categories.csv",
        index=False,
        encoding="utf-8-sig",
    )

    transactions.to_csv(
        PROCESSED_DIR / "database_transactions.csv",
        index=False,
        encoding="utf-8-sig",
    )

    # Preserve original record traceability.

    traceability = pd.DataFrame({
        "transaction_uuid": transactions["id"],
        "dataset_user_id": df["user_id"],
        "original_transaction_id": df["transaction_id"],
        "source_record_number": df["source_record_number"],
        "review_flags": df["review_flags"],
    })

    traceability.to_csv(
        PROCESSED_DIR / "transaction_traceability.csv",
        index=False,
        encoding="utf-8-sig",
    )

    # Generate preprocessing summary.

    summary = {
        "source_cleaned_records": len(df),
        "database_users": len(users),
        "database_categories": len(categories),
        "database_transactions": len(transactions),
        "income_transactions": int(
            (
                transactions["transaction_type"]
                == "income"
            ).sum()
        ),
        "expense_transactions": int(
            (
                transactions["transaction_type"]
                == "expense"
            ).sum()
        ),
        "earliest_transaction_date": (
            transactions["transaction_date"].min()
        ),
        "latest_transaction_date": (
            transactions["transaction_date"].max()
        ),
        "large_amount_review_records": int(
            df["review_flags"]
            .str.contains("large_amount")
            .sum()
        ),
        "primary_key_validation": "passed",
        "foreign_key_validation": "passed",
        "category_ownership_validation": "passed",
        "transaction_count_reconciliation": "passed",
        "financial_amount_reconciliation": "passed",
        "database_imported": False,
    }

    with (
        REPORT_DIR / "database_preparation_summary.json"
    ).open("w", encoding="utf-8") as file:

        json.dump(summary, file, indent=4)

    print("\n" + json.dumps(summary, indent=4))

    print("\n" + "=" * 65)
    print("DATABASE DATA PREPARATION COMPLETED")
    print("=" * 65)

    print("All financial amounts preserved.")
    print("All relationships validated.")
    print("Demo users prepared separately.")
    print("No database records inserted yet.")


if __name__ == "__main__":
    prepare_database_data()
