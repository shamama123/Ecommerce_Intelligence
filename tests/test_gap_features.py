import numpy as np

from src.build_gap_features import features_for_customer


def test_features_use_only_orders_up_to_each_reference_date():
    days = np.array([0, 50, 100, 200])
    values = np.array([1.0, 2.0, 4.0, 8.0])
    out = features_for_customer(days, values, np.array([100, 200]))
    assert out["max_gap_days"].tolist() == [50, 100]
    assert out["mean_square_gap"].tolist() == [2500, 5000]
    assert out["last_gap_days"].tolist() == [50, 100]
    assert out["orders_30"].tolist() == [1, 1]
    assert out["revenue_90"].tolist() == [6.0, 8.0]
    assert out["revenue_prev_90"].tolist() == [1.0, 6.0]
