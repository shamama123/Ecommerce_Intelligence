"""Independent check: rebuild the customer summary in pandas and compare it with the SQL table.

Why: two implementations of the same definition (SQL and pandas) that agree on every
customer are strong evidence that the definition was coded as intended. Both read the
observation window end from src/config.py (decision D-010).

Objective: Objective 1 (reliable, verified data foundation).
"""
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

from src.config import OBSERVATION_END

CLEAN_PATH = Path("data/processed/purchases_clean.parquet")
DB_PATH = Path("data/processed/commerce.db")
CUTOFF = pd.Timestamp(OBSERVATION_END)


def customer_summary_pandas(df: pd.DataFrame) -> pd.DataFrame:
    window = df[df["order_date"] <= CUTOFF]
    orders = window.groupby(["customer_id", "order_date"], as_index=False).agg(
        order_value=("line_value", "sum"),
        lines=("line_value", "size"),
    )
    return (
        orders.groupby("customer_id")
        .agg(
            orders=("order_date", "size"),
            purchase_lines=("lines", "sum"),
            revenue=("order_value", "sum"),
            first_order=("order_date", "min"),
            last_order=("order_date", "max"),
        )
        .reset_index()
    )


def load_sql_table(db_path: Path = DB_PATH) -> pd.DataFrame:
    with closing(sqlite3.connect(db_path)) as conn:
        return pd.read_sql_query(
            "SELECT * FROM customer_summary", conn, parse_dates=["first_order", "last_order"]
        )


def main() -> None:
    expected = customer_summary_pandas(pd.read_parquet(CLEAN_PATH))
    actual = load_sql_table()
    merged = expected.merge(
        actual, on="customer_id", how="outer", suffixes=("_pd", "_sql"),
        indicator=True, validate="one_to_one",
    )
    both = merged[merged["_merge"] == "both"]

    problems = {
        "customers on one side only": int((merged["_merge"] != "both").sum()),
        "orders differ": int((both["orders_pd"] != both["orders_sql"]).sum()),
        "purchase lines differ": int((both["purchase_lines_pd"] != both["purchase_lines_sql"]).sum()),
        "revenue differs by more than 0.01": int(((both["revenue_pd"] - both["revenue_sql"]).abs() > 0.01).sum()),
        "first order differs": int((both["first_order_pd"] != both["first_order_sql"]).sum()),
        "last order differs": int((both["last_order_pd"] != both["last_order_sql"]).sum()),
    }
    print(f"customers compared: {len(both):,}")
    for name, count in problems.items():
        print(f"{name:<36} {count}")
    assert not any(problems.values()), "SQL and pandas disagree"
    print("SQL and pandas agree for every customer")


if __name__ == "__main__":
    main()