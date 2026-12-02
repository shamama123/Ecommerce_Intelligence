"""Investigate the pattern of missing values in the raw purchases file.

State, title and category are each missing in about 4.7% of rows, with nearly
identical counts, which suggests they may be missing together. This script checks
whether missing values overlap, cluster in time or customers, or relate to price
or item type. It only reads data.
"""
from pathlib import Path

import pandas as pd

RAW_PATH = Path("data/raw/amazon-purchases.csv")
CUSTOMER_COL = "Survey ResponseID"
COLUMNS = {
    "Shipping Address State": "state",
    "Title": "title",
    "Category": "category",
    "ASIN/ISBN (Product Code)": "asin",
}


def main(path: Path = RAW_PATH) -> None:
    df = pd.read_csv(path, parse_dates=["Order Date"])
    df["year"] = df["Order Date"].dt.year
    df["line_value"] = df["Purchase Price Per Unit"] * df["Quantity"]
    miss = df[list(COLUMNS)].isna().rename(columns=COLUMNS)

    print("missing by column (rows and %):")
    print(pd.DataFrame({"rows": miss.sum(), "pct": (100 * miss.mean()).round(2)}).to_string())

    print("\nmissing patterns, True = missing (top 8):")
    print(miss.value_counts().head(8).to_string())

    print("\nmissing rate (%) by order year:")
    print((100 * miss.groupby(df["year"]).mean()).round(2).to_string())

    per_customer = miss["title"].groupby(df[CUSTOMER_COL]).agg(["sum", "mean"])
    print("\ncustomers with any missing title:", int((per_customer["sum"] > 0).sum()))
    print("customers with more than half of their rows missing a title:", int((per_customer["mean"] > 0.5).sum()))
    top10 = per_customer["sum"].sort_values(ascending=False).head(10).sum()
    print(f"share of missing-title rows held by the top 10 customers: {100 * top10 / miss['title'].sum():.1f}%")

    print("\nmedian price: title missing vs present")
    print(df.groupby(miss["title"])["Purchase Price Per Unit"].median().to_string())
    print(f"share of revenue in rows with a missing title: {100 * df.loc[miss['title'], 'line_value'].sum() / df['line_value'].sum():.1f}%")

    print("\ncategories of rows with a missing state but a known category (top 8):")
    print(df.loc[miss["state"] & ~miss["category"], "Category"].value_counts().head(8).to_string())

    print("\ncategories of rows with a missing product code (top 5):")
    print(df.loc[miss["asin"], "Category"].value_counts(dropna=False).head(5).to_string())


if __name__ == "__main__":
    main()