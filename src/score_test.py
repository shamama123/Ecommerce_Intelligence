"""Score the test period with the final churn models and store the scores."""
import sqlite3

import pandas as pd
from sklearn.metrics import average_precision_score

from src.modeling_data import (
    DB_PATH, FEATURES, TARGET, add_features, load_snapshots, split_by_time,
)
from src.models import make_boosting, make_logistic
from src.train_baselines import ACTIVE_DAYS

FINAL_FEATURES = [f for f in FEATURES if f not in ("tenure_days", "n_orders")]
TABLE = "churn_scores"


def score_test():
    df = add_features(load_snapshots())
    train, test = split_by_time(df)
    models = {"p_logistic": make_logistic(FINAL_FEATURES), "p_boosting": make_boosting()}
    test = test.copy()
    for name, model in models.items():
        model.fit(train[FINAL_FEATURES], train[TARGET])
        test[name] = model.predict_proba(test[FINAL_FEATURES])[:, 1]
    return test


def summarise(test):
    active = test[test["recency_days"] < ACTIVE_DAYS]
    for name in ("p_logistic", "p_boosting"):
        pr = average_precision_score(active[TARGET], active[name])
        print(f"{name}: PR-AUC {pr:.4f}, mean predicted {active[name].mean():.4f}, "
              f"observed {active[TARGET].mean():.4f}")
    decile = pd.qcut(active["p_logistic"], 10, labels=False) + 1
    print(active.groupby(decile).agg(
        rows=(TARGET, "size"), mean_predicted=("p_logistic", "mean"),
        observed=(TARGET, "mean")).round(4))


def main():
    test = score_test()
    summarise(test)
    with sqlite3.connect(DB_PATH) as conn:
        test.to_sql(TABLE, conn, if_exists="replace", index=False)
    print(f"saved {len(test)} rows to {TABLE}; columns: {list(test.columns)}")


if __name__ == "__main__":
    main()
