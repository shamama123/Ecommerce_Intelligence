"""Measure how much duplicates and gift cards change the headline numbers.

Compares four versions of the data: all rows, exact duplicates removed, gift cards
removed, and both removed. An order is approximated as one customer on one date,
because the file has no order ID. This script only reads data.
"""
from pathlib import Path

import pandas as pd

RAW_PATH = Path("data/raw/amazon-purchases.csv")
CUSTOMER_COL = "Survey ResponseID"
DATE_COL = "Order Date"


def is_gift_card(category: pd.Series) -> pd.Series:
    """True for any category whose name contains GIFT_CARD (missing categories are False)."""
    return category.fillna("").str.contains("GIFT_CARD")


def headline_numbers(df: pd.DataFrame) -> dict:
    """Revenue, line count, order count and average order value for one version of the data."""
    revenue = (df["Purchase Price Per Unit"] * df["Quantity"]).sum()
    orders = df.groupby([CUSTOMER_COL, DATE_COL]).ngroups
    return {
        "rows": len(df),
        "revenue": round(revenue),
        "orders (customer-day)": orders,
        "avg order value": round(revenue / orders, 2),
        "orders per customer": round(orders / df[CUSTOMER_COL].nunique(), 1),
    }


def main(path: Path = RAW_PATH) -> None:
    df = pd.read_csv(path, parse_dates=[DATE_COL])
    no_dups = df.drop_duplicates()
    no_gift = df[~is_gift_card(df["Category"])]
    neither = no_dups[~is_gift_card(no_dups["Category"])]

    table = pd.DataFrame(
        {
            "all rows": headline_numbers(df),
            "duplicates removed": headline_numbers(no_dups),
            "gift cards removed": headline_numbers(no_gift),
            "both removed": headline_numbers(neither),
        }
    )
    print(table.to_string())

    print("\nchange versus all rows (%):")
    print((100 * (table.sub(table["all rows"], axis=0)).div(table["all rows"], axis=0)).round(1).to_string())


if __name__ == "__main__":
    main()