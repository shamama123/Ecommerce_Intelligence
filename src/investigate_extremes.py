"""Investigate extreme prices, quantities and line values in the raw purchases file.

The profile showed prices from 0.01 to 6,398.95 and quantities up to 339. This script
checks whether those rows look genuine (a plausible item at a plausible price or bulk
size) or like errors (placeholder prices, odd quantities). It only reads data.
"""
from pathlib import Path

import pandas as pd

RAW_PATH = Path("data/raw/amazon-purchases.csv")
PRICE_COL = "Purchase Price Per Unit"
QTY_COL = "Quantity"
SHOW_COLS = ["Order Date", PRICE_COL, QTY_COL, "Category", "Title"]


def shorten_titles(df: pd.DataFrame, width: int = 60) -> pd.DataFrame:
    """Return a copy with product titles cut to a readable width."""
    out = df.copy()
    out["Title"] = out["Title"].fillna("").str.slice(0, width)
    return out


def main(path: Path = RAW_PATH) -> None:
    df = pd.read_csv(path, parse_dates=["Order Date"])
    df["line_value"] = df[PRICE_COL] * df[QTY_COL]

    print("price quantiles:")
    print(df[PRICE_COL].quantile([0.001, 0.01, 0.5, 0.99, 0.999]).round(2).to_string())
    print("\nrows priced below 1.00:", int((df[PRICE_COL] < 1).sum()))
    print("rows priced 0.10 or less:", int((df[PRICE_COL] <= 0.10).sum()))
    print("\ncategories among rows priced 0.10 or less (top 8):")
    print(df.loc[df[PRICE_COL] <= 0.10, "Category"].value_counts(dropna=False).head(8).to_string())

    print("\n10 highest prices:")
    print(shorten_titles(df.nlargest(10, PRICE_COL)[SHOW_COLS]).to_string(index=False))

    print("\nshare of rows (%) with quantity of at least:")
    for k in (2, 5, 10, 50):
        print(f"  {k}: {100 * (df[QTY_COL] >= k).mean():.3f}")

    print("\n10 largest quantities:")
    cols = SHOW_COLS + ["line_value"]
    print(shorten_titles(df.nlargest(10, QTY_COL)[cols]).to_string(index=False))

    print("\n10 largest line values (price x quantity):")
    print(shorten_titles(df.nlargest(10, "line_value")[cols]).to_string(index=False))

    top_n = int(len(df) * 0.001)
    top_share = 100 * df["line_value"].nlargest(top_n).sum() / df["line_value"].sum()
    print(f"\nshare of total revenue from the top 0.1% of lines ({top_n} rows): {top_share:.1f}%")


if __name__ == "__main__":
    main()