"""Profile a raw CSV file: shape, dtypes, missing values, duplicates, date range."""
import sys

import pandas as pd

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 50)


def main(path: str) -> None:
    df = pd.read_csv(path, low_memory=False)
    print("shape:", df.shape)
    print("\ndtypes:\n", df.dtypes)
    print("\nmissing values:\n", df.isna().sum())
    print("\nunique values per column:\n", df.nunique())
    print("\nfully duplicated rows:", df.duplicated().sum())
    print("\nnumeric summary:\n", df.describe().T)
    for col in df.columns:
        if "date" in col.lower():
            parsed = pd.to_datetime(df[col], errors="coerce")
            print(f"\n{col}: min={parsed.min()}, max={parsed.max()}, unparseable={parsed.isna().sum()}")


if __name__ == "__main__":
    main(sys.argv[1])
