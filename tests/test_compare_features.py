import numpy as np
import pandas as pd

from src.compare_features import add_extra_features, bootstrap_difference


def test_extra_features_values():
    df = pd.DataFrame(
        {
            "mean_square_gap": [100.0],
            "avg_gap_days": [10.0],
            "last_gap_days": [5.0],
            "recency_days": [20.0],
            "max_gap_days": [40.0],
            "revenue_90": [300.0],
            "revenue_prev_90": [200.0],
        }
    )
    out = add_extra_features(df)
    assert out.loc[0, "gap_sd_days"] == 0.0
    assert out.loc[0, "silence_vs_max_gap"] == 0.5
    assert out.loc[0, "revenue_trend"] == 100.0
    assert np.isfinite(out.to_numpy()).all()


def test_bootstrap_of_identical_scores_is_zero():
    rng = np.random.default_rng(0)
    y = (rng.random(400) < 0.3).astype(int)
    score = rng.random(400)
    customers = np.repeat(np.arange(40), 10)
    mean, low, high = bootstrap_difference(y, score, score, customers, n_boot=20)
    assert mean == 0.0 and low == 0.0 and high == 0.0
