"""Forward revenue forecast for the three months after the cutoff, with an empirical error band.

What: fits Holt-Winters on the full monthly series and forecasts Nov 2022 to Jan 2023; the band comes from rolling-origin errors.
Why: gives planners a number and an honest range; data after the cutoff is incomplete (D-010), so it cannot check the forecast.
Objective: Objective 6 (revenue forecasting, forecast accuracy).
"""
import sqlite3

import pandas as pd

from src.build_gap_features import DB_PATH
from src.forecast_revenue import HORIZON, METHODS, monthly_revenue

BAND = (0.10, 0.90)


def error_band(forecasts, method="holt-winters", band=BAND):
    """Quantiles of actual / forecast at each horizon step, from the rolling-origin results."""
    part = forecasts[forecasts["method"] == method].copy()
    part["ratio"] = part["actual"] / part["forecast"]
    return part.groupby("step")["ratio"].quantile(list(band)).unstack()


def forward_forecast(series, forecasts):
    months = pd.period_range(series.index[-1] + 1, periods=HORIZON, freq="M")
    ratios = error_band(forecasts)
    predictions = {name: method(series, HORIZON) for name, method in METHODS.items()}
    rows = []
    for step, month in enumerate(months, start=1):
        row = {"month": str(month), "step": step}
        row.update({name: values[step - 1] for name, values in predictions.items()})
        low, high = ratios.loc[step]
        row["low"], row["high"] = row["holt-winters"] * low, row["holt-winters"] * high
        rows.append(row)
    return pd.DataFrame(rows)


def main():
    conn = sqlite3.connect(DB_PATH)
    series = monthly_revenue(conn)
    conn.close()
    forecasts = pd.read_csv("reports/tables/revenue_forecasts.csv")
    result = forward_forecast(series, forecasts)
    result["last_year"] = series.reindex(pd.PeriodIndex(result["month"], freq="M") - 12).to_numpy()
    result.to_csv("reports/tables/revenue_forward.csv", index=False)
    print(result.round(0).to_string(index=False))


if __name__ == "__main__":
    main()
