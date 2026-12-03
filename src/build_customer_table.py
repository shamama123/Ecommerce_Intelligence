"""Materialise the customer-level summary table from its SQL definition."""
import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path("data/processed/commerce.db")
SQL_PATH = Path("sql/05_customer_summary.sql")
TABLE = "customer_summary"
CUTOFF = "2022-10-31"  # must equal the cutoff in the SQL file: the checks below fail if it does not


def build(conn: sqlite3.Connection, sql_path: Path = SQL_PATH, table: str = TABLE) -> None:
    query = sql_path.read_text().strip().rstrip(";")
    conn.execute(f"DROP TABLE IF EXISTS {table}")
    conn.execute(f"CREATE TABLE {table} AS {query}")
    conn.execute(f"CREATE UNIQUE INDEX idx_{table}_customer ON {table}(customer_id)")
    conn.commit()


def check(conn: sqlite3.Connection, table: str = TABLE) -> None:
    """Recompute the totals directly from purchase_lines and compare."""
    customers = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    all_customers = conn.execute("SELECT COUNT(DISTINCT customer_id) FROM purchase_lines").fetchone()[0]
    table_revenue, table_orders = conn.execute(f"SELECT SUM(revenue), SUM(orders) FROM {table}").fetchone()
    direct_revenue = conn.execute(
        "SELECT SUM(line_value) FROM purchase_lines WHERE order_date <= ?", (CUTOFF,)
    ).fetchone()[0]
    direct_orders = conn.execute(
        "SELECT COUNT(*) FROM (SELECT DISTINCT customer_id, order_date "
        "FROM purchase_lines WHERE order_date <= ?)", (CUTOFF,)
    ).fetchone()[0]

    print(f"customers   in table {customers:>10,}   with any purchase {all_customers:>10,}")
    print(f"orders      table    {table_orders:>10,}   direct           {direct_orders:>10,}")
    print(f"revenue     table    {table_revenue:>14,.2f}   direct   {direct_revenue:>14,.2f}")
    assert table_orders == direct_orders, "order counts differ"
    assert abs(table_revenue - direct_revenue) < 1.0, "revenue differs by more than rounding"
    print("checks passed")


def main() -> None:
    with closing(sqlite3.connect(DB_PATH)) as conn:
        build(conn)
        check(conn)


if __name__ == "__main__":
    main()