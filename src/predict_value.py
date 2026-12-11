"""Predict next-365-day customer revenue (predictive Customer Lifetime Value).

What: compares two naive baselines, a Poisson regression and Poisson boosting on a temporal split.
Why: CLV is useful only if it beats "next year equals last year" on customers it has not seen.
Objective: Objective 5 (predictive CLV) and Objective 6 (temporal validation).
"""
import sqlite3

import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import PoissonRegressor

from src.build_value_labels import HORIZON_DAYS
from src.modeling_data import DB_PATH, add_features, load_snapshots
from src.models import BOOSTING_DEFAULTS, make_logistic
from src.score_test import FINAL_FEATURES

VALUE_TARGET = "revenue_next_365"
TRAIN_LAST_REF = "2020-02-01"  # its labels end 2021-01-31
TEST_FIRST_REF = "2021-03-01"


def load_value_table():
    with sqlite3.connect(DB_PATH) as conn:
        labels = pd.read_sql_query("SELECT * FROM value_labels", conn)
    labels["ref_date"] = pd.to_datetime(labels["ref_date"])
    snapshots = add_features(load_snapshots())
    return snapshots.merge(labels, on=["customer_id", "ref_date"], how="inner")


def split_value(df):
    """Train and test rows; refuses a split whose training labels reach into the test period."""
    train_last, test_first = pd.Timestamp(TRAIN_LAST_REF), pd.Timestamp(TEST_FIRST_REF)
    if train_last + pd.Timedelta(days=HORIZON_DAYS) > test_first:
        raise ValueError("training labels overlap the test period")
    return df[df["ref_date"] <= train_last], df[df["ref_date"] >= test_first]


def fit_predict(train, test):
    """Test-row predictions from two baselines and two fitted models."""
    growth = train[VALUE_TARGET].sum() / train["revenue_365"].sum()
    X_train, X_test = train[FINAL_FEATURES], test[FINAL_FEATURES]
    poisson = make_logistic(FINAL_FEATURES).set_params(model=PoissonRegressor(alpha=1e-4, max_iter=1000))
    boosting = HistGradientBoostingRegressor(loss="poisson", **BOOSTING_DEFAULTS)
    predictions = {
        "last year": test["revenue_365"].to_numpy(),
        "last year x training growth": test["revenue_365"].to_numpy() * growth,
        "poisson regression": poisson.fit(X_train, train[VALUE_TARGET]).predict(X_test),
        "poisson boosting": boosting.fit(X_train, train[VALUE_TARGET]).predict(X_test),
    }
    return pd.DataFrame(predictions, index=test.index), growth


def evaluate(y, predictions):
    """One row per model: error, bias, rank agreement and share of revenue in the top tenth."""
    rows = []
    for name, p in predictions.items():
        top = p.nlargest(len(y) // 10).index
        rows.append({
            "model": name,
            "mae": (p - y).abs().mean(),
            "wape": (p - y).abs().sum() / y.sum(),
            "bias": p.sum() / y.sum() - 1,
            "spearman": p.corr(y, method="spearman"),
            "top10_capture": y.loc[top].sum() / y.sum(),
        })
    return pd.DataFrame(rows).set_index("model")


def main():
    df = load_value_table()
    train, test = split_value(df)
    print(f"rows {len(df):,}; train {len(train):,}; test {len(test):,}; "
          f"test refs {test['ref_date'].min():%Y-%m-%d} to {test['ref_date'].max():%Y-%m-%d}")
    predictions, growth = fit_predict(train, test)
    actual_growth = test[VALUE_TARGET].sum() / test["revenue_365"].sum()
    print(f"growth factor: training {growth:.3f}, test (actual) {actual_growth:.3f}")
    table = evaluate(test[VALUE_TARGET], predictions)
    print(table.round(3).to_string())
    table.to_csv("reports/tables/value_model.csv")


if __name__ == "__main__":
    main()
