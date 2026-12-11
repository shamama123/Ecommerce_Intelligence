"""Rolling-origin folds inside the training period (D-019).

What: three expanding-window folds; each trains on references up to a date and validates on
the following months, after a gap as long as the label window.
Why: lets tuning and feature choices be made without touching the test period.
Objective: Objective 6 (temporal validation).
"""
import pandas as pd

from src.modeling_data import HORIZON_DAYS

# (last training reference, first validation reference, last validation reference)
FOLDS = [
    ("2020-03-01", "2020-06-01", "2020-11-01"),
    ("2020-09-01", "2020-12-01", "2021-05-01"),
    ("2021-03-01", "2021-06-01", "2021-11-01"),
]


def rolling_folds(df, folds=FOLDS):
    """Yield (train, valid) per fold; refuse a fold whose training labels reach validation."""
    for train_last, valid_first, valid_last in folds:
        train_cut = pd.Timestamp(train_last)
        start = pd.Timestamp(valid_first)
        end = pd.Timestamp(valid_last)
        if train_cut + pd.Timedelta(days=HORIZON_DAYS) > start:
            raise ValueError(f"training labels reach validation start {start.date()}")
        yield df[df["ref_date"] <= train_cut], df[(df["ref_date"] >= start) & (df["ref_date"] <= end)]
