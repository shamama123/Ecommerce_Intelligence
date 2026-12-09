"""Load churn snapshots, add features and split by time (D-019).

What: reads the churn_snapshots table, adds derived features and splits it into a
training period and a later test period, with a gap between them.
Why: every model score depends on this split; the gap keeps training labels from
overlapping the test period.
Objective: Objective 6 (temporal validation, no leakage).
"""
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

DB_PATH = Path("data/processed/commerce.db")
HORIZON_DAYS = 90
TRAIN_LAST_REF = "2021-12-01"
TEST_FIRST_REF = "2022-03-01"
TARGET = "churned"

# No customer id, no reference date and no calendar month: the label has a seasonal
# pattern and the test period misses part of the year, so these could not be validated.
FEATURES = [
    "n_orders",
    "recency_days",
    "tenure_days",
    "orders_90",
    "orders_prev_90",
    "orders_365",
    "revenue_365",
    "avg_gap_days",
    "relative_silence",
    "aov_365",
    "order_trend",
    "recent_share",
]


def load_snapshots() -> pd.DataFrame:
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query(
            "SELECT * FROM churn_snapshots", conn, parse_dates=["ref_date"]
        )


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["relative_silence"] = out["recency_days"] / out["avg_gap_days"]
    out["aov_365"] = np.where(
        out["orders_365"] > 0, out["revenue_365"] / out["orders_365"].clip(lower=1), 0.0
    )
    out["order_trend"] = out["orders_90"] - out["orders_prev_90"]
    out["recent_share"] = out["orders_90"] / (out["orders_365"] + 1)
    return out


def split_by_time(
    df: pd.DataFrame,
    train_last_ref: str = TRAIN_LAST_REF,
    test_first_ref: str = TEST_FIRST_REF,
):
    """Return (train, test). Rows between the two dates form the gap and are dropped."""
    train_cut = pd.Timestamp(train_last_ref)
    test_start = pd.Timestamp(test_first_ref)
    label_end = train_cut + pd.Timedelta(days=HORIZON_DAYS)
    if label_end > test_start:
        raise ValueError(
            f"training labels run to {label_end.date()}, after the test start {test_start.date()}"
        )
    train = df[df["ref_date"] <= train_cut]
    test = df[df["ref_date"] >= test_start]
    return train, test


def get_xy(df: pd.DataFrame):
    return df[FEATURES], df[TARGET]


def main():
    df = add_features(load_snapshots())
    train, test = split_by_time(df)
    gap = len(df) - len(train) - len(test)
    for name, part in (("train", train), ("test", test)):
        print(
            f"{name:6s} {len(part):>9,} rows  "
            f"{part['ref_date'].min().date()} to {part['ref_date'].max().date()}  "
            f"churn rate {100 * part[TARGET].mean():.1f}%"
        )
    print(f"gap    {gap:>9,} rows dropped")
    print(f"features ({len(FEATURES)}): {', '.join(FEATURES)}")
    print(f"missing values in features: {int(df[FEATURES].isna().sum().sum())}")
    print(f"infinite values in features: {int(np.isinf(df[FEATURES]).sum().sum())}")


if __name__ == "__main__":
    main()
