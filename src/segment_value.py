"""CLV by RFM segment: lifetime revenue per segment, with bootstrap intervals.

What: joins the RFM segments (as at the data cutoff) to customer_value and summarises value per segment.
Why: segments use the last 365 days, so part of their link to lifetime revenue is built in; the
earlier-revenue columns (revenue before the last 365 days) show value that does not depend on that window.
Objective: Objective 5 (CLV by segment), linked to Objective 3.
"""
import sqlite3

import numpy as np
import pandas as pd

from src.build_gap_features import DB_PATH
from src.rfm_scores import load_rfm_inputs, score_rfm
from src.rfm_segments import SEGMENT_ORDER, assign_segments

N_BOOT = 200
SEED = 42


def load_segment_value(conn):
    value = pd.read_sql_query("SELECT * FROM customer_value", conn)
    rfm = load_rfm_inputs()
    scored = assign_segments(score_rfm(rfm))
    if "customer_id" not in scored.columns:
        scored = scored.reset_index()
    table = value.merge(scored[["customer_id", "segment"]], on="customer_id", how="inner")
    table = table.merge(rfm[["customer_id", "monetary_365"]], on="customer_id", how="inner")
    assert len(table) == len(value), "some customers have no segment"
    table["earlier_revenue"] = table["revenue"] - table["monetary_365"]
    assert (table["earlier_revenue"] > -0.01).all(), "last-365-day revenue exceeds lifetime revenue"
    return table


def median_interval(values, rng):
    """95% bootstrap interval for the median, resampling whole customers."""
    values = np.asarray(values)
    medians = [np.median(rng.choice(values, size=len(values))) for _ in range(N_BOOT)]
    return np.percentile(medians, [2.5, 97.5])


def summarise(table):
    rng = np.random.default_rng(SEED)
    rows = []
    for name in SEGMENT_ORDER:
        part = table[table["segment"] == name]
        low, high = median_interval(part["revenue"], rng)
        rows.append({
            "segment": name,
            "customers": len(part),
            "revenue_share": part["revenue"].sum() / table["revenue"].sum(),
            "earlier_share": part["earlier_revenue"].sum() / table["earlier_revenue"].sum(),
            "median_revenue": part["revenue"].median(),
            "median_low": low,
            "median_high": high,
        })
    return pd.DataFrame(rows)


def main():
    conn = sqlite3.connect(DB_PATH)
    table = load_segment_value(conn)
    conn.close()
    result = summarise(table)
    result.to_csv("reports/tables/segment_value.csv", index=False)
    print(result.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
