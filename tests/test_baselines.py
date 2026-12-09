import numpy as np

from src.train_baselines import evaluate, top_share_precision


def test_top_share_precision_picks_highest_scores():
    y = np.array([0] * 9 + [1])
    score = np.arange(10)
    assert top_share_precision(y, score, share=0.1) == 1.0
    assert top_share_precision(y, -score, share=0.1) == 0.0


def test_constant_score_gives_roughly_the_base_rate():
    rng = np.random.default_rng(0)
    y = (rng.random(10_000) < 0.2).astype(int)
    precision = top_share_precision(y, np.zeros(len(y)), share=0.1)
    assert abs(precision - y.mean()) < 0.05


def test_perfect_scores_give_perfect_metrics():
    y = np.array([0, 0, 0, 0, 1, 1])
    out = evaluate("perfect", y, y.astype(float), probability=True)
    assert out["roc_auc"] == 1.0
    assert out["pr_auc"] == 1.0
    assert out["brier"] == 0.0
