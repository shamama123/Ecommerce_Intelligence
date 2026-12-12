"""Tests for src/historical_value.py: tiers, concentration, stability and the date cutoff."""
import sqlite3

import pandas as pd
import pytest

from src.historical_value import concentration, customer_value, load_orders, year_to_year


def make_orders(revenues):
    rows = [(f"c{i}", "2021-01-01", value) for i, value in enumerate(revenues)]
    return pd.DataFrame(rows, columns=["customer_id", "order_date", "order_value"])


def test_tiers_follow_revenue_rank():
    table = customer_value(make_orders(range(1, 11)))
    assert table.loc["c9", "tier"] == "top 10%"
    assert (table["tier"] == "next 40%").sum() == 4
    assert (table["tier"] == "bottom 50%").sum() == 5


def test_equal_revenue_has_no_concentration():
    result = concentration(customer_value(make_orders([5] * 10)))
    assert result["top 10%"] == pytest.approx(0.1)
    assert result["gini"] == pytest.approx(0.0)


def test_one_customer_holds_almost_everything():
    result = concentration(customer_value(make_orders([1] * 9 + [91])))
    assert result["top 10%"] == pytest.approx(0.91)
    assert result["gini"] == pytest.approx(0.81)


def yearly(first, second):
    return pd.DataFrame({2020: first, 2021: second}, index=[f"c{i}" for i in range(10)])


def test_same_ranking_keeps_the_top_group():
    result = year_to_year(yearly(range(10), range(10)), 2020, 2021)
    assert result["top_group_kept"] == 1.0
    assert result["rank_correlation"] == pytest.approx(1.0)


def test_reversed_ranking_loses_the_top_group():
    result = year_to_year(yearly(range(10), range(9, -1, -1)), 2020, 2021)
    assert result["top_group_kept"] == 0.0
    assert result["rank_correlation"] == pytest.approx(-1.0)


def test_load_orders_applies_cutoff_and_fills_missing_values():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE orders (customer_id TEXT, order_date TEXT, order_value REAL)")
    conn.executemany(
        "INSERT INTO orders VALUES (?, ?, ?)",
        [("a", "2022-10-31", None), ("a", "2022-11-01", 50.0), ("b", "2021-05-05", 10.0)],
    )
    orders = load_orders(conn)
    assert len(orders) == 2
    assert orders["order_value"].sum() == 10.0
    assert set(orders["year"]) == {2022, 2021}
