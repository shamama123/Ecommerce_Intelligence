"""K-means clustering on recency, frequency and average order value (decision D-014).

Why: the rule-based segments rest on thresholds chosen by hand. Clustering lets the data
propose groups; comparing both shows which structure is real. Features are logged
(log(1 + x)) and standardised, because K-means uses distances and the inputs are skewed
and on different scales. Customers with no order in the window have no average order
value and are reported separately.

Objective: Objective 3 (clustering as an alternative to rule-based RFM).
"""
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from src.run_sql import run_query

SQL_PATH = "sql/16_rfm_inputs.sql"
FEATURES = ["recency_days", "frequency_365", "aov_365"]
K_RANGE = range(2, 9)
RANDOM_STATE = 42


def load_cluster_inputs() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return all customers and those with at least one order in the 365-day window."""
    rfm = run_query(SQL_PATH)
    active = rfm[rfm["frequency_365"] > 0].copy()
    active["aov_365"] = active["monetary_365"] / active["frequency_365"]
    return rfm, active


def scale_features(active: pd.DataFrame) -> np.ndarray:
    logged = np.log1p(active[FEATURES])
    return StandardScaler().fit_transform(logged)


def main() -> None:
    rfm, active = load_cluster_inputs()
    print(
        f"customers: {len(rfm):,}; clustered: {len(active):,}; "
        f"excluded (no order in window): {len(rfm) - len(active):,}"
    )
    features = scale_features(active)
    print("\n k     inertia  silhouette")
    for k in K_RANGE:
        model = KMeans(n_clusters=k, n_init=10, random_state=RANDOM_STATE).fit(features)
        score = silhouette_score(features, model.labels_)
        print(f"{k:>2}  {model.inertia_:>10,.0f}  {score:>10.3f}")


if __name__ == "__main__":
    main()