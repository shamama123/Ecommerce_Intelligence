"""Add rhythm and spend features to the churn snapshots (D-019).

What: builds churn_model_table, the snapshots plus extra features computed only from
orders on or before each reference date. Each customer's orders are processed once with
cumulative sums and binary search, so every feature uses the past only.
Why: tests whether richer rhythm and spend features beat the 12 baseline features.
Objective: Objective 6 (feature engineering, no leakage).
"""
import sqlite3
import time
from pathlib import Path

import numpy as np
import pandas as pd

DB_PATH = Path("data/processed/commerce.db")


def to_days(values):
    """Calendar dates as whole days since 1970-01-01."""
    return pd.to_datetime(values).to_numpy().astype("datetime64[D]").astype("int64")


def features_for_customer(days, values, ref_days):
    """As-of features for one customer at each reference date; days are sorted."""
    gaps = np.diff(days).astype(float)
    max_gap = np.maximum.accumulate(gaps)
    mean_square = np.cumsum(gaps**2) / np.arange(1, len(gaps) + 1)
    cum_value = np.concatenate([[0.0], np.cumsum(values)])
    k = np.searchsorted(days, ref_days, side="right")  # orders on or before the date
    assert (k >= 2).all(), "a snapshot has fewer than two orders"
    i30 = np.searchsorted(days, ref_days - 30, side="right")
    i90 = np.searchsorted(days, ref_days - 90, side="right")
    i180 = np.searchsorted(days, ref_days - 180, side="right")
    return pd.DataFrame(
        {
            "max_gap_days": max_gap[k - 2],
            "mean_square_gap": mean_square[k - 2],
            "orders_30": k - i30,
            "revenue_90": cum_value[k] - cum_value[i90],
            "revenue_prev_90": cum_value[i90] - cum_value[i180],
            "last_gap_days": gaps[k - 2],
        }
    )


def build(conn):
    snapshots = pd.read_sql_query("SELECT * FROM churn_snapshots", conn)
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
    snapshots["ref_day"] = to_days(snapshots["ref_date"])
    parts = []
    for cid, group in snapshots.groupby("customer_id", sort=False):
        days, values = history[cid]
        part = features_for_customer(days, values, group["ref_day"].to_numpy())
        part.index = group.index
        parts.append(part)
    table = snapshots.drop(columns="ref_day").join(pd.concat(parts))
    table.to_sql("churn_model_table", conn, if_exists="replace", index=False)
    conn.commit()


def check(conn):
    """Recompute 200 random rows in pandas from the raw orders and compare."""
    table = pd.read_sql_query("SELECT * FROM churn_model_table", conn)
    snapshots = conn.execute("SELECT COUNT(*) FROM churn_snapshots").fetchone()[0]
    assert len(table) == snapshots, f"{len(table)} rows against {snapshots} snapshots"
    new_columns = [
        "max_gap_days",
        "mean_square_gap",
        "orders_30",
        "revenue_90",
        "revenue_prev_90",
        "last_gap_days",
    ]
    assert table[new_columns].notna().all().all()

    orders = pd.read_sql_query(
        "SELECT customer_id, order_date, order_value FROM orders",
        conn,
        parse_dates=["order_date"],
    )
    by_customer = {
        cid: grp.sort_values("order_date") for cid, grp in orders.groupby("customer_id")
    }
    day = pd.Timedelta(days=1)
    for row in table.sample(200, random_state=42).itertuples():
        ref = pd.Timestamp(row.ref_date)
        past = by_customer[row.customer_id]
        past = past[past["order_date"] <= ref]
        gaps = past["order_date"].diff().dt.days.dropna().to_numpy()
        assert np.isclose(gaps.max(), row.max_gap_days)
        assert np.isclose((gaps**2).mean(), row.mean_square_gap)
        assert np.isclose(gaps[-1], row.last_gap_days)
        assert (past["order_date"] > ref - 30 * day).sum() == row.orders_30
        last_90 = past[past["order_date"] > ref - 90 * day]["order_value"].sum()
        assert np.isclose(last_90, row.revenue_90)
        window = (past["order_date"] > ref - 180 * day) & (past["order_date"] <= ref - 90 * day)
        assert np.isclose(past[window]["order_value"].sum(), row.revenue_prev_90)
    print("spot check passed on 200 random rows (new features recomputed from raw orders)")


def main():
    start = time.time()
    with sqlite3.connect(DB_PATH) as conn:
        build(conn)
        print(f"built in {time.time() - start:.1f} seconds")
        check(conn)
        rows = conn.execute("SELECT COUNT(*) FROM churn_model_table").fetchone()[0]
    print(f"churn_model_table rows {rows:,}")


if __name__ == "__main__":
    main()
