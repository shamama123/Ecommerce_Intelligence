"""Cleaning pipeline for the Open E-commerce 1.0 purchases file.

Reads the raw file (never modified), applies the decisions recorded in DECISIONS.md,
and writes an analysis-ready file. Duplicates (D-006), extreme prices and quantities
(D-008) and missing values (D-009) are kept, so very few rows are removed.
"""
from pathlib import Path

import pandas as pd

RAW_PATH = Path("data/raw/amazon-purchases.csv")
CLEAN_PATH = Path("data/processed/purchases_clean.parquet")
LAST_VALID_DATE = pd.Timestamp("2023-12-31")  # D-002: drops the single 2024-dated record
UNKNOWN = "UNKNOWN"  # D-009: explicit label for missing category and state

COLUMN_MAP = {
    "Order Date": "order_date",
    "Purchase Price Per Unit": "unit_price",
    "Quantity": "quantity",
    "Shipping Address State": "shipping_state",
    "Title": "title",
    "ASIN/ISBN (Product Code)": "product_code",
    "Category": "category",
    "Survey ResponseID": "customer_id",
}


def load_raw(path: Path = RAW_PATH) -> pd.DataFrame:
    """Read the raw purchases file with order dates parsed."""
    return pd.read_csv(path, parse_dates=["Order Date"])


def rename_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Rename columns to lowercase names with underscores."""
    return df.rename(columns=COLUMN_MAP)


def validate(df: pd.DataFrame) -> pd.DataFrame:
    """Stop with a clear message if basic data rules are broken; otherwise return df."""
    problems = []
    if df["order_date"].isna().any():
        problems.append("missing order dates")
    if df["customer_id"].isna().any():
        problems.append("missing customer ids")
    if (df["unit_price"] <= 0).any():
        problems.append("prices that are not above zero")
    if ((df["quantity"] < 1) | (df["quantity"] % 1 != 0)).any():
        problems.append("quantities that are not whole numbers of at least 1")
    if problems:
        raise ValueError("Data validation failed: " + "; ".join(problems))
    return df


def drop_out_of_window(df: pd.DataFrame) -> pd.DataFrame:
    """D-002: remove rows dated after LAST_VALID_DATE."""
    return df[df["order_date"] <= LAST_VALID_DATE].copy()


def set_types(df: pd.DataFrame) -> pd.DataFrame:
    """Store quantity as a whole number (validate has already checked it is one)."""
    return df.assign(quantity=df["quantity"].astype("int64"))


def add_line_value(df: pd.DataFrame) -> pd.DataFrame:
    """Add the money value of each line: unit price times quantity."""
    return df.assign(line_value=df["unit_price"] * df["quantity"])


def flag_gift_cards(df: pd.DataFrame) -> pd.DataFrame:
    """D-007: flag rows whose category name contains GIFT_CARD."""
    return df.assign(is_gift_card=df["category"].fillna("").str.contains("GIFT_CARD"))


def label_unknowns(df: pd.DataFrame) -> pd.DataFrame:
    """D-009: show missing category and state as UNKNOWN. Titles are left as they are."""
    return df.assign(
        category=df["category"].fillna(UNKNOWN),
        shipping_state=df["shipping_state"].fillna(UNKNOWN),
    )


def clean(raw: pd.DataFrame) -> pd.DataFrame:
    """Apply all cleaning steps in order and return the analysis-ready table."""
    return (
        raw.pipe(rename_columns)
        .pipe(validate)
        .pipe(drop_out_of_window)
        .pipe(set_types)
        .pipe(add_line_value)
        .pipe(flag_gift_cards)
        .pipe(label_unknowns)
        .sort_values(["customer_id", "order_date"], kind="stable")
        .reset_index(drop=True)
    )


def main(raw_path: Path = RAW_PATH, clean_path: Path = CLEAN_PATH) -> None:
    raw = load_raw(raw_path)
    cleaned = clean(raw)
    clean_path.parent.mkdir(parents=True, exist_ok=True)
    cleaned.to_parquet(clean_path, index=False)
    print(f"rows in raw file:    {len(raw):,}")
    print(f"rows in clean file:  {len(cleaned):,}")
    print(f"rows removed:        {len(raw) - len(cleaned):,}")
    print(f"gift-card rows:      {int(cleaned['is_gift_card'].sum()):,}")
    print(f"written to:          {clean_path}")


if __name__ == "__main__":
    main()