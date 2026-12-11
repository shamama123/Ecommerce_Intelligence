import pandas as pd
import pytest

from src.predict_value import evaluate, split_value


def test_perfect_predictions_have_no_error_and_full_rank_agreement():
    y = pd.Series(range(1, 11), dtype=float)
    row = evaluate(y, pd.DataFrame({"perfect": y})).loc["perfect"]
    assert row["mae"] == 0 and row["bias"] == 0
    assert abs(row["spearman"] - 1.0) < 1e-12
    assert abs(row["top10_capture"] - 10 / 55) < 1e-12


def test_split_refuses_overlapping_label_windows(monkeypatch):
    monkeypatch.setattr("src.predict_value.TEST_FIRST_REF", "2020-06-01")
    df = pd.DataFrame({"ref_date": pd.to_datetime(["2020-01-01", "2020-07-01"])})
    with pytest.raises(ValueError):
        split_value(df)
