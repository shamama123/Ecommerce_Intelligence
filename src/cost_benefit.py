"""Break-even save rates by risk decile for a hypothetical retention campaign."""
import sqlite3

import pandas as pd

from src.modeling_data import DB_PATH, TARGET
from src.train_baselines import ACTIVE_DAYS

CONTACT_COSTS = [1, 3, 10]  # per customer contacted, in the data's currency
MARGINS = [0.10, 0.20, 0.30]  # share of revenue kept as profit (assumption)
OUT_PATH = "reports/tables/break_even.csv"


def load_active():
    with sqlite3.connect(DB_PATH) as conn:
        scores = pd.read_sql("SELECT * FROM churn_scores", conn)
    return scores[scores["recency_days"] < ACTIVE_DAYS].copy()


def decile_table(active):
    active["decile"] = pd.qcut(active["p_logistic"], 10, labels=False) + 1
    return active.groupby("decile").agg(
        rows=(TARGET, "size"),
        churn_rate=(TARGET, "mean"),
        revenue_365=("revenue_365", "mean"),
    )


def break_even(table, cost, margin):
    """Share of at-risk customers a campaign must keep to cover its cost."""
    value = table["revenue_365"] * margin
    return cost / (table["churn_rate"] * value)


def main():
    table = decile_table(load_active())
    for cost in CONTACT_COSTS:
        for margin in MARGINS:
            table[f"c{cost}_m{int(margin * 100)}"] = break_even(table, cost, margin)
    print(table.round(3).to_string())
    table.to_csv(OUT_PATH)
    print(f"saved {OUT_PATH}")


if __name__ == "__main__":
    main()
