"""Do richer rhythm and spend features improve churn prediction? (D-019)

What: compares logistic regression and boosting on the 12 baseline features and on an
extended set, scored on the test period, with a customer-level bootstrap interval for
the PR-AUC differences.
Why: separates a real gain from noise, since the test rows come from ~4,900 customers.
Objective: Objective 6 (feature engineering, algorithm comparison, evaluation).
"""
import sqlite3

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from src.modeling_data import DB_PATH, FEATURES, TARGET, add_features, split_by_time
from src.train_baselines import ACTIVE_DAYS, LOG_FEATURES, SEED, evaluate
from src.train_boosting import build_boosting

EXTRA_FEATURES = [
    "max_gap_days",
    "gap_sd_days",
    "gap_cv",
    "last_gap_days",
    "last_gap_ratio",
    "orders_30",
    "revenue_90",
    "revenue_trend",
    "silence_vs_max_gap",
]
EXTRA_LOG = [
    "max_gap_days",
    "gap_sd_days",
    "gap_cv",
    "last_gap_days",
    "last_gap_ratio",
    "orders_30",
    "revenue_90",
    "silence_vs_max_gap",
]


def load_model_table():
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query(
            "SELECT * FROM churn_model_table", conn, parse_dates=["ref_date"]
        )


def add_extra_features(df):
    out = df.copy()
    variance = out["mean_square_gap"] - out["avg_gap_days"] ** 2
    out["gap_sd_days"] = np.sqrt(variance.clip(lower=0))
    out["gap_cv"] = out["gap_sd_days"] / out["avg_gap_days"]
    out["last_gap_ratio"] = out["last_gap_days"] / out["avg_gap_days"]
    out["silence_vs_max_gap"] = out["recency_days"] / out["max_gap_days"]
    out["revenue_trend"] = out["revenue_90"] - out["revenue_prev_90"]
    return out


def build_logistic(log_features):
    transform = ColumnTransformer(
        [("log", FunctionTransformer(np.log1p), log_features)], remainder="passthrough"
    )
    return Pipeline(
        [
            ("transform", transform),
            ("scale", StandardScaler()),
            ("model", LogisticRegression(max_iter=1000)),
        ]
    )


def bootstrap_difference(y, score_a, score_b, customers, n_boot=200, seed=SEED):
    """Mean and 95% interval of PR-AUC(a) - PR-AUC(b), resampling whole customers."""
    rng = np.random.default_rng(seed)
    groups = list(pd.Series(np.arange(len(y))).groupby(customers).indices.values())
    diffs = []
    for _ in range(n_boot):
        pick = rng.integers(0, len(groups), len(groups))
        rows = np.concatenate([groups[i] for i in pick])
        diffs.append(
            average_precision_score(y[rows], score_a[rows])
            - average_precision_score(y[rows], score_b[rows])
        )
    low, high = np.percentile(diffs, [2.5, 97.5])
    return float(np.mean(diffs)), float(low), float(high)


def main():
    df = add_extra_features(add_features(load_model_table()))
    train, test = split_by_time(df)
    y = test[TARGET].to_numpy()
    active = (test["recency_days"] < ACTIVE_DAYS).to_numpy()
    feature_sets = {
        "base": (FEATURES, LOG_FEATURES),
        "extended": (FEATURES + EXTRA_FEATURES, LOG_FEATURES + EXTRA_LOG),
    }

    scores = {}
    for name, (columns, log_columns) in feature_sets.items():
        logistic = build_logistic(log_columns).fit(train[columns], train[TARGET])
        boosting = build_boosting().fit(train[columns], train[TARGET])
        scores[f"logistic, {name}"] = logistic.predict_proba(test[columns])[:, 1]
        scores[f"boosting, {name}"] = boosting.predict_proba(test[columns])[:, 1]

    populations = {
        "all customers": np.ones(len(y), dtype=bool),
        "ordered in the last 90 days": active,
    }
    for label, mask in populations.items():
        print(f"\n{label}: {mask.sum():,} rows, churn rate {y[mask].mean():.3f}")
        rows = [
            evaluate(n, y[mask], s[mask], probability=True) for n, s in scores.items()
        ]
        print(pd.DataFrame(rows).round(3).to_string(index=False))

    customers = test["customer_id"].to_numpy()[active]
    comparisons = [
        ("boosting, extended minus base", "boosting, extended", "boosting, base"),
        ("logistic, extended minus base", "logistic, extended", "logistic, base"),
        ("boosting minus logistic, base features", "boosting, base", "logistic, base"),
    ]
    print("\nPR-AUC difference, primary group, customer bootstrap (mean, 95% interval):")
    for title, a, b in comparisons:
        mean, low, high = bootstrap_difference(
            y[active], scores[a][active], scores[b][active], customers
        )
        print(f"{title}: {mean:+.3f} ({low:+.3f}, {high:+.3f})")


if __name__ == "__main__":
    main()
