"""Calibration check for the churn probabilities (D-019, D-020).

What: compares predicted churn probabilities with observed churn rates in ten equal-sized
bins, plus the calibration slope and intercept, for logistic regression and boosting on
the test period; saves a reliability figure.
Why: probabilities feed the cost-benefit work, so "0.30" must mean about 30% churn.
Objective: Objective 6 (probability calibration, model evaluation).
"""
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from src.modeling_data import add_features, get_xy, load_snapshots, split_by_time
from src.train_baselines import ACTIVE_DAYS, build_logistic
from src.train_boosting import build_boosting

matplotlib.use("Agg")

N_BINS = 10
FIGURE_PATH = Path("reports/figures/calibration.png")
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE = "#257de0", "#f47230"


def reliability_table(y, p, n_bins=N_BINS):
    """Mean prediction and observed rate in equal-sized bins of the predicted probability."""
    frame = pd.DataFrame({"y": y, "p": p})
    frame["bin"] = pd.qcut(frame["p"], n_bins, labels=False, duplicates="drop")
    return frame.groupby("bin").agg(
        rows=("y", "size"), mean_predicted=("p", "mean"), observed=("y", "mean")
    )


def expected_calibration_error(table):
    gap = (table["mean_predicted"] - table["observed"]).abs()
    return float((table["rows"] * gap).sum() / table["rows"].sum())


def calibration_line(y, p):
    """Slope and intercept of a logistic fit of the outcome on the logit of the prediction."""
    clipped = np.clip(p, 1e-6, 1 - 1e-6)
    logit = np.log(clipped / (1 - clipped)).reshape(-1, 1)
    fit = LogisticRegression(C=np.inf, max_iter=1000).fit(logit, y)
    return float(fit.coef_[0, 0]), float(fit.intercept_[0])


def summarise(name, group, y, p):
    """One row of calibration metrics plus the reliability table."""
    y = np.asarray(y)
    table = reliability_table(y, p)
    slope, intercept = calibration_line(y, p)
    row = {
        "model": name,
        "group": group,
        "mean_predicted": float(np.mean(p)),
        "observed": float(np.mean(y)),
        "brier": float(np.mean((p - y) ** 2)),
        "ece": expected_calibration_error(table),
        "slope": slope,
        "intercept": intercept,
    }
    return table, row


def plot_reliability(tables, path=FIGURE_PATH):
    """One line per model against the perfect-calibration diagonal."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(6, 5))
    cols = ["mean_predicted", "observed"]
    top = max(t[cols].to_numpy().max() for t in tables.values()) * 1.1
    ax.plot([0, top], [0, top], "--", color=MUTED, linewidth=1, label="Perfect calibration")
    for (name, table), color in zip(tables.items(), (BLUE, ORANGE)):
        ax.plot(table["mean_predicted"], table["observed"], marker="o", markersize=6,
                markeredgecolor="white", markeredgewidth=1.5, linewidth=2,
                color=color, label=name)
    ax.set_xlim(0, top)
    ax.set_ylim(0, top)
    ax.set_xlabel("Mean predicted churn probability (decile bins)", color=INK)
    ax.set_ylabel("Observed churn rate", color=INK)
    ax.set_title("Reliability: recently active customers, test period", color=INK, loc="left")
    ax.grid(color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(colors=MUTED)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    df = add_features(load_snapshots())
    train, test = split_by_time(df)
    X_train, y_train = get_xy(train)
    X_test, y_test = get_xy(test)
    active = (test["recency_days"] < ACTIVE_DAYS).to_numpy()
    groups = (("active", active), ("all", np.ones(len(test), dtype=bool)))
    models = {"Logistic regression": build_logistic(), "Boosting": build_boosting()}
    rows, primary = [], {}
    for name, model in models.items():
        model.fit(X_train, y_train)
        p = model.predict_proba(X_test)[:, 1]
        for group, mask in groups:
            table, row = summarise(name, group, np.asarray(y_test)[mask], p[mask])
            rows.append(row)
            if group == "active":
                primary[name] = table
    print(pd.DataFrame(rows).round(4).to_string(index=False))
    for name, table in primary.items():
        print(f"\nReliability table: {name}, recently active customers")
        print(table.round(4).to_string())
    plot_reliability(primary)
    print(f"\nSaved {FIGURE_PATH}")


if __name__ == "__main__":
    main()
