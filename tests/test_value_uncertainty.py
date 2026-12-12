import numpy as np

from src.value_uncertainty import score, summarise


def test_score_returns_error_and_rank_agreement():
    mae, rho = score(np.array([1.0, 2.0, 3.0]), np.array([1.0, 2.0, 4.0]))
    assert abs(mae - 1 / 3) < 1e-12 and abs(rho - 1.0) < 1e-12


def test_summarise_gives_an_interval_around_the_mean():
    table = summarise({"m": {"mae": list(range(100))}})
    row = table.iloc[0]
    assert row["ci_low"] < row["mean_difference"] < row["ci_high"]
