"""Gradient boosting versus logistic regression (D-019).

What: trains both models on all customers and on recently active customers only, scores
them on the test period for both populations, and prints permutation importance.
Why: tests whether boosting beats the logistic baseline where it matters, and whether
training on the group we score helps. Settings are conservative and not yet tuned.
Objective: Objective 6 (algorithm comparison, temporal validation, feature importance).
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance

from src.modeling_data import add_features, get_xy, load_snapshots, split_by_time
from src.train_baselines import ACTIVE_DAYS, SEED, build_logistic, evaluate


def build_boosting():
    return HistGradientBoostingClassifier(
        learning_rate=0.05,
        max_iter=200,
        max_depth=4,
        min_samples_leaf=200,
        l2_regularization=1.0,
        early_stopping=False,
        random_state=SEED,
    )


def main():
    df = add_features(load_snapshots())
    train, test = split_by_time(df)
    x_test, y_test = get_xy(test)
    y = y_test.to_numpy()
    active_test = (x_test["recency_days"] < ACTIVE_DAYS).to_numpy()
    training_sets = {
        "all": train,
        "active": train[train["recency_days"] < ACTIVE_DAYS],
    }

    models = {}
    for set_name, part in training_sets.items():
        x_train, y_train = get_xy(part)
        models[f"logistic, trained on {set_name}"] = build_logistic().fit(x_train, y_train)
        models[f"boosting, trained on {set_name}"] = build_boosting().fit(x_train, y_train)
    probabilities = {n: m.predict_proba(x_test)[:, 1] for n, m in models.items()}

    populations = {
        "all customers": np.ones(len(y), dtype=bool),
        "ordered in the last 90 days": active_test,
    }
    for label, mask in populations.items():
        print(f"\n{label}: {mask.sum():,} rows, churn rate {y[mask].mean():.3f}")
        rows = [
            evaluate(name, y[mask], p[mask], probability=True)
            for name, p in probabilities.items()
        ]
        print(pd.DataFrame(rows).round(3).to_string(index=False))

    best = models["boosting, trained on active"]
    importance = permutation_importance(
        best,
        x_test[active_test],
        y[active_test],
        scoring="average_precision",
        n_repeats=5,
        random_state=SEED,
    )
    ranked = pd.Series(importance.importances_mean, index=x_test.columns)
    print("\npermutation importance (drop in PR-AUC; boosting trained on active, primary group):")
    print(ranked.sort_values(ascending=False).round(4).to_string())


if __name__ == "__main__":
    main()
