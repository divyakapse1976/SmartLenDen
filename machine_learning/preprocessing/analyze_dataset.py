from pathlib import Path
import json

import pandas as pd


# ==========================================
# PROJECT PATHS
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_PATH = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "budgetwise_finance_dataset.csv"
)

REPORT_DIR = PROJECT_ROOT / "data" / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# DATASET VALIDATION
# ==========================================

EXPECTED_COLUMNS = [
    "transaction_id",
    "user_id",
    "date",
    "transaction_type",
    "category",
    "amount",
    "payment_mode",
    "location",
    "notes",
]


def load_dataset():

    if not DATASET_PATH.is_file():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    df = pd.read_csv(
        DATASET_PATH,
        dtype="string",
        keep_default_na=False,
        encoding="utf-8-sig",
    )

    df.columns = df.columns.str.strip()

    missing_columns = [
        column
        for column in EXPECTED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    return df


# ==========================================
# ANALYSIS HELPERS
# ==========================================

def print_section(title):

    print("\n" + "=" * 65)
    print(title)
    print("=" * 65)


def normalize_missing_values(df):

    cleaned = df.copy()

    missing_tokens = [
        "",
        "nan",
        "none",
        "null",
        "n/a",
        "na",
    ]

    for column in cleaned.columns:

        values = cleaned[column].str.strip()

        missing_mask = (
            values.str.lower().isin(missing_tokens)
        )

        cleaned[column] = values.mask(
            missing_mask, pd.NA
        )

    return cleaned


# ==========================================
# DATASET ANALYSIS
# ==========================================

def analyze_dataset():

    raw_df = load_dataset()

    df = normalize_missing_values(raw_df)

    print_section(
        "SMARTLENDEN - DATASET ANALYSIS"
    )

    print(f"Dataset: {DATASET_PATH.name}")

    # 1. Dataset dimensions

    print_section("1. DATASET DIMENSIONS")

    print(f"Total rows: {len(df)}")
    print(f"Total columns: {len(df.columns)}")

    # 2. Column information

    print_section("2. COLUMN INFORMATION")

    for column in df.columns:
        print(f"{column}: {df[column].dtype}")

    # 3. Missing values

    print_section("3. MISSING VALUE ANALYSIS")

    missing_report = pd.DataFrame({
        "column": df.columns,
        "missing_count": df.isna().sum().values,
        "missing_percentage": (
            df.isna().mean().values * 100
        ).round(2),
    })

    print(missing_report.to_string(index=False))

    missing_report.to_csv(
        REPORT_DIR / "missing_values_report.csv",
        index=False,
    )

    # 4. Duplicate analysis

    print_section("4. DUPLICATE ANALYSIS")

    exact_duplicates = int(
        raw_df.duplicated().sum()
    )

    normalized_duplicates = int(
        df.duplicated().sum()
    )

    unique_rows = df.drop_duplicates()

    valid_ids = unique_rows[
        "transaction_id"
    ].dropna()

    repeated_ids = int(
        valid_ids.duplicated().sum()
    )

    print(
        f"Exact duplicate rows: {exact_duplicates}"
    )

    print(
        "Duplicates after whitespace normalization: "
        f"{normalized_duplicates}"
    )

    print(
        "Repeated transaction IDs after row deduplication: "
        f"{repeated_ids}"
    )

    # 5. User information

    print_section("5. USER INFORMATION")

    total_users = int(
        df["user_id"].nunique()
    )

    unique_transaction_ids = int(
        df["transaction_id"].nunique()
    )

    print(f"Unique users: {total_users}")

    print(
        "Unique transaction IDs: "
        f"{unique_transaction_ids}"
    )

    # 6. Transaction types

    print_section("6. TRANSACTION TYPES")

    print(
        df["transaction_type"]
        .value_counts(dropna=False)
        .to_string()
    )

    # 7. Categories

    print_section("7. TRANSACTION CATEGORIES")

    print(
        df["category"]
        .value_counts(dropna=False)
        .to_string()
    )

    # 8. Payment modes

    print_section("8. PAYMENT MODES")

    print(
        df["payment_mode"]
        .value_counts(dropna=False)
        .to_string()
    )

    # 9. Amount quality

    print_section("9. AMOUNT QUALITY ANALYSIS")

    amount_values = pd.to_numeric(
        df["amount"],
        errors="coerce",
    )

    missing_amounts = int(
        df["amount"].isna().sum()
    )

    non_numeric_amounts = int(
        (
            df["amount"].notna()
            & amount_values.isna()
        ).sum()
    )

    non_positive_amounts = int(
        (amount_values <= 0).sum()
    )

    print(f"Missing amounts: {missing_amounts}")

    print(
        "Non-numeric amount strings: "
        f"{non_numeric_amounts}"
    )

    print(
        "Zero or negative amounts: "
        f"{non_positive_amounts}"
    )

    print("\nSample non-numeric amount strings:")

    invalid_amount_mask = (
        df["amount"].notna()
        & amount_values.isna()
    )

    print(
        df.loc[invalid_amount_mask, "amount"]
        .value_counts()
        .head(20)
        .to_string()
    )

    # 10. Date format analysis

    print_section("10. DATE FORMAT ANALYSIS")

    date_patterns = (
        df["date"]
        .dropna()
        .str.replace(
            r"\d", "D", regex=True
        )
    )

    date_format_counts = (
        date_patterns.value_counts()
    )

    print(
        date_format_counts.head(25).to_string()
    )

    date_format_counts.rename_axis(
        "date_pattern"
    ).reset_index(
        name="count"
    ).to_csv(
        REPORT_DIR / "date_formats_report.csv",
        index=False,
    )

    # 11. Save summary report

    print_section("11. SAVE ANALYSIS REPORT")

    summary = {
        "dataset": DATASET_PATH.name,
        "total_rows": len(df),
        "total_columns": len(df.columns),
        "unique_users": total_users,
        "unique_transaction_ids": unique_transaction_ids,
        "exact_duplicate_rows": exact_duplicates,
        "normalized_duplicate_rows": normalized_duplicates,
        "repeated_transaction_ids_after_deduplication": repeated_ids,
        "missing_amounts": missing_amounts,
        "non_numeric_amounts": non_numeric_amounts,
        "non_positive_amounts": non_positive_amounts,
        "missing_values": {
            column: int(count)
            for column, count
            in df.isna().sum().items()
        },
    }

    report_path = (
        REPORT_DIR
        / "dataset_analysis_summary.json"
    )

    with report_path.open(
        "w", encoding="utf-8"
    ) as file:

        json.dump(
            summary,
            file,
            indent=4,
        )

    print(f"Report saved: {report_path}")

    print_section("ANALYSIS COMPLETED SUCCESSFULLY")

    print("Original dataset remains unchanged.")
    print("No database records were inserted.")
    print("Reports generated successfully.")


# ==========================================
# PROGRAM ENTRY POINT
# ==========================================

if __name__ == "__main__":

    analyze_dataset()