"""Time-aware tuning and feature-set choice (D-019, D-020, D-021).

What: scores logistic regression and eight boosting settings, each on all 12 features and
without tenure_days and n_orders, on three rolling validation windows inside the training
period; reports PR-AUC, calibration bias and error on recently active customers.
Why: lets tuning and feature choices be made without touching the test period.
Objective: Objective 6 (hyperparameter tuning, temporal validation, calibration).

Selection rules, written before the run: drop tenure and order count if mean validation
PR-AUC falls by less than 0.005 and the average bias shrinks; keep the default boosting
settings unless another setting beats them by more than the default's spread across folds.
"""
import sys
import time
from functools import partial
from pathlib import Path

import pandas as pd
from sklearn.metrics import average_precision_score

from src.check_calibration import expected_calibration_error, reliability_table
from src.modeling_data import FEATURES, TARGET, add_features, load_snapshots
from src.models import make_boosting, make_logistic
from src.time_cv import rolling_folds
from src.train_baselines import ACTIVE_DAYS

OUTPUT_PATH = Path("reports/tables/cv_tuning.csv")
NO_TENURE = [f for f in FEATURES if f not in ("tenure_days", "n_orders")]
FEATURE_SETS = {"all 12": FEATURES, "no tenure, order count": NO_TENURE}
CONFIGS = {
    "default": {},
    "depth 3": {"max_depth": 3},
    "depth 6": {"max_depth": 6},
    "leaf 100": {"min_samples_leaf": 100},
    "leaf 500": {"min_samples_leaf": 500},
    "fast": {"learning_rate": 0.1, "max_iter": 100},
    "slow": {"learning_rate": 0.03, "max_iter": 300},
    "l2 10": {"l2_regularization": 10.0},
}


def score_fold(model, cols, train, valid):
    """Fit on the training rows, score recently active customers in the validation window."""
    model.fit(train[cols], train[TARGET])
    active = valid[valid["recency_days"] < ACTIVE_DAYS]
    p = model.predict_proba(active[cols])[:, 1]
    y = active[TARGET].to_numpy()
    ece = expected_calibration_error(reliability_table(y, p))
    return {"pr_auc": average_precision_score(y, p), "bias": p.mean() - y.mean(), "ece": ece}


def main(quick=False):
    df = add_features(load_snapshots())
    folds = list(rolling_folds(df))
    configs = {"default": {}} if quick else CONFIGS
    rows = []
    for set_name, cols in FEATURE_SETS.items():
        runs = [("logistic", "-", partial(make_logistic, cols))]
        for name, params in configs.items():
            runs.append(("boosting", name, partial(make_boosting, **params)))
        for model_name, config_name, build in runs:
            start = time.time()
            scores = pd.DataFrame([score_fold(build(), cols, tr, va) for tr, va in folds])
            rows.append(
                {
                    "features": set_name,
                    "model": model_name,
                    "config": config_name,
                    "pr_auc": scores["pr_auc"].mean(),
                    "pr_sd": scores["pr_auc"].std(),
                    "bias": scores["bias"].mean(),
                    "ece": scores["ece"].mean(),
                }
            )
            print(f"{set_name} / {model_name} / {config_name}: {time.time() - start:.0f} s", flush=True)
    result = pd.DataFrame(rows)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUTPUT_PATH, index=False)
    print(result.round(4).to_string(index=False))


if __name__ == "__main__":
    main(quick="quick" in sys.argv[1:])
