"""Explore the distribution of customer-level KPIs (orders, revenue, order value, activity span)."""
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

DB_PATH = Path("data/processed/commerce.db")
QUANTILES = [0.05, 0.25, 0.5, 0.75, 0.95, 0.99]


def load_customers(db_path: Path = DB_PATH) -> pd.DataFrame:
    with closing(sqlite3.connect(db_path)) as conn:
        return pd.read_sql_query("SELECT * FROM customer_summary", conn)


def describe_distribution(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Mean, quantiles and skewness: a mean far above the median signals a long right tail."""
    summary = df[columns].quantile(QUANTILES).T
    summary.insert(0, "mean", df[columns].mean())
    summary["skew"] = df[columns].skew()
    return summary.round(2)


def revenue_concentration(df: pd.DataFrame, shares=(0.01, 0.05, 0.10, 0.20, 0.50)) -> pd.Series:
    """Share of total revenue held by the top x% of customers."""
    ordered = df["revenue"].sort_values(ascending=False).reset_index(drop=True)
    total = ordered.sum()
    return pd.Series(
        {f"top {int(s * 100)}% of customers": round(ordered.head(int(len(ordered) * s)).sum() / total * 100, 1)
         for s in shares},
        name="share of revenue, %",
    )


def main() -> None:
    customers = load_customers()
    columns = ["orders", "revenue", "avg_order_value", "active_span_days"]
    with pd.option_context("display.width", 200, "display.max_columns", None):
        print(describe_distribution(customers, columns))
        print()
        print(revenue_concentration(customers))


if __name__ == "__main__":
    main()