"""Tests for src/forecast_detail.py: origin wins, error by horizon and by season."""
import pandas as pd
import pytest

from src.forecast_detail import error_by_season, error_by_step, load_forecasts, origin_wins


def write_forecasts(tmp_path):
    rows = []
    for origin, month in [("2020-12", "2021-01"), ("2021-01", "2021-06")]:
        for method, error in [("a", 5.0), ("b", 10.0)]:
            rows.append({"method": method, "origin": origin, "step": 1, "month": month,
                         "actual": 100.0, "forecast": 100.0 + error})
    path = tmp_path / "forecasts.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    return load_forecasts(path)


def test_origin_wins_counts_origins_where_the_challenger_is_better(tmp_path):
    result = origin_wins(write_forecasts(tmp_path), challenger="a", reference="b")
    assert result == {"origins": 2, "wins": 2, "median_difference": -5.0}


def test_errors_are_cut_by_step_and_by_season(tmp_path):
    forecasts = write_forecasts(tmp_path)
    assert error_by_step(forecasts).loc["a", 1] == pytest.approx(5.0)
    season = error_by_season(forecasts)
    assert season.loc["b", "Nov-Jan"] == pytest.approx(10.0)
    assert season.loc["b", "Feb-Oct"] == pytest.approx(10.0)
