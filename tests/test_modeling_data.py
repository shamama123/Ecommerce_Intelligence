import pandas as pd
import pytest

from src.modeling_data import FEATURES, add_features, split_by_time


def make_frame(orders_365=5):
    refs = pd.date_range("2021-10-01", "2022-04-01", freq="MS")
    return pd.DataFrame(
        {
            "customer_id": 1,
            "ref_date": refs,
            "n_orders": 10,
            "recency_days": 20.0,
            "tenure_days": 400.0,
            "orders_90": 3,
            "orders_prev_90": 2,
            "orders_365": orders_365,
            "revenue_365": 250.0,
            "avg_gap_days": 10.0,
            "churned": 0,
        }
    )


def test_split_leaves_a_gap_and_no_overlap():
    train, test = split_by_time(make_frame())
    assert train["ref_date"].max() <= pd.Timestamp("2021-12-01")
    assert test["ref_date"].min() >= pd.Timestamp("2022-03-01")
    assert set(train["ref_date"]).isdisjoint(set(test["ref_date"]))
    gap_dates = {pd.Timestamp("2022-01-01"), pd.Timestamp("2022-02-01")}
    assert gap_dates.isdisjoint(set(train["ref_date"]) | set(test["ref_date"]))


def test_split_rejects_overlapping_label_window():
    with pytest.raises(ValueError):
        split_by_time(make_frame(), train_last_ref="2022-01-01", test_first_ref="2022-03-01")


def test_features_exclude_identifiers_and_labels():
    assert {"customer_id", "ref_date", "churned"}.isdisjoint(FEATURES)


def test_add_features_handles_zero_orders_in_window():
    out = add_features(make_frame(orders_365=0))
    assert (out["aov_365"] == 0).all()
    assert out[FEATURES].notna().all().all()
