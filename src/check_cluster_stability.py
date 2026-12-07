"""How stable are the K-means clusters when the customers change slightly? (D-014)

Why: silhouette says clusters are weak, so stability decides whether a given number of
clusters can guide decisions. For each k the model is refit on random 80% samples and
each sample's grouping is compared with the grouping from the full data using the
adjusted Rand index (1 = identical, 0 = no better than chance).

Objective: Objective 3 (segment stability).
"""
import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score

from src.cluster_rfm import RANDOM_STATE, load_cluster_inputs, scale_features

K_VALUES = [2, 3, 4, 5, 6]
N_RESAMPLES = 20
SAMPLE_FRACTION = 0.8


def stability(features: np.ndarray, k: int, rng: np.random.Generator) -> np.ndarray:
    reference = KMeans(n_clusters=k, n_init=10, random_state=RANDOM_STATE).fit(features)
    sample_size = int(SAMPLE_FRACTION * len(features))
    scores = []
    for seed in range(N_RESAMPLES):
        rows = rng.choice(len(features), size=sample_size, replace=False)
        model = KMeans(n_clusters=k, n_init=10, random_state=seed).fit(features[rows])
        scores.append(adjusted_rand_score(reference.labels_[rows], model.labels_))
    return np.array(scores)


def main() -> None:
    _, active = load_cluster_inputs()
    features = scale_features(active)
    rng = np.random.default_rng(RANDOM_STATE)
    print(f"customers clustered: {len(features):,}; resamples per k: {N_RESAMPLES}\n")
    print(" k   mean ARI   min ARI")
    for k in K_VALUES:
        scores = stability(features, k, rng)
        print(f"{k:>2}  {scores.mean():>9.3f}  {scores.min():>8.3f}")


if __name__ == "__main__":
    main()