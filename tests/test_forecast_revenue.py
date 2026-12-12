"""Tests for src/forecast_revenue.py: series, baselines, rolling evaluation and scoring."""
import sqlite3

import pandas as pd
import pytest

from src import forecast_revenue as fr


def make_series(values, start="2019-01"):
    return pd.Series(values, index=pd.period_range(start, periods=len(values), freq="M"), dtype=float)


def test_monthly_revenue_sums_by_month_and_applies_cutoff():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE orders (customer_id TEXT, order_date TEXT, order_value REAL)")
    conn.executemany(
        "INSERT INTO orders VALUES (?, ?, ?)",
        [("a", "2022-09-05", 10.0), ("b", "2022-09-20", 5.0), ("a", "2022-10-31", 7.0), ("a", "2022-11-01", 99.0)],
    )
    series = fr.monthly_revenue(conn)
    assert list(series.index.astype(str)) == ["2022-09", "2022-10"]
    assert list(series.values) == [15.0, 7.0]


def test_baselines_repeat_the_right_history():
    series = make_series(range(1, 25))
    assert list(fr.naive(series, 3)) == [24, 24, 24]
    assert list(fr.seasonal_naive(series, 3)) == [13, 14, 15]
    doubling = make_series(list(range(1, 13)) + list(range(2, 26, 2)))
    assert list(fr.seasonal_growth(doubling, 2)) == pytest.approx([4, 8])


def test_rolling_forecasts_never_use_the_future(monkeypatch):
    monkeypatch.setattr(fr, "METHODS", {"naive": fr.naive})
    series = make_series(range(1, 41))
    result = fr.rolling_forecasts(series)
    assert len(result) == (40 - fr.MIN_TRAIN - fr.HORIZON + 1) * fr.HORIZON
    first = result[result["step"] == 1].iloc[0]
    assert first["forecast"] == series.iloc[fr.MIN_TRAIN - 1]
    assert first["actual"] == series.iloc[fr.MIN_TRAIN]
    assert (result["forecast"] < result["actual"]).all()


def test_summary_counts_and_event_exclusion():
    months = ["2021-05", "2021-06", "2021-07"]
    rows = [{"method": "m", "step": 1, "month": m, "actual": 100.0, "forecast": 110.0} for m in months]
    result = fr.summarise(pd.DataFrame(rows))
    counts = dict(zip(result["months"], result["forecasts"]))
    assert counts == {"all months": 3, "excluding event months": 2}
    assert result["mae"].iloc[0] == pytest.approx(10.0)
    assert result["bias"].iloc[0] == pytest.approx(0.1)
