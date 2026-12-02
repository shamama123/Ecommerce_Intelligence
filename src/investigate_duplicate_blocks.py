"""Examine large blocks of identical rows (10 or more copies) in the raw purchases file.

Exact duplicates were mostly pairs spread across many customers, which fits genuine
repeat purchases. A minority of groups have 10 or more copies, which could be bulk
buying (for example gift cards) or a recording artefact. This script describes those
blocks; it does not change any data.
"""
from pathlib import Path

import pandas as pd

RAW_PATH = Path("data/raw/amazon-purchases.csv")
CUSTOMER_COL = "Survey ResponseID"
BLOCK_THRESHOLD = 10


def main(path: Path = RAW_PATH) -> None:
    df = pd.read_csv(path, parse_dates=["Order Date"])
    dup_rows = df[df.duplicated(keep=False)]

    groups = dup_rows.groupby(list(df.columns), dropna=False).size().reset_index(name="copies")
    groups["extra_rows"] = groups["copies"] - 1
    big = groups[groups["copies"] >= BLOCK_THRESHOLD]

    print(f"duplicate groups: {len(groups)}; groups with >= {BLOCK_THRESHOLD} copies: {len(big)}")
    print(f"extra rows in large blocks: {big['extra_rows'].sum()} of {groups['extra_rows'].sum()}")
    print("customers with a large block:", big[CUSTOMER_COL].nunique())

    print("\nlargest 10 blocks:")
    cols = [CUSTOMER_COL, "Order Date", "Purchase Price Per Unit", "Quantity", "Category", "copies"]
    print(big.sort_values("copies", ascending=False)[cols].head(10).to_string(index=False))

    print("\nextra rows in large blocks by category (top 8):")
    print(big.groupby("Category", dropna=False)["extra_rows"].sum().sort_values(ascending=False).head(8))

    print("\nextra rows in large blocks by customer (top 5):")
    print(big.groupby(CUSTOMER_COL)["extra_rows"].sum().sort_values(ascending=False).head(5))

    print("\nlarge-block groups per order year:")
    print(big.groupby(big["Order Date"].dt.year).size())


if __name__ == "__main__":
    main()