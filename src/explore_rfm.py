"""Look at the raw RFM inputs before turning them into scores.

Why: scoring and clustering depend on the shape of the inputs. Skew affects how scores
are cut, and strongly related inputs (for example frequency and monetary value) carry
overlapping information. Average order value is checked as a less overlapping alternative
to total spend, and recency thresholds are cross-checked against the window query.

Objective: Objective 3 (RFM and segmentation).
"""
import pandas as pd

from src.run_sql import run_query

SQL_PATH = "sql/16_rfm_inputs.sql"
QUANTILES = [0.05, 0.25, 0.5, 0.75, 0.95, 0.99]
COLUMNS = ["recency_days", "frequency_365", "monetary_365"]
RECENCY_THRESHOLDS = [30, 60, 90, 180, 365]


def load_rfm() -> pd.DataFrame:
    rfm = run_query(SQL_PATH)
    # Average order value in the window; undefined (NaN) when there is no order in it.
    rfm["aov_365"] = rfm["monetary_365"] / rfm["frequency_365"].where(rfm["frequency_365"] > 0)
    return rfm


def describe(rfm: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    summary = rfm[columns].quantile(QUANTILES).T
    summary.columns = [f"p{int(q * 100)}" for q in QUANTILES]
    summary["mean"] = rfm[columns].mean()
    summary["skew"] = rfm[columns].skew()
    return summary.round(2)


def main() -> None:
    rfm = load_rfm()
    print(f"customers: {len(rfm):,}")
    print(f"partial-window customers: {int(rfm['partial_window'].sum())}")
    print(f"customers with no order in the 365-day window: {int((rfm['frequency_365'] == 0).sum())}")
    with pd.option_context("display.width", 200, "display.max_columns", None):
        print("\nDistribution")
        print(describe(rfm, COLUMNS + ["aov_365"]))
        print("\nSpearman rank correlation")
        print(rfm[COLUMNS + ["aov_365"]].corr(method="spearman").round(2))
    print("\nCustomers by recency threshold (recency at or above)")
    for days in RECENCY_THRESHOLDS:
        count = int((rfm["recency_days"] >= days).sum())
        print(f"{days:>4} days  {count:>6,}  {100 * count / len(rfm):5.1f}%")


if __name__ == "__main__":
    main()