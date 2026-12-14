"""Loads the saved result tables for the dashboard and checks that they have the columns it needs.

What: one loader for every saved table in reports/tables, plus a registry of the columns each page uses.
Why: the dashboard never recomputes analysis; a renamed column should fail in a test, not on screen.
Objective: Objective 8 (interactive KPI dashboard).
"""
from pathlib import Path

import pandas as pd

TABLES_DIR = Path(__file__).resolve().parent.parent / "reports" / "tables"
INDEXED = {"shap_groups", "value_concentration"}  # saved with an unnamed first column
REQUIRED = {
    "yearly_kpis": ["year", "revenue", "orders", "active_customers", "months_covered", "aov", "retention_rate"],
    "monthly_revenue": ["month", "revenue", "orders", "active_customers"],
    "churn_trend": ["ref_date", "active_snapshots", "churn_rate"],
    "segment_value": ["segment", "customers", "revenue_share", "earlier_share", "median_revenue", "median_low", "median_high"],
    "value_tiers": ["tier", "customers", "revenue_share", "median_revenue"],
    "value_concentration": ["value"],
    "decile_intervals": ["decile", "rows", "churn_rate", "customers", "cluster_low", "cluster_high"],
    "model_comparison": ["model", "pr_auc", "ci_low", "ci_high", "roc_auc", "top10_capture", "ece"],
    "shap_groups": ["logistic", "boosting", "shap_corr"],
    "revenue_forecast_scores": ["months", "method", "forecasts", "mae", "wape", "bias"],
    "revenue_forward": ["month", "step", "naive", "seasonal naive", "seasonal x growth", "holt-winters", "low", "high", "last_year"],
    "net_benefit": ["cost", "margin", "save_rate", "deciles", "customers_per_campaign", "net_per_campaign"],
    "ab_sample_sizes": ["decile", "baseline", "reduction", "per_arm"],
    "forecast_by_season": ["method", "Feb-Oct", "Nov-Jan"],
    "ab_detectable": ["decile", "baseline", "per_arm", "detectable_reduction"],
}


def load(name):
    """Read one saved table and fail loudly if a column the dashboard needs is missing."""
    frame = pd.read_csv(TABLES_DIR / f"{name}.csv", index_col=0 if name in INDEXED else None)
    missing = [column for column in REQUIRED[name] if column not in frame.columns]
    if missing:
        raise ValueError(f"{name}.csv is missing columns {missing}")
    return frame