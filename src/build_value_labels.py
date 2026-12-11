"""Add next-365-day value labels to the churn snapshots.

What: builds value_labels, the orders and revenue each customer places in the 365 days after each reference date.
Why: the target for predictive Customer Lifetime Value; the features stay in churn_model_table.
Objective: Objective 5 (predictive CLV); future only for the label, past only for the features.
"""
import sqlite3

import numpy as np
import pandas as pd

from src.build_gap_features import DB_PATH, to_days

HORIZON_DAYS = 365
LAST_DATA_DAY = "2022-10-31"  # D-010 cutoff: no label window may reach past it


def labels_for_customer(days, values, ref_days):
    """Orders and revenue in the 365 days after each reference date; days are sorted."""
    cum_value = np.concatenate([[0.0], np.cumsum(values)])
    start = np.searchsorted(days, ref_days, side="right")  # orders on or before the date
    end = np.searchsorted(days, ref_days + HORIZON_DAYS, side="right")
    return pd.DataFrame({
        "orders_next_365": end - start,
        "revenue_next_365": cum_value[end] - cum_value[start],
    })


def build(conn):
    snapshots = pd.read_sql_query("SELECT customer_id, ref_date FROM churn_snapshots", conn)
    snapshots["ref_day"] = to_days(snapshots["ref_date"])
    snapshots = snapshots[snapshots["ref_day"] + HORIZON_DAYS <= to_days([LAST_DATA_DAY])[0]]
    orders = pd.read_sql_query(
        "SELECT customer_id, order_date, order_value FROM orders "
        "ORDER BY customer_id, order_date",
        conn,
    )
    orders["day"] = to_days(orders["order_date"])
    orders["order_value"] = orders["order_value"].fillna(0.0).astype(float)
    history = {
        cid: (g["day"].to_numpy(), g["order_value"].to_numpy())
        for cid, g in orders.groupby("customer_id")
    }
    parts = []
    for cid, group in snapshots.groupby("customer_id", sort=False):
        days, values = history[cid]
        part = labels_for_customer(days, values, group["ref_day"].to_numpy())
        part.index = group.index
        parts.append(part)
    table = snapshots.drop(columns="ref_day").join(pd.concat(parts))
    table.to_sql("value_labels", conn, if_exists="replace", index=False)
    conn.commit()
    return table


def check(conn, n=200):
    """Recompute random labels with plain pandas masks and compare."""
    table = pd.read_sql_query("SELECT * FROM value_labels", conn).sample(n, random_state=0)
    orders = pd.read_sql_query("SELECT customer_id, order_date, order_value FROM orders", conn)
    orders["order_date"] = pd.to_datetime(orders["order_date"])
    by_customer = {cid: g for cid, g in orders.groupby("customer_id")}
    for row in table.itertuples():
        g = by_customer[row.customer_id]
        ref = pd.Timestamp(row.ref_date)
        window = g[(g["order_date"] > ref) & (g["order_date"] <= ref + pd.Timedelta(days=HORIZON_DAYS))]
        assert len(window) == row.orders_next_365
        assert abs(window["order_value"].fillna(0).sum() - row.revenue_next_365) < 1e-6
    print(f"spot check passed on {n} rows")


def main():
    with sqlite3.connect(DB_PATH) as conn:
        table = build(conn)
        check(conn)
    print(f"value_labels rows {len(table):,}, refs {table['ref_date'].min()} to {table['ref_date'].max()}")
    print(table[["orders_next_365", "revenue_next_365"]].describe().round(1))
    print(f"zero-revenue rows {(table['revenue_next_365'] == 0).mean():.4f}")


if __name__ == "__main__":
    main()
