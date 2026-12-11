"""Tenure experiment for D-021: do tenure and order count explain the calibration gap?

What: refits logistic regression and boosting without tenure_days and n_orders (and then also
without the annual volume features) and scores recently active customers in the test period:
mean predicted against observed churn, calibration slope and intercept, PR-AUC.
Why: tests the working hypothesis that the link between tenure and low churn, learned across
customers, does not hold as the same customers age.
Objective: Objective 6 (validation, calibration).
"""
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from src.check_calibration import summarise
from src.modeling_data import FEATURES, TARGET, add_features, load_snapshots, split_by_time
from src.models import make_logistic
from src.train_baselines import ACTIVE_DAYS
from src.train_boosting import build_boosting

TIME_LINKED = ["tenure_days", "n_orders"]
VOLUME = ["orders_365", "revenue_365"]
FEATURE_SETS = {
    "all 12": FEATURES,
    "no tenure, order count": [f for f in FEATURES if f not in TIME_LINKED],
    "also no annual volume": [f for f in FEATURES if f not in TIME_LINKED + VOLUME],
}
SHOW = ["features", "model", "mean_predicted", "observed", "ece", "slope", "intercept"]
SHOW += ["pr_auc", "roc_auc"]


def main():
    df = add_features(load_snapshots())
    train, test = split_by_time(df)
    active = (test["recency_days"] < ACTIVE_DAYS).to_numpy()
    y = test.loc[active, TARGET].to_numpy()
    rows = []
    for set_name, cols in FEATURE_SETS.items():
        models = {"logistic": make_logistic(cols), "boosting": build_boosting()}
        for model_name, model in models.items():
            model.fit(train[cols], train[TARGET])
            p = model.predict_proba(test.loc[active, cols])[:, 1]
            _, row = summarise(model_name, "active", y, p)
            row["features"] = set_name
            row["pr_auc"] = average_precision_score(y, p)
            row["roc_auc"] = roc_auc_score(y, p)
            rows.append(row)
    print(pd.DataFrame(rows)[SHOW].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
