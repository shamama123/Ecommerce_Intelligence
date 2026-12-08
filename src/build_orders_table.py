"""Materialise one row per order (customer and date) as an indexed table.

Why: an order is one customer on one date (D-011). Almost every analysis needs this
list, and rebuilding it with SELECT DISTINCT on 1.85 million lines each time is slow.
Building it once, with an index on (customer_id, order_date), makes later queries fast.
All dates are stored; queries filter on the cutoff themselves (D-010).

Objective: Objective 1 (structured analytical datasets) and support for Objectives 4-6.
"""
import sqlite3
import time
from contextlib import closing
from pathlib import Path

DB_PATH = Path("data/processed/commerce.db")

BUILD_SQL = """
CREATE TABLE orders AS
SELECT customer_id,
       order_date,
       SUM(line_value) AS order_value,
       COUNT(*)        AS purchase_lines
FROM purchase_lines
GROUP BY customer_id, order_date
"""


def build(conn: sqlite3.Connection) -> None:
    conn.execute("DROP TABLE IF EXISTS orders")
    conn.execute(BUILD_SQL)
    conn.execute("CREATE UNIQUE INDEX idx_orders_customer_date ON orders(customer_id, order_date)")
    conn.commit()


def check(conn: sqlite3.Connection) -> None:
    """Compare the table with the purchase lines it was built from."""
    orders, revenue, lines = conn.execute(
        "SELECT COUNT(*), SUM(order_value), SUM(purchase_lines) FROM orders"
    ).fetchone()
    line_count, line_revenue = conn.execute(
        "SELECT COUNT(*), SUM(line_value) FROM purchase_lines"
    ).fetchone()
    distinct_orders = conn.execute(
        "SELECT COUNT(*) FROM (SELECT DISTINCT customer_id, order_date FROM purchase_lines)"
    ).fetchone()[0]

    print(f"orders          table {orders:>12,}   distinct pairs  {distinct_orders:>12,}")
    print(f"purchase lines  table {lines:>12,}   source          {line_count:>12,}")
    print(f"revenue         table {revenue:>16,.2f}   source  {line_revenue:>16,.2f}")
    assert orders == distinct_orders, "order counts differ"
    assert lines == line_count, "line counts differ"
    assert abs(revenue - line_revenue) < 1.0, "revenue differs by more than rounding"
    print("checks passed")


def main() -> None:
    start = time.perf_counter()
    with closing(sqlite3.connect(DB_PATH)) as conn:
        build(conn)
        check(conn)
    print(f"built in {time.perf_counter() - start:.1f} seconds")


if __name__ == "__main__":
    main()