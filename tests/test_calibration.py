import numpy as np

from src.check_calibration import (
    calibration_line,
    expected_calibration_error,
    reliability_table,
)


def test_calibrated_scores_have_small_error_and_slope_near_one():
    rng = np.random.default_rng(0)
    p = rng.uniform(0.02, 0.5, 40000)
    y = rng.binomial(1, p)
    slope, intercept = calibration_line(y, p)
    assert expected_calibration_error(reliability_table(y, p)) < 0.01
    assert abs(slope - 1) < 0.1 and abs(intercept) < 0.1


def test_overconfident_scores_have_slope_below_one():
    rng = np.random.default_rng(1)
    true_p = rng.uniform(0.1, 0.4, 40000)
    y = rng.binomial(1, true_p)
    stretched = np.clip(0.25 + 3 * (true_p - 0.25), 0.01, 0.99)
    slope, _ = calibration_line(y, stretched)
    assert slope < 0.6


def test_bins_hold_equal_numbers_of_rows():
    p = np.linspace(0.01, 0.9, 1000)
    table = reliability_table(np.zeros(1000), p)
    assert len(table) == 10 and table["rows"].nunique() == 1
