
from pathlib import Path
from decimal import Decimal, InvalidOperation
from datetime import date
from collections import Counter
import json
import re

import pandas as pd


# ==========================================
# 1. PROJECT PATHS
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_PATH = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "budgetwise_finance_dataset.csv"
)

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORT_DIR = PROJECT_ROOT / "data" / "reports"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# 2. CONFIGURATION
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

MISSING_TOKENS = {
    "", "nan", "none", "null", "n/a", "na"
}

MAX_AMOUNT = Decimal("999999999999.99")

# Review threshold only.
# Not an automatic rejection rule.
LARGE_AMOUNT_THRESHOLD = Decimal("1000000")

# Do not assume the order of ambiguous dates.
# Change only after verifying dataset conventions.
DATE_ORDER = None

# Do not guess the century of two-digit years.
TWO_DIGIT_YEAR_BASE = None


# ==========================================
# 3. CATEGORY MAPPING
# ==========================================

CATEGORY_MAP = {
    "food": "Food",
    "foods": "Food",
    "fod": "Food",
    "foodd": "Food",

    "rent": "Rent",
    "rentt": "Rent",
    "rnt": "Rent",

    "travel": "Travel",
    "traval": "Travel",
    "travl": "Travel",

    "entertainment": "Entertainment",
    "entertain": "Entertainment",
    "entrtnmnt": "Entertainment",

    "utilities": "Utilities",
    "utility": "Utilities",
    "utilties": "Utilities",
    "utlities": "Utilities",

    "education": "Education",
    "educaton": "Education",
    "edu": "Education",

    "health": "Health",
    "helth": "Health",

    "saving": "Savings",
    "savings": "Savings",

    "others": "Others",
    "other": "Others",
    "misc": "Others",

    "salary": "Salary",
    "freelance": "Freelance",
    "investment": "Investment",
    "bonus": "Bonus",
}


# ==========================================
# 4. PAYMENT MODE MAPPING
# ==========================================

PAYMENT_MAP = {
    "upi": "UPI",

    "card": "Card",
    "crd": "Card",

    "cash": "Cash",
    "csh": "Cash",

    "bank transfer": "Bank Transfer",
    "banktransfer": "Bank Transfer",
    "bank transfr": "Bank Transfer",
}


# ==========================================
# 5. GENERAL TEXT CLEANING
# ==========================================

def clean_text(value):

    if pd.isna(value):
        return None

    value = str(value).strip()

    if value.lower() in MISSING_TOKENS:
        return None

    return value


def clean_category(value):

    value = clean_text(value)

    if value is None:
        return "Uncategorized"

    return CATEGORY_MAP.get(
        value.lower(),
        value,
    )


def clean_payment_mode(value):

    value = clean_text(value)

    if value is None:
        return None

    normalized = value.lower()
    normalized = normalized.replace("_", " ")
    normalized = " ".join(normalized.split())

    return PAYMENT_MAP.get(
        normalized,
        value,
    )


# ==========================================
# 6. FINANCIAL AMOUNT CLEANING
# ==========================================

def clean_amount(value):

    value = clean_text(value)

    if value is None:
        return None, "missing_amount"

    # Reject unsupported or unverified currency.
    if re.search(
        r"[$€£¥]|\b(?:USD|EUR|GBP|JPY)\b",
        value,
        flags=re.IGNORECASE,
    ):
        return None, "unverified_currency"

    # Remove recognized INR prefixes.
    value = re.sub(
        r"^(?:₹|Rs\.?|INR)\s*",
        "",
        value,
        flags=re.IGNORECASE,
    )

    # Remove recognized INR suffixes.
    value = re.sub(
        r"\s*(?:INR|Rs\.?|₹)$",
        "",
        value,
        flags=re.IGNORECASE,
    )

    value = value.strip()

    # Validate comma grouping before removing commas.
    if "," in value:

        western_pattern = (
            r"[+-]?\d{1,3}(?:,\d{3})+"
            r"(?:\.\d+)?"
        )

        indian_pattern = (
            r"[+-]?\d{1,2}(?:,\d{2})*,\d{3}"
            r"(?:\.\d+)?"
        )

        if not (
            re.fullmatch(western_pattern, value)
            or re.fullmatch(indian_pattern, value)
        ):
            return None, "invalid_amount_format"

        value = value.replace(",", "")

    if not re.fullmatch(
        r"[+-]?\d+(?:\.\d+)?",
        value,
    ):
        return None, "invalid_amount_format"

    try:

        amount = Decimal(value)

        if not amount.is_finite():
            return None, "non_finite_amount"

        if amount <= 0:
            return None, "non_positive_amount"

        if amount > MAX_AMOUNT:
            return None, "amount_exceeds_database_limit"

        if amount != amount.quantize(Decimal("0.01")):
            return None, "excess_decimal_precision"

        amount = amount.quantize(Decimal("0.01"))

        return amount, None

    except InvalidOperation:

        return None, "invalid_amount"


# ==========================================
# 7. DATE CLEANING
# ==========================================

def create_valid_date(year, month, day):

    try:
        return date(year, month, day)
    except ValueError:
        return None


def clean_date(value):

    value = clean_text(value)

    if value is None:
        return None, "missing_date"

    # ISO format: YYYY-MM-DD
    iso_match = re.fullmatch(
        r"(\d{4})-(\d{2})-(\d{2})",
        value,
    )

    if iso_match:

        year, month, day = map(
            int, iso_match.groups()
        )

        result = create_valid_date(
            year, month, day
        )

        if result is None:
            return None, "invalid_date"

        return result.isoformat(), None

    # Other observed date formats.
    match = re.fullmatch(
        r"(\d{2})([-/])(\d{2})\2(\d{2}|\d{4})",
        value,
    )

    if not match:
        return None, "unsupported_date_format"

    first = int(match.group(1))
    second = int(match.group(3))
    year_text = match.group(4)

    if len(year_text) == 2:

        if TWO_DIGIT_YEAR_BASE is None:
            return None, "unverified_two_digit_year"

        year = TWO_DIGIT_YEAR_BASE + int(year_text)

    else:

        year = int(year_text)

    dmy = create_valid_date(
        year, second, first
    )

    mdy = create_valid_date(
        year, first, second
    )

    if DATE_ORDER == "DMY":

        result = dmy

    elif DATE_ORDER == "MDY":

        result = mdy

    else:

        if dmy and mdy and dmy != mdy:
            return None, "ambiguous_date"

        result = dmy or mdy

    if result is None:
        return None, "invalid_date"

    return result.isoformat(), None


# ==========================================
# 8. LOAD ORIGINAL DATASET
# ==========================================

def load_dataset():

    if not RAW_PATH.is_file():
        raise FileNotFoundError(
            f"Dataset not found: {RAW_PATH}"
        )

    df = pd.read_csv(
        RAW_PATH,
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
            f"Missing columns: {missing_columns}"
        )

    return df[EXPECTED_COLUMNS].copy()


# ==========================================
# 9. MAIN DATA CLEANING PROCESS
# ==========================================

def clean_dataset():

    raw_df = load_dataset()

    total_rows = len(raw_df)

    accepted = []
    rejected = []

    rejection_counts = Counter()
    correction_counts = Counter()

    def reject(record, reasons):

        output = record.copy()

        output["rejection_reason"] = "; ".join(
            sorted(set(reasons))
        )

        rejected.append(output)

        for reason in set(reasons):
            rejection_counts[reason] += 1

    # --------------------------------------
    # Remove exact duplicate rows
    # --------------------------------------

    duplicate_mask = raw_df.duplicated(
        keep="first"
    )

    exact_duplicate_count = int(
        duplicate_mask.sum()
    )

    for index, row in raw_df.iterrows():

        if duplicate_mask.loc[index]:

            record = row.to_dict()
            record["source_record_number"] = int(index) + 1

            reject(
                record,
                ["exact_duplicate"],
            )

    unique_df = raw_df.loc[
        ~duplicate_mask
    ].copy()

    # --------------------------------------
    # Clean and validate individual records
    # --------------------------------------

    candidates = []

    for index, row in unique_df.iterrows():

        original = row.to_dict()

        original["source_record_number"] = (
            int(index) + 1
        )

        reasons = []
        review_flags = []

        transaction_id = clean_text(
            row["transaction_id"]
        )

        user_id = clean_text(
            row["user_id"]
        )

        transaction_type = clean_text(
            row["transaction_type"]
        )

        if transaction_type:
            transaction_type = transaction_type.lower()

        if not transaction_id:
            reasons.append("missing_transaction_id")

        elif len(transaction_id) > 255:
            reasons.append("transaction_id_too_long")

        if not user_id:
            reasons.append("missing_user_id")

        if transaction_type not in {
            "income", "expense"
        }:
            reasons.append("invalid_transaction_type")

        amount, amount_error = clean_amount(
            row["amount"]
        )

        if amount_error:
            reasons.append(amount_error)

        transaction_date, date_error = clean_date(
            row["date"]
        )

        if date_error:
            reasons.append(date_error)

        category = clean_category(
            row["category"]
        )

        payment_mode = clean_payment_mode(
            row["payment_mode"]
        )

        location = clean_text(
            row["location"]
        )

        notes = clean_text(
            row["notes"]
        )

        if len(category) > 100:
            reasons.append("category_too_long")

        if payment_mode and len(payment_mode) > 50:
            reasons.append("payment_mode_too_long")

        if location and len(location) > 255:
            reasons.append("location_too_long")

        if reasons:

            reject(original, reasons)
            continue

        # Track unusual amounts without deleting them.
        if amount >= LARGE_AMOUNT_THRESHOLD:
            review_flags.append("large_amount")

        if category == "Uncategorized":
            review_flags.append("missing_category")

        original_category = clean_text(
            row["category"]
        )

        if original_category != category:
            correction_counts["category_standardized"] += 1

        if clean_text(row["payment_mode"]) != payment_mode:
            correction_counts["payment_mode_standardized"] += 1

        if clean_text(row["date"]) != transaction_date:
            correction_counts["date_standardized"] += 1

        if clean_text(row["amount"]) != str(amount):
            correction_counts["amount_standardized"] += 1

        cleaned_record = {
            "transaction_id": transaction_id,
            "user_id": user_id,
            "date": transaction_date,
            "transaction_type": transaction_type,
            "category": category,
            "amount": str(amount),
            "payment_mode": payment_mode,
            "location": location,
            "notes": notes,
            "source": "dataset",
            "source_record_number": int(index) + 1,
            "review_flags": "; ".join(review_flags),
        }

        candidates.append({
            "original": original,
            "cleaned": cleaned_record,
        })

    # --------------------------------------
    # Handle repeated transaction identities
    # --------------------------------------

    identity_groups = {}

    for item in candidates:

        record = item["cleaned"]

        identity = (
            record["user_id"],
            record["transaction_id"],
        )

        identity_groups.setdefault(
            identity, []
        ).append(item)

    # Also track invalid rows with the same identity.
    invalid_identities = set()

    for record in rejected:

        if record["rejection_reason"] == "exact_duplicate":
            continue

        user_id = clean_text(record["user_id"])
        transaction_id = clean_text(
            record["transaction_id"]
        )

        if user_id and transaction_id:
            invalid_identities.add(
                (user_id, transaction_id)
            )

    comparison_columns = [
        "user_id",
        "transaction_id",
        "date",
        "transaction_type",
        "category",
        "amount",
        "payment_mode",
        "location",
        "notes",
    ]

    for identity, items in identity_groups.items():

        if identity in invalid_identities:

            for item in items:

                reject(
                    item["original"],
                    ["identity_has_invalid_record"],
                )

            continue

        signatures = {
            tuple(
                item["cleaned"][column]
                for column in comparison_columns
            )
            for item in items
        }

        if len(signatures) > 1:

            for item in items:

                reject(
                    item["original"],
                    ["conflicting_transaction_id"],
                )

            continue

        accepted.append(
            items[0]["cleaned"]
        )

        for item in items[1:]:

            reject(
                item["original"],
                ["normalized_duplicate"],
            )

    # --------------------------------------
    # Create output dataframes
    # --------------------------------------

    cleaned_columns = EXPECTED_COLUMNS + [
        "source",
        "source_record_number",
        "review_flags",
    ]

    rejected_columns = EXPECTED_COLUMNS + [
        "source_record_number",
        "rejection_reason",
    ]

    cleaned_df = pd.DataFrame(
        accepted,
        columns=cleaned_columns,
    )

    rejected_df = pd.DataFrame(
        rejected,
        columns=rejected_columns,
    )

    cleaned_df = cleaned_df.sort_values(
        "source_record_number"
    )

    rejected_df = rejected_df.sort_values(
        "source_record_number"
    )

    # --------------------------------------
    # Final integrity checks
    # --------------------------------------

    if len(cleaned_df) + len(rejected_df) != total_rows:

        raise RuntimeError(
            "Record reconciliation failed."
        )

    all_record_numbers = (
        cleaned_df["source_record_number"].tolist()
        + rejected_df["source_record_number"].tolist()
    )

    if sorted(all_record_numbers) != list(
        range(1, total_rows + 1)
    ):

        raise RuntimeError(
            "Source record tracking failed."
        )

    if cleaned_df.duplicated(
        subset=["user_id", "transaction_id"]
    ).any():

        raise RuntimeError(
            "Duplicate transaction identities remain."
        )

    # --------------------------------------
    # Save processed datasets
    # --------------------------------------

    cleaned_df.to_csv(
        PROCESSED_DIR / "cleaned_transactions.csv",
        index=False,
        encoding="utf-8-sig",
    )

    rejected_df.to_csv(
        PROCESSED_DIR / "rejected_transactions.csv",
        index=False,
        encoding="utf-8-sig",
    )

    # --------------------------------------
    # Generate cleaning summary
    # --------------------------------------

    accepted_count = len(cleaned_df)
    rejected_count = len(rejected_df)

    retention_rate = (
        accepted_count / total_rows * 100
        if total_rows else 0
    )

    summary = {
        "original_rows": total_rows,
        "exact_duplicate_rows": exact_duplicate_count,
        "cleaned_rows": accepted_count,
        "rejected_rows": rejected_count,
        "retention_percentage": round(retention_rate, 2),
        "cleaned_unique_users": int(
            cleaned_df["user_id"].nunique()
        ),
        "income_records": int(
            (cleaned_df["transaction_type"] == "income").sum()
        ),
        "expense_records": int(
            (cleaned_df["transaction_type"] == "expense").sum()
        ),
        "large_amount_review_records": int(
            cleaned_df["review_flags"]
            .str.contains("large_amount", na=False)
            .sum()
        ),
        "rejection_reasons": dict(rejection_counts),
        "corrections_before_identity_filter": dict(
            correction_counts
        ),
        "date_order": DATE_ORDER,
        "two_digit_year_base": TWO_DIGIT_YEAR_BASE,
        "record_reconciliation_passed": True,
    }

    with (
        REPORT_DIR / "cleaning_summary.json"
    ).open("w", encoding="utf-8") as file:

        json.dump(summary, file, indent=4)

    # --------------------------------------
    # Generate before-and-after quality report
    # --------------------------------------

    quality_report = pd.DataFrame([
        {
            "metric": "Total records",
            "before": total_rows,
            "after": accepted_count,
        },
        {
            "metric": "Exact duplicate rows",
            "before": exact_duplicate_count,
            "after": 0,
        },
        {
            "metric": "Missing amounts",
            "before": sum(
                clean_text(v) is None
                for v in raw_df["amount"]
            ),
            "after": int(
                cleaned_df["amount"].isna().sum()
            ),
        },
        {
            "metric": "Missing dates",
            "before": sum(
                clean_text(v) is None
                for v in raw_df["date"]
            ),
            "after": int(
                cleaned_df["date"].isna().sum()
            ),
        },
        {
            "metric": "Missing categories",
            "before": sum(
                clean_text(v) is None
                for v in raw_df["category"]
            ),
            "after": int(
                cleaned_df["category"].isna().sum()
            ),
        },
        {
            "metric": "Unique users",
            "before": int(
                raw_df["user_id"].nunique()
            ),
            "after": int(
                cleaned_df["user_id"].nunique()
            ),
        },
    ])

    quality_report.to_csv(
        REPORT_DIR / "data_quality_report.csv",
        index=False,
    )

    # --------------------------------------
    # Display results
    # --------------------------------------

    print("\n" + "=" * 65)
    print("SMARTLENDEN - DATA CLEANING SUMMARY")
    print("=" * 65)

    print(json.dumps(summary, indent=4))

    print("\nBEFORE AND AFTER COMPARISON")
    print(quality_report.to_string(index=False))

    print("\nREJECTION REASONS")

    for reason, count in rejection_counts.most_common():
        print(f"{reason}: {count}")

    print("\n" + "=" * 65)
    print("DATA CLEANING COMPLETED SUCCESSFULLY")
    print("=" * 65)

    print("Original dataset remains unchanged.")
    print("All source records accounted for.")
    print("No financial amounts fabricated.")
    print("No database records inserted.")
    print("Cleaned and rejected datasets generated.")


# ==========================================
# 10. PROGRAM ENTRY POINT
# ==========================================

if __name__ == "__main__":
    clean_dataset()
