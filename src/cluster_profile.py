"""Fit four K-means clusters, profile them and compare them with the RFM segments.

Why: stability (src/check_cluster_stability.py) supports k = 4. Profiling shows what the
clusters mean, and the comparison with the rule-based segments (D-015) shows how much of
the structure both methods agree on. Clusters are numbered 1 to 4 by median frequency,
highest first, so the output reads in a fixed order.

Objective: Objective 3 (clustering, segment profiling and comparison of methods).
"""
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score

from src.cluster_rfm import RANDOM_STATE, load_cluster_inputs, scale_features
from src.rfm_scores import load_rfm_inputs, score_rfm
from src.rfm_segments import assign_segments

K = 4


def fit_clusters(active: pd.DataFrame) -> pd.DataFrame:
    features = scale_features(active)
    model = KMeans(n_clusters=K, n_init=10, random_state=RANDOM_STATE).fit(features)
    labeled = active.copy()
    labeled["raw_label"] = model.labels_
    order = labeled.groupby("raw_label")["frequency_365"].median().sort_values(ascending=False).index
    mapping = {raw: number + 1 for number, raw in enumerate(order)}
    labeled["cluster"] = labeled["raw_label"].map(mapping)
    return labeled.drop(columns="raw_label")


def profile(labeled: pd.DataFrame) -> pd.DataFrame:
    table = labeled.groupby("cluster").agg(
        customers=("customer_id", "size"),
        revenue=("monetary_365", "sum"),
        median_recency=("recency_days", "median"),
        median_frequency=("frequency_365", "median"),
        median_aov=("aov_365", "median"),
        median_monetary=("monetary_365", "median"),
    )
    table.insert(1, "pct_customers", (100 * table["customers"] / table["customers"].sum()).round(1))
    table.insert(2, "pct_revenue", (100 * table["revenue"] / table["revenue"].sum()).round(1))
    return table.drop(columns="revenue").round(1)


def main() -> None:
    _, active = load_cluster_inputs()
    labeled = fit_clusters(active)
    segments = assign_segments(score_rfm(load_rfm_inputs()))[["customer_id", "segment"]]
    merged = labeled.merge(segments, on="customer_id", how="left", validate="one_to_one")

    with pd.option_context("display.width", 200, "display.max_columns", None):
        print(f"clustered customers: {len(labeled):,}  (shares are of these customers)\n")
        print(profile(labeled))
        print("\nClusters (rows) against rule-based segments (columns)")
        print(pd.crosstab(merged["cluster"], merged["segment"]))
    agreement = adjusted_rand_score(merged["cluster"], merged["segment"].astype(str))
    print(f"\nadjusted Rand index, clusters vs rule-based segments: {agreement:.3f}")


if __name__ == "__main__":
    main()