"""Load the cleaned purchase lines into a SQLite database."""
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

CLEAN_PATH = Path("data/processed/purchases_clean.parquet")
DB_PATH = Path("data/processed/commerce.db")
TABLE = "purchase_lines"


def load_clean(path: Path = CLEAN_PATH) -> pd.DataFrame:
    return pd.read_parquet(path)


def prepare_for_sqlite(df: pd.DataFrame) -> pd.DataFrame:
    """SQLite has no date or boolean type, so store dates as ISO text and flags as 0/1."""
    out = df.copy()
    out["order_date"] = out["order_date"].dt.strftime("%Y-%m-%d")
    out["is_gift_card"] = out["is_gift_card"].astype(int)
    return out


def write_table(df: pd.DataFrame, db_path: Path = DB_PATH, table: str = TABLE) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db_path)) as conn:
        df.to_sql(table, conn, if_exists="replace", index=False, chunksize=100_000)
        conn.execute(f"CREATE INDEX idx_{table}_customer ON {table}(customer_id)")
        conn.execute(f"CREATE INDEX idx_{table}_date ON {table}(order_date)")
        conn.commit()


def check(df: pd.DataFrame, db_path: Path = DB_PATH, table: str = TABLE) -> None:
    """Compare the database with the parquet file it came from."""
    with closing(sqlite3.connect(db_path)) as conn:
        rows, first, last, total = conn.execute(
            f"SELECT COUNT(*), MIN(order_date), MAX(order_date), SUM(line_value) FROM {table}"
        ).fetchone()
    print(f"rows      parquet {len(df):>12,}   sqlite {rows:>12,}")
    print(f"revenue   parquet {df['line_value'].sum():>15,.2f}   sqlite {total:>15,.2f}")
    print(f"dates     {first} to {last}")


def main() -> None:
    clean = load_clean()
    write_table(prepare_for_sqlite(clean))
    check(clean)
    print(f"database written to {DB_PATH}")


if __name__ == "__main__":
    main()