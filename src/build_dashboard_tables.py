"""Aggregate tables for the dashboard: yearly KPIs, monthly revenue and the churn-rate trend.

What: writes small CSVs of aggregates (no customer-level data) from the local database.
Why: the dashboard reads saved files only, so it runs from a fresh clone and cannot drift from the analysis.
Objective: Objective 2 (revenue, order value, retention KPIs) and Objective 8 (dashboard inputs).
"""
import sqlite3

import pandas as pd

from src.build_gap_features import DB_PATH
from src.build_value_labels import LAST_DATA_DAY
from src.train_baselines import ACTIVE_DAYS

TABLES = "reports/tables/"
YEARLY_SQL = """
SELECT CAST(substr(order_date, 1, 4) AS INTEGER) AS year, SUM(order_value) AS revenue,
       COUNT(*) AS orders, COUNT(DISTINCT customer_id) AS active_customers,
       COUNT(DISTINCT substr(order_date, 1, 7)) AS months_covered
FROM orders WHERE order_date <= :cutoff GROUP BY year ORDER BY year
"""
MONTHLY_SQL = """
SELECT substr(order_date, 1, 7) AS month, SUM(order_value) AS revenue,
       COUNT(*) AS orders, COUNT(DISTINCT customer_id) AS active_customers
FROM orders WHERE order_date <= :cutoff GROUP BY month ORDER BY month
"""
CARRIED_SQL = """
WITH active AS (
    SELECT DISTINCT customer_id, CAST(substr(order_date, 1, 4) AS INTEGER) AS year
    FROM orders WHERE order_date <= :cutoff
)
SELECT cur.customer_id, cur.year FROM active AS cur
JOIN active AS prev ON prev.customer_id = cur.customer_id AND prev.year = cur.year - 1
"""


def yearly_kpis(conn):
    params = {"cutoff": LAST_DATA_DAY}
    table = pd.read_sql_query(YEARLY_SQL, conn, params=params).set_index("year")
    carried = pd.read_sql_query(CARRIED_SQL, conn, params=params).groupby("year")["customer_id"].nunique()
    table["aov"] = table["revenue"] / table["orders"]
    table["orders_per_customer"] = table["orders"] / table["active_customers"]
    table["retention_rate"] = carried / table["active_customers"].shift(1)
    return table


def churn_trend(conn):
    sql = (
        "SELECT ref_date, COUNT(*) AS active_snapshots, AVG(churned) AS churn_rate "
        f"FROM churn_model_table WHERE recency_days < {ACTIVE_DAYS} GROUP BY ref_date ORDER BY ref_date"
    )
    return pd.read_sql_query(sql, conn)


def main():
    conn = sqlite3.connect(DB_PATH)
    monthly = pd.read_sql_query(MONTHLY_SQL, conn, params={"cutoff": LAST_DATA_DAY})
    yearly = yearly_kpis(conn)
    trend = churn_trend(conn)
    conn.close()
    monthly.to_csv(TABLES + "monthly_revenue.csv", index=False)
    yearly.to_csv(TABLES + "yearly_kpis.csv")
    trend.to_csv(TABLES + "churn_trend.csv", index=False)
    print(yearly.round(3).to_string())
    print(f"overall average order value {yearly['revenue'].sum() / yearly['orders'].sum():.2f}")
    print(trend.round(3).tail(8).to_string(index=False))


if __name__ == "__main__":
    main()
