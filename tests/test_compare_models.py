import numpy as np
import pandas as pd

from src.compare_models import bootstrap_intervals, top_decile


def test_top_decile_finds_the_highest_scores():
    y = np.array([1, 0, 0, 0, 0, 0, 0, 0, 0, 0])
    score = np.arange(10)[::-1].astype(float)
    precision, capture = top_decile(y, score)
    assert precision == 1.0 and capture == 1.0


def test_bootstrap_interval_is_ordered_and_per_score():
    rng = np.random.default_rng(0)
    frame = pd.DataFrame({
        "customer_id": np.repeat(np.arange(50), 4),
        "churned": rng.integers(0, 2, 200),
        "score": rng.random(200),
    })
    result = bootstrap_intervals(frame, ["score"])
    low, high = result["score"]
    assert 0 <= low <= high <= 1
