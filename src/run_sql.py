"""Run a .sql file against the project database and print the result."""
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import pandas as pd

DB_PATH = Path("data/processed/commerce.db")


def run_query(sql_path: str, db_path: Path = DB_PATH) -> pd.DataFrame:
    sql = Path(sql_path).read_text()
    with closing(sqlite3.connect(db_path)) as conn:
        return pd.read_sql_query(sql, conn)


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: python src/run_sql.py sql/<file>.sql")
    result = run_query(sys.argv[1])
    with pd.option_context("display.max_rows", 200, "display.width", 200, "display.max_columns", None):
        print(result)
    print(f"\n{len(result)} rows")


if __name__ == "__main__":
    main()