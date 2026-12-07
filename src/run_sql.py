"""Run a .sql file against the project database and print the result.

Why: every analysis query goes through one runner, so shared settings reach all
of them the same way. The observation window end (decision D-010) is passed as
the named parameter :cutoff, so SQL files never contain the date themselves.

Objective: supports Objective 1 (SQL for extraction and aggregation).
"""
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import pandas as pd

from src.config import OBSERVATION_END

DB_PATH = Path("data/processed/commerce.db")


def run_query(sql_path: str, db_path: Path = DB_PATH) -> pd.DataFrame:
    sql = Path(sql_path).read_text()
    params = {"cutoff": OBSERVATION_END}
    with closing(sqlite3.connect(db_path)) as conn:
        return pd.read_sql_query(sql, conn, params=params)


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: python -m src.run_sql sql/<file>.sql")
    result = run_query(sys.argv[1])
    with pd.option_context("display.max_rows", 200, "display.width", 200, "display.max_columns", None):
        print(result)
    print(f"\n{len(result)} rows")


if __name__ == "__main__":
    main()