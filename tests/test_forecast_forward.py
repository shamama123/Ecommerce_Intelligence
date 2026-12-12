"""Tests for src/forecast_forward.py: error band and forward forecast."""
import pandas as pd
import pytest

from src import forecast_forward as ff


def toy_forecasts():
    rows = []
    for step in (1, 2, 3):
        for actual in range(80, 121, 10):
            rows.append({"method": "holt-winters", "step": step, "actual": float(actual), "forecast": 100.0})
    return pd.DataFrame(rows)


def test_band_uses_quantiles_of_actual_over_forecast():
    band = ff.error_band(toy_forecasts())
    assert band.loc[1, 0.1] == pytest.approx(0.84)
    assert band.loc[1, 0.9] == pytest.approx(1.16)


def test_forward_forecast_uses_the_next_months_and_scales_the_band(monkeypatch):
    monkeypatch.setattr(ff, "METHODS", {"holt-winters": lambda train, steps: [100.0] * steps})
    series = pd.Series(1.0, index=pd.period_range("2020-01", periods=30, freq="M"))
    result = ff.forward_forecast(series, toy_forecasts())
    assert list(result["month"]) == ["2022-07", "2022-08", "2022-09"]
    assert result["low"].iloc[0] == pytest.approx(84.0)
    assert result["high"].iloc[0] == pytest.approx(116.0)
