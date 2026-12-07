"""Look at how the RFM scores combine, to design segment rules from the data.

Why: segment rules written without looking can leave cells empty or lump different
customers together. A cross-tabulation of the scores and the revenue share per score
show where customers and money actually sit.

Objective: Objective 3 (segment profiling) and Objective 2 (revenue contribution).
"""
import pandas as pd

from src.rfm_scores import load_rfm_inputs, score_rfm


def revenue_share(scored: pd.DataFrame, score: str) -> pd.DataFrame:
    grouped = scored.groupby(score).agg(
        customers=("customer_id", "size"), revenue=("monetary_365", "sum")
    )
    grouped["pct_customers"] = (100 * grouped["customers"] / grouped["customers"].sum()).round(1)
    grouped["pct_revenue"] = (100 * grouped["revenue"] / grouped["revenue"].sum()).round(1)
    return grouped[["customers", "pct_customers", "pct_revenue"]]


def main() -> None:
    scored = score_rfm(load_rfm_inputs())
    with pd.option_context("display.width", 200, "display.max_columns", None):
        print("Customers by recency score (rows) and frequency score (columns)")
        print(pd.crosstab(scored["r_score"], scored["f_score"]))
        print("\nShare of customers and of 365-day revenue, by recency score")
        print(revenue_share(scored, "r_score"))
        print("\nShare of customers and of 365-day revenue, by frequency score")
        print(revenue_share(scored, "f_score"))


if __name__ == "__main__":
    main()