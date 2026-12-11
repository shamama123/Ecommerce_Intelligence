"""Model comparison on the test period: final models, simple rules and a no-skill line.

What: PR-AUC with a customer-level bootstrap interval, ROC-AUC, calibration, top-decile capture.
Why: a model is worth its complexity only if it clearly beats simple rules, and the margin has uncertainty.
Objective: Objective 6 (algorithm comparison, calibration) and Objective 7 (confidence intervals).
"""
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

from src.check_calibration import calibration_line, expected_calibration_error, reliability_table
from src.cost_benefit import load_active
from src.modeling_data import TARGET
from src.train_baselines import SEED

N_BOOT = 200
OUT_PATH = "reports/tables/model_comparison.csv"
SCORES = {
    "logistic": "p_logistic",
    "boosting": "p_boosting",
    "rule: fewest orders in 90 days": "rule_orders",
    "rule: longest silence": "recency_days",
}


def bootstrap_intervals(active, columns):
    """95% interval for PR-AUC, resampling whole customers (same resamples for every score)."""
    rng = np.random.default_rng(SEED)
    groups = list(active.groupby("customer_id").indices.values())
    y = active[TARGET].to_numpy()
    values = {c: active[c].to_numpy() for c in columns}
    draws = {c: [] for c in columns}
    for _ in range(N_BOOT):
        pick = rng.integers(0, len(groups), len(groups))
        rows = np.concatenate([groups[i] for i in pick])
        for c in columns:
            draws[c].append(average_precision_score(y[rows], values[c][rows]))
    return {c: np.percentile(v, [2.5, 97.5]) for c, v in draws.items()}


def top_decile(y, score):
    """Precision and share of all churners among the 10% highest scores (ties broken at random)."""
    jitter = np.random.default_rng(SEED).uniform(0, 1e-9, len(score))
    top = np.argsort(-(score + jitter))[: len(y) // 10]
    return y[top].mean(), y[top].sum() / y.sum()


def summarise(active, name, column, interval):
    y, s = active[TARGET].to_numpy(), active[column].to_numpy()
    precision, capture = top_decile(y, s)
    row = {
        "model": name,
        "pr_auc": average_precision_score(y, s),
        "ci_low": interval[0],
        "ci_high": interval[1],
        "roc_auc": roc_auc_score(y, s),
        "top10_precision": precision,
        "top10_capture": capture,
    }
    if column.startswith("p_"):
        slope, _ = calibration_line(y, s)
        row.update(
            mean_predicted=s.mean(),
            brier=brier_score_loss(y, s),
            ece=expected_calibration_error(reliability_table(y, s)),
            slope=slope,
        )
    return row


def main():
    active = load_active()
    active["rule_orders"] = -active["orders_90"]
    columns = list(SCORES.values())
    intervals = bootstrap_intervals(active, columns)
    rows = [summarise(active, name, col, intervals[col]) for name, col in SCORES.items()]
    table = pd.DataFrame(rows).set_index("model")
    print(f"active snapshots {len(active)}, no-skill PR-AUC (churn rate) {active[TARGET].mean():.4f}")
    print(table.round(4).to_string())
    table.to_csv(OUT_PATH)
    print(f"saved {OUT_PATH}")


if __name__ == "__main__":
    main()
