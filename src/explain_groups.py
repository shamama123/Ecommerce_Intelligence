"""Group-level SHAP: compare the models by feature groups, not single features.

What: sums SHAP values within groups chosen from the feature correlations (fixed before looking).
Why: single-feature importances differ between equally accurate models when features overlap.
Objective: Objective 6 (explainability) and Objective 8 (churn-risk indicators).
"""
import pandas as pd

from src.explain_shap import explain
from src.score_test import FINAL_FEATURES

GROUPS = {
    "frequency and volume": ["avg_gap_days", "orders_365", "orders_90", "orders_prev_90", "revenue_365"],
    "silence": ["recency_days", "relative_silence"],
    "recent change": ["order_trend", "recent_share"],
    "basket value": ["aov_365"],
}
OUT_PATH = "reports/tables/shap_groups.csv"


def group_shap(values):
    """Sum SHAP values within each group; SHAP is additive, so this is exact."""
    return pd.DataFrame({name: values[cols].sum(axis=1) for name, cols in GROUPS.items()})


def main():
    assert sorted(sum(GROUPS.values(), [])) == sorted(FINAL_FEATURES)
    lin, tree, _ = explain()
    lin_g, tree_g = group_shap(lin), group_shap(tree)
    table = pd.DataFrame({
        "logistic": lin_g.abs().mean(),
        "boosting": tree_g.abs().mean(),
        "shap_corr": [lin_g[g].corr(tree_g[g]) for g in GROUPS],
    })
    print(table.round(3).to_string())
    table.to_csv(OUT_PATH)
    print(f"saved {OUT_PATH}")


if __name__ == "__main__":
    main()
