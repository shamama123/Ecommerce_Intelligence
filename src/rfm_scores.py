"""Rule-based RFM scores (decision D-014).

Why: recency is scored in fixed day bands, because equal-size groups would split
differences of a day or two and lump the genuinely inactive together. Frequency and
monetary value are scored by quintile. Scores run from 1 (worst) to 5 (best).

Objective: Objective 3 (RFM analysis and customer segments).
"""
import pandas as pd

from src.run_sql import run_query

SQL_PATH = "sql/16_rfm_inputs.sql"
# Days since the last order; upper edges are inclusive: 0-7, 8-29, 30-89, 90-179, 180+.
RECENCY_BINS = [-1, 7, 29, 89, 179, float("inf")]
RECENCY_SCORES = [5, 4, 3, 2, 1]


def load_rfm_inputs() -> pd.DataFrame:
    return run_query(SQL_PATH)


def quintile_score(values: pd.Series) -> pd.Series:
    """Score 1 (lowest) to 5 (highest) by quintile; tied values share a score."""
    scores = pd.qcut(values, 5, labels=False, duplicates="drop") + 1
    assert scores.max() == 5, "quintile edges collapsed: fewer than five groups"
    return scores.astype(int)


def score_rfm(rfm: pd.DataFrame) -> pd.DataFrame:
    scored = rfm.copy()
    scored["r_score"] = pd.cut(
        scored["recency_days"], bins=RECENCY_BINS, labels=RECENCY_SCORES, ordered=False
    ).astype(int)
    scored["f_score"] = quintile_score(scored["frequency_365"])
    scored["m_score"] = quintile_score(scored["monetary_365"])
    return scored


def main() -> None:
    scored = score_rfm(load_rfm_inputs())
    pairs = [
        ("r_score", "recency_days"),
        ("f_score", "frequency_365"),
        ("m_score", "monetary_365"),
    ]
    with pd.option_context("display.width", 200, "display.max_columns", None):
        for score, value in pairs:
            table = scored.groupby(score)[value].agg(
                customers="size", minimum="min", median="median", maximum="max"
            )
            print(f"\n{score} (by {value})")
            print(table)


if __name__ == "__main__":
    main()