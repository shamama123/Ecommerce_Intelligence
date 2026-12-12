"""Uncertainty of the predictive CLV result: paired customer-level bootstrap against "last year".

What: 95% intervals for the MAE and rank-correlation differences between each model and last year's revenue.
Why: the best model's 1.5% error gain is small, and with about 4,000 customers it may be noise.
Objective: Objective 5 (predictive CLV) and Objective 7 (confidence intervals).
"""
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from src.predict_value import VALUE_TARGET, fit_predict, load_value_table, split_value
from src.train_baselines import SEED

N_BOOT = 200
BASELINE = "last year"
MODELS = ["poisson regression", "poisson boosting"]
OUT_PATH = "reports/tables/value_uncertainty.csv"


def score(y, p):
    """Mean absolute error and rank correlation of one set of predictions."""
    return np.abs(p - y).mean(), spearmanr(y, p).statistic


def paired_bootstrap(test, predictions):
    """Resample whole customers; return each model's metric differences to the baseline."""
    rng = np.random.default_rng(SEED)
    groups = list(test.groupby("customer_id").indices.values())
    y = test[VALUE_TARGET].to_numpy()
    preds = {name: predictions[name].to_numpy() for name in [BASELINE] + MODELS}
    draws = {m: {"mae": [], "spearman": []} for m in MODELS}
    for _ in range(N_BOOT):
        rows = np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        base_mae, base_rho = score(y[rows], preds[BASELINE][rows])
        for m in MODELS:
            mae, rho = score(y[rows], preds[m][rows])
            draws[m]["mae"].append(mae - base_mae)
            draws[m]["spearman"].append(rho - base_rho)
    return draws


def summarise(draws):
    rows = []
    for model, metrics in draws.items():
        for metric, values in metrics.items():
            low, high = np.percentile(values, [2.5, 97.5])
            rows.append({"model": model, "metric": metric, "mean_difference": np.mean(values),
                         "ci_low": low, "ci_high": high})
    return pd.DataFrame(rows)


def main():
    train, test = split_value(load_value_table())
    predictions, _ = fit_predict(train, test)
    table = summarise(paired_bootstrap(test, predictions))
    print(f"test customers {test['customer_id'].nunique()}, rows {len(test):,}")
    print(table.round(4).to_string(index=False))
    table.to_csv(OUT_PATH, index=False)


if __name__ == "__main__":
    main()
