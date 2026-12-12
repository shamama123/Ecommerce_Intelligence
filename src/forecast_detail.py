"""Robustness of the revenue forecast comparison: origin wins, error by horizon, error by season.

What: reads the saved rolling forecasts and re-cuts the errors three ways.
Why: an average over overlapping forecasts can hide where a method wins or fails.
Objective: Objective 6 (forecast accuracy, model comparison).
"""
import pandas as pd

PATH = "reports/tables/revenue_forecasts.csv"
PEAK_MONTHS = ["11", "12", "01"]


def load_forecasts(path=PATH):
    forecasts = pd.read_csv(path)
    forecasts["abs_error"] = (forecasts["forecast"] - forecasts["actual"]).abs()
    forecasts["calendar_month"] = forecasts["month"].str[5:7]
    return forecasts


def origin_wins(forecasts, challenger="holt-winters", reference="naive"):
    """Count the origins where the challenger's mean absolute error is below the reference's."""
    per_origin = forecasts.pivot_table(index="origin", columns="method", values="abs_error", aggfunc="mean")
    difference = per_origin[challenger] - per_origin[reference]
    return {"origins": len(per_origin), "wins": int((difference < 0).sum()), "median_difference": difference.median()}


def error_by_step(forecasts):
    return forecasts.pivot_table(index="method", columns="step", values="abs_error", aggfunc="mean")


def error_by_season(forecasts):
    peak = forecasts["calendar_month"].isin(PEAK_MONTHS)
    season = peak.map({True: "Nov-Jan", False: "Feb-Oct"})
    return forecasts.assign(season=season).pivot_table(index="method", columns="season", values="abs_error", aggfunc="mean")


def main():
    forecasts = load_forecasts()
    for reference in ["naive", "seasonal x growth"]:
        print(reference, origin_wins(forecasts, reference=reference))
    by_step = error_by_step(forecasts)
    by_season = error_by_season(forecasts)
    by_step.round(0).to_csv("reports/tables/forecast_by_step.csv")
    by_season.round(0).to_csv("reports/tables/forecast_by_season.csv")
    print(by_step.round(0).to_string())
    print(by_season.round(0).to_string())
    peak = forecasts[forecasts["calendar_month"].isin(PEAK_MONTHS)]
    print("forecasts in Nov-Jan per method:", len(peak) // peak["method"].nunique())


if __name__ == "__main__":
    main()
