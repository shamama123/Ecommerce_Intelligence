"""Monthly revenue forecast: baselines and exponential smoothing, scored with rolling origins.

What: forecasts total revenue 1 to 3 months ahead and scores each forecast on the months that followed.
Why: shows what revenue to expect and whether a model beats simple rules; each forecast sees only its past.
Objective: Objective 6 (revenue forecasting, baselines, temporal validation, forecast accuracy).
"""
import sqlite3

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from src.build_gap_features import DB_PATH
from src.build_value_labels import LAST_DATA_DAY

HORIZON = 3
MIN_TRAIN = 24
# Months containing Prime Day (published dates, confirmed by the top days in the data).
EVENT_MONTHS = ["2018-07", "2019-07", "2020-10", "2021-06", "2022-07"]


def monthly_revenue(conn):
    orders = pd.read_sql_query("SELECT order_date, order_value FROM orders", conn)
    orders = orders[orders["order_date"] <= LAST_DATA_DAY]
    series = orders.groupby(orders["order_date"].str[:7])["order_value"].sum()
    series.index = pd.PeriodIndex(series.index, freq="M")
    return series


def naive(train, steps):
    return np.repeat(train.iloc[-1], steps)


def seasonal_naive(train, steps):
    return train.iloc[-12:].to_numpy()[:steps]


def seasonal_growth(train, steps):
    growth = train.iloc[-12:].sum() / train.iloc[-24:-12].sum()
    return seasonal_naive(train, steps) * growth


def holt_winters(train, steps):
    model = ExponentialSmoothing(
        train.to_numpy(), trend="add", damped_trend=True, seasonal="mul",
        seasonal_periods=12, initialization_method="estimated",
    )
    return model.fit().forecast(steps)


METHODS = {
    "naive": naive,
    "seasonal naive": seasonal_naive,
    "seasonal x growth": seasonal_growth,
    "holt-winters": holt_winters,
}


def rolling_forecasts(series):
    """Forecast HORIZON months from every origin; each forecast sees only the months before it."""
    rows = []
    for end in range(MIN_TRAIN, len(series) - HORIZON + 1):
        train = series.iloc[:end]
        actual = series.iloc[end:end + HORIZON]
        for name, method in METHODS.items():
            predicted = method(train, HORIZON)
            for step, (month, value) in enumerate(actual.items(), start=1):
                rows.append({
                    "method": name, "origin": str(train.index[-1]), "step": step,
                    "month": str(month), "actual": value, "forecast": predicted[step - 1],
                })
    return pd.DataFrame(rows)


def summarise(forecasts):
    forecasts = forecasts.assign(error=forecasts["forecast"] - forecasts["actual"])
    forecasts["event"] = forecasts["month"].isin(EVENT_MONTHS)
    rows = []
    for label, part in [("all months", forecasts), ("excluding event months", forecasts[~forecasts["event"]])]:
        for method, group in part.groupby("method", sort=False):
            total = group["actual"].sum()
            rows.append({
                "months": label, "method": method, "forecasts": len(group),
                "mae": group["error"].abs().mean(),
                "wape": group["error"].abs().sum() / total,
                "bias": group["error"].sum() / total,
            })
    return pd.DataFrame(rows)


def main():
    conn = sqlite3.connect(DB_PATH)
    series = monthly_revenue(conn)
    conn.close()
    forecasts = rolling_forecasts(series)
    scores = summarise(forecasts)
    forecasts.to_csv("reports/tables/revenue_forecasts.csv", index=False)
    scores.to_csv("reports/tables/revenue_forecast_scores.csv", index=False)
    print(f"months {len(series)}, {series.index[0]} to {series.index[-1]}")
    print(scores.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
