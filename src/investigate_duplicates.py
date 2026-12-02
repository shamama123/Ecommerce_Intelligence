"""Investigate exact duplicate rows in the raw purchases file.

Exact duplicates are either genuine repeat purchases (the same item bought twice
on one day, as two separate lines) or export errors. This script gathers evidence
to decide which; it does not change any data.
"""
import sys
from pathlib import Path

import pandas as pd

RAW_PATH = Path("data/raw/amazon-purchases.csv")
CUSTOMER_COL = "Survey ResponseID"


def summarize(series: pd.Series) -> dict:
    """Mean, median and max of a numeric series, rounded for printing."""
    return series.describe()[["mean", "50%", "max"]].round(2).to_dict()


def main(path: Path = RAW_PATH) -> None:
    df = pd.read_csv(path, parse_dates=["Order Date"])
    dup_all = df[df.duplicated(keep=False)]
    extra = int(df.duplicated().sum())

    print("extra duplicate rows (beyond first copy):", extra)
    print("rows involved in a duplicate group:", len(dup_all))
    print(
        "customers with any duplicate:",
        dup_all[CUSTOMER_COL].nunique(),
        "of",
        df[CUSTOMER_COL].nunique(),
    )

    group_sizes = dup_all.groupby(list(df.columns), dropna=False).size()
    print("\ncopies per duplicate group:\n", group_sizes.value_counts().sort_index())

    per_customer = (
        df[df.duplicated()].groupby(CUSTOMER_COL).size().sort_values(ascending=False)
    )
    print("\ntop 5 customers by duplicate rows:\n", per_customer.head())
    print(
        "share of duplicates from top 10 customers: %.1f%%"
        % (100 * per_customer.head(10).sum() / extra)
    )

    print("\nquantity: duplicated vs all rows")
    print("duplicated:", summarize(dup_all["Quantity"]))
    print("all rows:  ", summarize(df["Quantity"]))

    print("\nprice: duplicated vs all rows")
    print("duplicated:", summarize(dup_all["Purchase Price Per Unit"]))
    print("all rows:  ", summarize(df["Purchase Price Per Unit"]))

    print("\ntop 8 categories among duplicates:\n", dup_all["Category"].value_counts().head(8))


if __name__ == "__main__":
    main(Path(sys.argv[1])) if len(sys.argv) > 1 else main()