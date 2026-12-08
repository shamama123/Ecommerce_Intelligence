"""Build the churn snapshot table: one row per (customer, monthly reference date).

What: for each reference date, features from orders on or before that date and a label
from the 90 days after it (D-017). Customers need at least 3 prior orders.
Why: gives the models many examples, built so features never see the label window.
Objective: Objective 4 (churn definition) and Objective 6 (churn prediction).

Usage:
    python -m src.build_churn_dataset        # all reference dates
    python -m src.build_churn_dataset 2      # only the latest 2 (timing test)
"""
import sqlite3
import sys
import time
from pathlib import Path

import pandas as pd

from src.config import OBSERVATION_END

DB_PATH = Path("data/processed/commerce.db")
FIRST_REFERENCE = "2019-01-01"
LAST_REFERENCE = "2022-08-01"
HORIZON = "+90 days"
MIN_PRIOR_ORDERS = 3

SNAPSHOT_SQL = """
CREATE TABLE churn_snapshots AS
WITH features AS (
    SELECT o.customer_id,
           r.ref_date,
           COUNT(*) AS n_orders,
           julianday(r.ref_date) - julianday(MAX(o.order_date)) AS recency_days,
           julianday(r.ref_date) - julianday(MIN(o.order_date)) AS tenure_days,
           SUM(o.order_date > date(r.ref_date, '-90 days')) AS orders_90,
           SUM(o.order_date > date(r.ref_date, '-180 days')
               AND o.order_date <= date(r.ref_date, '-90 days')) AS orders_prev_90,
           SUM(o.order_date > date(r.ref_date, '-365 days')) AS orders_365,
           SUM(CASE WHEN o.order_date > date(r.ref_date, '-365 days')
                    THEN o.order_value ELSE 0 END) AS revenue_365
    FROM ref_dates AS r
    JOIN orders AS o ON o.order_date <= r.ref_date
    GROUP BY o.customer_id, r.ref_date
    HAVING COUNT(*) >= :min_orders
),
future AS (
    SELECT o.customer_id, r.ref_date, 1 AS ordered_after
    FROM ref_dates AS r
    JOIN orders AS o
      ON o.order_date > r.ref_date AND o.order_date <= date(r.ref_date, :horizon)
    GROUP BY o.customer_id, r.ref_date
)
SELECT f.*,
       f.tenure_days / (f.n_orders - 1) AS avg_gap_days,
       1 - COALESCE(u.ordered_after, 0) AS churned
FROM features AS f
LEFT JOIN future AS u
  ON u.customer_id = f.customer_id AND u.ref_date = f.ref_date
"""


def build(conn, n_latest=None):
    refs = pd.date_range(FIRST_REFERENCE, LAST_REFERENCE, freq="MS")
    if n_latest:
        refs = refs[-n_latest:]
    label_end = refs.max() + pd.Timedelta(days=90)
    assert label_end <= pd.Timestamp(OBSERVATION_END), "label window passes the data end"

    conn.execute("DROP TABLE IF EXISTS ref_dates")
    conn.execute("CREATE TABLE ref_dates (ref_date TEXT PRIMARY KEY)")
    conn.executemany(
        "INSERT INTO ref_dates VALUES (?)", [(d.strftime("%Y-%m-%d"),) for d in refs]
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_orders_date ON orders(order_date)")
    conn.execute("DROP TABLE IF EXISTS churn_snapshots")
    conn.execute(SNAPSHOT_SQL, {"min_orders": MIN_PRIOR_ORDERS, "horizon": HORIZON})
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_snap_ref ON churn_snapshots(ref_date)"
    )
    conn.commit()
    return len(refs)


def check(conn):
    """Recompute a random sample in pandas and compare: features must not see the future."""
    snap = pd.read_sql_query("SELECT * FROM churn_snapshots", conn)
    orders = pd.read_sql_query(
        "SELECT customer_id, order_date FROM orders", conn, parse_dates=["order_date"]
    )
    dates_by_customer = {
        cid: grp["order_date"].values for cid, grp in orders.groupby("customer_id")
    }
    sample = snap.sample(min(300, len(snap)), random_state=42)
    for row in sample.itertuples():
        ref = pd.Timestamp(row.ref_date)
        dates = dates_by_customer[row.customer_id]
        past = dates[dates <= ref]
        future = dates[(dates > ref) & (dates <= ref + pd.Timedelta(days=90))]
        assert len(past) == row.n_orders
        assert round((ref - pd.Timestamp(past.max())).days) == round(row.recency_days)
        assert (past > ref - pd.Timedelta(days=90)).sum() == row.orders_90
        assert (len(future) == 0) == bool(row.churned)
    print(f"spot check passed on {len(sample)} random rows (features and label recomputed)")
    return snap


def main():
    n_latest = int(sys.argv[1]) if len(sys.argv) > 1 else None
    start = time.time()
    with sqlite3.connect(DB_PATH) as conn:
        n_refs = build(conn, n_latest)
        snap = check(conn)
    snap["year"] = snap["ref_date"].str[:4]
    print(f"reference dates  {n_refs}")
    print(f"rows             {len(snap):,}")
    print(f"customers        {snap['customer_id'].nunique():,}")
    print(f"churn rate       {100 * snap['churned'].mean():.1f}%")
    print(snap.groupby("year")["churned"].agg(rows="size", churn_rate="mean").round(3))
    print(f"built in {time.time() - start:.1f} seconds")


if __name__ == "__main__":
    main()
