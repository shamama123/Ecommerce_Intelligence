import numpy as np

from src.build_value_labels import HORIZON_DAYS, labels_for_customer


def test_labels_count_only_orders_after_the_reference_date():
    days = np.array([0, 10, 400])
    values = np.array([1.0, 2.0, 4.0])
    out = labels_for_customer(days, values, np.array([0, 10]))
    assert out["orders_next_365"].tolist() == [1, 0]
    assert out["revenue_next_365"].tolist() == [2.0, 0.0]


def test_window_includes_the_last_day_of_the_horizon():
    days = np.array([0, HORIZON_DAYS, HORIZON_DAYS + 1])
    values = np.array([1.0, 2.0, 4.0])
    out = labels_for_customer(days, values, np.array([0]))
    assert out["orders_next_365"].tolist() == [1]
    assert out["revenue_next_365"].tolist() == [2.0]
