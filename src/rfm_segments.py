"""Assign RFM segments from the scores (decision D-014) and profile them.

Why: recency sets the lifecycle stage (active, slipping, at risk, inactive) and the
average of the frequency and monetary scores sets the value level among active customers.
Rules are written from the observed grid of scores, not guessed.

Objective: Objective 3 (RFM segments and segment profiling).
"""
import numpy as np
import pandas as pd

from src.rfm_scores import load_rfm_inputs, score_rfm

SEGMENT_ORDER = ["Champions", "Regular", "Light", "Slipping", "At risk", "Inactive"]


def assign_segments(scored: pd.DataFrame) -> pd.DataFrame:
    result = scored.copy()
    fm = (result["f_score"] + result["m_score"]) / 2
    r = result["r_score"]
    conditions = [
        (r >= 4) & (fm >= 4),
        (r >= 4) & (fm >= 2.5),
        r >= 4,
        r == 3,
        r == 2,
    ]
    names = ["Champions", "Regular", "Light", "Slipping", "At risk"]
    segment = np.select(conditions, names, default="Inactive")
    result["segment"] = pd.Categorical(segment, categories=SEGMENT_ORDER, ordered=True)
    return result


def profile(segmented: pd.DataFrame) -> pd.DataFrame:
    grouped = segmented.groupby("segment", observed=True)
    table = grouped.agg(
        customers=("customer_id", "size"),
        revenue=("monetary_365", "sum"),
        median_recency=("recency_days", "median"),
        median_frequency=("frequency_365", "median"),
        median_monetary=("monetary_365", "median"),
    )
    table.insert(1, "pct_customers", (100 * table["customers"] / table["customers"].sum()).round(1))
    table.insert(2, "pct_revenue", (100 * table["revenue"] / table["revenue"].sum()).round(1))
    return table.drop(columns="revenue").round(1)


def main() -> None:
    segmented = assign_segments(score_rfm(load_rfm_inputs()))
    assert segmented["segment"].notna().all(), "a customer has no segment"
    with pd.option_context("display.width", 200, "display.max_columns", None):
        print(profile(segmented))
    print(f"\ncustomers assigned: {len(segmented):,}")


if __name__ == "__main__":
    main()