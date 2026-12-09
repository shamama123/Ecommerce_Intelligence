"""Baseline churn models on the time-based split (D-019).

What: a constant score, two single-feature rules and logistic regression, scored on
the test period with ROC-AUC, PR-AUC, top-10% precision and Brier score, for all
customers and for customers who ordered in the last 90 days.
Why: later models must beat these honestly before any claim of success. The second
population matters because a customer already silent for 90 days is not an early warning.
Objective: Objective 6 (baselines, temporal validation, model evaluation).
"""
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from src.modeling_data import (
    FEATURES,
    add_features,
    get_xy,
    load_snapshots,
    split_by_time,
)

# Skewed, non-negative features get log1p; the two others pass through unchanged.
LOG_FEATURES = [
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
]
TOP_SHARE = 0.10
ACTIVE_DAYS = 90
SEED = 42


def top_share_precision(y_true, score, share=TOP_SHARE, seed=SEED):
    """Share of true churners among the top `share` of customers by score.

    Ties are broken at random with a fixed seed, so a constant score gives the base rate.
    """
    y = np.asarray(y_true)
    s = np.asarray(score, dtype=float)
    n = max(1, int(len(y) * share))
    tiebreak = np.random.default_rng(seed).random(len(s))
    top = np.lexsort((tiebreak, -s))[:n]
    return float(y[top].mean())


def evaluate(name, y_true, score, probability=False):
    base_rate = float(np.mean(y_true))
    precision_top = top_share_precision(y_true, score)
    return {
        "model": name,
        "roc_auc": roc_auc_score(y_true, score),
        "pr_auc": average_precision_score(y_true, score),
        "precision_top10": precision_top,
        "lift_top10": precision_top / base_rate,
        "brier": brier_score_loss(y_true, score) if probability else np.nan,
    }


def build_logistic():
    transform = ColumnTransformer(
        [("log", FunctionTransformer(np.log1p), LOG_FEATURES)], remainder="passthrough"
    )
    return Pipeline(
        [
            ("transform", transform),
            ("scale", StandardScaler()),
            ("model", LogisticRegression(max_iter=1000)),
        ]
    )


def main():
    df = add_features(load_snapshots())
    train, test = split_by_time(df)
    x_train, y_train = get_xy(train)
    x_test, y_test = get_xy(test)
    y = y_test.to_numpy()

    logistic = build_logistic().fit(x_train, y_train)
    scores = {
        "constant score": (np.zeros(len(y)), False),
        "recency rule": (x_test["recency_days"].to_numpy(), False),
        "relative-silence rule": (x_test["relative_silence"].to_numpy(), False),
        "logistic regression": (logistic.predict_proba(x_test)[:, 1], True),
    }
    populations = {
        "all customers": np.ones(len(y), dtype=bool),
        f"ordered in the last {ACTIVE_DAYS} days": (
            x_test["recency_days"] < ACTIVE_DAYS
        ).to_numpy(),
    }

    for label, mask in populations.items():
        base = y[mask].mean()
        print(
            f"\n{label}: {mask.sum():,} rows ({100 * mask.mean():.1f}% of test), "
            f"churn rate {base:.3f}, Brier of a constant prediction {base * (1 - base):.3f}"
        )
        rows = [
            evaluate(name, y[mask], score[mask], probability=prob)
            for name, (score, prob) in scores.items()
        ]
        print(pd.DataFrame(rows).round(3).to_string(index=False))

    names = LOG_FEATURES + [c for c in FEATURES if c not in LOG_FEATURES]
    coefficients = pd.Series(logistic.named_steps["model"].coef_[0], index=names)
    print("\nlogistic regression coefficients (standardised features):")
    print(coefficients.sort_values(key=abs, ascending=False).round(2).to_string())


if __name__ == "__main__":
    main()
