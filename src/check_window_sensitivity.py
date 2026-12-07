"""Does the frequency window change who counts as a high-frequency customer? (D-013)

Why: a decision should survive a sensitivity test. If a shorter or longer window picked
out largely different top customers, the 365-day choice would matter materially.

Objective: Objective 3 (RFM frequency); a sensitivity check on a decision.
"""
import pandas as pd

from src.run_sql import run_query

SQL_PATH = "sql/17_frequency_by_window.sql"
COLUMNS = ["freq_180", "freq_365", "freq_730"]


def top_quintile(values: pd.Series) -> pd.Series:
    """True for customers in the busiest fifth (ties at the edge are included)."""
    return values >= values.quantile(0.8)


def main() -> None:
    freq = run_query(SQL_PATH)
    print("Spearman rank correlation")
    print(freq[COLUMNS].corr(method="spearman").round(2))

    base = top_quintile(freq["freq_365"])
    print(f"\ntop-quintile customers at 365 days: {int(base.sum()):,}")
    for column in ["freq_180", "freq_730"]:
        other = top_quintile(freq[column])
        shared = int((base & other).sum())
        print(
            f"top quintile at {column[5:]} days: {int(other.sum()):,}; "
            f"shared with 365 days: {shared:,} ({100 * shared / base.sum():.1f}%)"
        )


if __name__ == "__main__":
    main()