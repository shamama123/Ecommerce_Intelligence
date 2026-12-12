"""Tests for src/build_dashboard_tables.py: yearly KPIs and retention rate."""
import sqlite3

import pytest

from src.build_dashboard_tables import yearly_kpis


def make_db():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE orders (customer_id TEXT, order_date TEXT, order_value REAL)")
    rows = [("a", "2018-03-01", 10.0), ("b", "2018-04-01", 30.0), ("a", "2019-05-01", 20.0),
            ("c", "2019-06-01", 40.0), ("a", "2022-11-01", 99.0)]
    conn.executemany("INSERT INTO orders VALUES (?, ?, ?)", rows)
    return conn


def test_yearly_kpis_count_revenue_orders_and_order_value():
    table = yearly_kpis(make_db())
    assert list(table.index) == [2018, 2019]
    assert table.loc[2018, "revenue"] == pytest.approx(40.0)
    assert table.loc[2019, "aov"] == pytest.approx(30.0)
    assert table.loc[2019, "orders_per_customer"] == pytest.approx(1.0)


def test_retention_is_the_share_of_last_years_customers_who_return():
    table = yearly_kpis(make_db())
    assert table.loc[2019, "retention_rate"] == pytest.approx(0.5)
    assert table["retention_rate"].isna().iloc[0]
