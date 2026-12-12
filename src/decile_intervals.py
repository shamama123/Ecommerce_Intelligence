"""Churn rate per risk decile with two kinds of interval: naive and customer-level bootstrap.

What: puts a 95% interval on each decile's churn rate, once treating snapshots as independent and once resampling customers.
Why: one customer sits in several snapshots, so the naive interval is too narrow; the break-even results depend on these rates.
Objective: Objective 7 (confidence intervals, uncertainty in the cost-benefit inputs).
"""
import numpy as np
import pandas as pd
from statsmodels.stats.proportion import proportion_confint

from src.cost_benefit import decile_table, load_active
from src.modeling_data import TARGET

N_BOOT = 1000
SEED = 42
OUT_PATH = "reports/tables/decile_intervals.csv"


def load_with_deciles():
    active = load_active()
    table = decile_table(active)  # also adds the "decile" column to active
    return active, table


def customer_matrices(active):
    """Rows and churned snapshots per customer and decile, one matrix row per customer."""
    grouped = active.groupby(["customer_id", "decile"]).agg(rows=(TARGET, "size"), churned=(TARGET, "sum"))
    rows = grouped["rows"].unstack(fill_value=0)
    churned = grouped["churned"].unstack(fill_value=0)
    return rows.to_numpy(), churned.to_numpy()


def cluster_bootstrap(rows, churned, n_boot=N_BOOT, seed=SEED):
    """95% interval per decile, resampling whole customers with all their snapshots."""
    rng = np.random.default_rng(seed)
    n = len(rows)
    rates = np.empty((n_boot, rows.shape[1]))
    for draw in range(n_boot):
        pick = rng.integers(0, n, size=n)
        rates[draw] = churned[pick].sum(axis=0) / rows[pick].sum(axis=0)
    return np.percentile(rates, [2.5, 97.5], axis=0)


def intervals(active, table):
    rows, churned = customer_matrices(active)
    low, high = cluster_bootstrap(rows, churned)
    count = (table["churn_rate"] * table["rows"]).round().astype(int)
    naive_low, naive_high = proportion_confint(count, table["rows"], method="wilson")
    result = table[["rows", "churn_rate"]].copy()
    result["customers"] = (rows > 0).sum(axis=0)
    result["naive_low"], result["naive_high"] = naive_low, naive_high
    result["cluster_low"], result["cluster_high"] = low, high
    result["width_ratio"] = (high - low) / (naive_high - naive_low)
    return result


def main():
    active, table = load_with_deciles()
    result = intervals(active, table)
    result.to_csv(OUT_PATH)
    print(result.round(3).to_string())
    print(f"snapshots {len(active)}, customers {active['customer_id'].nunique()}")


if __name__ == "__main__":
    main()
