import numpy as np

from src.train_boosting import build_boosting


def test_boosting_predicts_valid_probabilities():
    rng = np.random.default_rng(0)
    x = rng.random((600, 4))
    y = (x[:, 0] > 0.7).astype(int)
    p = build_boosting().fit(x, y).predict_proba(x)[:, 1]
    assert p.min() >= 0 and p.max() <= 1
    assert p[y == 1].mean() > p[y == 0].mean()
