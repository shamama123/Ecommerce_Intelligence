"""Interactive commercial KPI dashboard (Streamlit). Reads saved tables only; computes nothing new.

What: six tabs over the saved result tables.
Why: lets a non-technical reader explore the findings; every number comes from a tested script.
Objective: Objective 8 (interactive KPI dashboard).
Run: python -m streamlit run dashboard/app.py
"""
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dashboard import data  # noqa: E402

SEGMENTS = ["Champions", "Regular", "Light", "Slipping", "At risk", "Inactive"]
METHODS = ["naive", "seasonal naive", "seasonal x growth", "holt-winters"]
METHOD_COLORS = ["#9c9c9c", "#00b894", "#f47230", "#257de0"]
METHOD_TEXT = {
    "naive": "Repeats the last month's revenue for every future month.",
    "seasonal naive": "Repeats the same month from last year.",
    "seasonal x growth": "Same month last year, adjusted for recent growth.",
    "holt-winters": "Projects the recent level, a damped trend and the yearly pattern forward.",
}

st.set_page_config(page_title="Commercial Intelligence", layout="wide")


@st.cache_data
def table(name):
    return data.load(name)


def with_dates(frame, column):
    """Copy of a table with a text date column turned into real dates, so the chart axes line up."""
    frame = frame.copy()
    frame[column] = pd.to_datetime(frame[column])
    return frame


def render(frame, formats, index=False):
    """Show a table with fixed number formats; missing values show as a dash."""
    st.dataframe(frame.style.format(formats, na_rep="–"), hide_index=not index)


st.title("Commercial Intelligence Platform")
st.caption("Open E-commerce 1.0: purchases of a fixed panel of about 5,000 consumers, 2018 to October 2022. Revenue is spending, not profit.")
tabs = st.tabs(["Overview", "Segments", "Churn", "Forecast", "Business case", "Method and limits"])

with tabs[0]:
    yearly = table("yearly_kpis").copy()
    labels = []
    for year, months in zip(yearly["year"], yearly["months_covered"]):
        labels.append(f"{year}*" if months < 12 else str(year))
    yearly["label"] = labels
    full = yearly[yearly["months_covered"] == 12]
    last, before = full.iloc[-1], full.iloc[-2]
    st.subheader(f"Last full year: {int(last['year'])}, change against {int(before['year'])}")
    tiles = [
        ("Revenue", "revenue", "{:,.0f}"),
        ("Orders", "orders", "{:,.0f}"),
        ("Active customers", "active_customers", "{:,.0f}"),
        ("Average order value", "aov", "{:.2f}"),
    ]
    cols = st.columns(5)
    for col, (title, key, fmt) in zip(cols, tiles):
        change = last[key] / before[key] - 1
        col.metric(title, fmt.format(last[key]), f"{change:+.1%}")
    cols[4].metric(
        "Retention rate",
        f"{last['retention_rate']:.1%}",
        f"{(last['retention_rate'] - before['retention_rate']) * 100:+.1f} pts",
        help="Share of the previous year's active customers who ordered again this year.",
    )
    st.subheader("Revenue by year")
    bars = alt.Chart(yearly).mark_bar().encode(
        x=alt.X("label:N", title=None, sort=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("revenue:Q", title="Revenue", scale=alt.Scale(zero=True)),
    )
    st.altair_chart(bars)
    st.caption("2022\\* covers January to October only (10 of 12 months).")
    st.subheader("Monthly revenue")
    monthly = with_dates(table("monthly_revenue"), "month")
    line = alt.Chart(monthly).mark_line().encode(
        x=alt.X("month:T", title=None),
        y=alt.Y("revenue:Q", title="Revenue", scale=alt.Scale(zero=True)),
    )
    st.altair_chart(line)
    st.caption("Months after October 2022 are left out because the source data is incomplete there (D-010).")

with tabs[1]:
    seg = table("segment_value").copy()
    conc = table("value_concentration")["value"]
    st.subheader("How concentrated is lifetime revenue?")
    pieces = [
        ("Top 1% of customers: share of revenue", "top 1%", "{:.1%}"),
        ("Top 10% of customers: share of revenue", "top 10%", "{:.1%}"),
        ("Top 20% of customers: share of revenue", "top 20%", "{:.1%}"),
        ("Gini coefficient (0 equal, 1 one customer)", "gini", "{:.2f}"),
    ]
    for col, (title, key, fmt) in zip(st.columns(4), pieces):
        col.metric(title, fmt.format(conc[key]))
    st.caption("Lifetime revenue is all spending from 2018 to October 2022 for customers who ordered before the cutoff. Longer-standing customers have had more time to spend.")
    st.subheader("Customers and lifetime revenue by RFM segment")
    champions = seg[seg["segment"] == "Champions"].iloc[0]
    st.markdown(f"Champions are **{champions['customers'] / seg['customers'].sum():.0%}** of customers and hold **{champions['revenue_share']:.0%}** of lifetime revenue.")
    seg["Share of customers"] = seg["customers"] / seg["customers"].sum()
    seg["Share of lifetime revenue"] = seg["revenue_share"]
    long = seg.melt(
        id_vars="segment",
        value_vars=["Share of customers", "Share of lifetime revenue"],
        var_name="measure",
        value_name="share",
    )
    shares = alt.Chart(long).mark_bar().encode(
        x=alt.X("segment:N", sort=SEGMENTS, title=None, axis=alt.Axis(labelAngle=0)),
        xOffset=alt.XOffset("measure:N"),
        y=alt.Y("share:Q", title=None, axis=alt.Axis(format="%")),
        color=alt.Color("measure:N", title=None, legend=alt.Legend(orient="top")),
        tooltip=[
            alt.Tooltip("segment:N", title="Segment"),
            alt.Tooltip("measure:N", title="Measure"),
            alt.Tooltip("share:Q", title="Share", format=".1%"),
        ],
    )
    st.altair_chart(shares)
    st.subheader("Typical lifetime revenue per customer")
    base = alt.Chart(seg).encode(y=alt.Y("segment:N", sort=SEGMENTS, title=None))
    rule = base.mark_rule().encode(
        x=alt.X("median_low:Q", title="Median lifetime revenue", scale=alt.Scale(zero=True)),
        x2="median_high:Q",
    )
    dot = base.mark_point(filled=True, size=80).encode(x="median_revenue:Q")
    st.altair_chart((rule + dot).properties(height=260))
    st.caption("The dot is the median; the line is its bootstrap interval. Segments are built from the same purchase features as revenue, so the differences describe the segments and are not a discovery.")
    segment_table = seg[["segment", "customers", "median_revenue"]].rename(columns={"segment": "Segment", "customers": "Customers", "median_revenue": "Median lifetime revenue"})
    segment_table["Share of lifetime revenue (%)"] = seg["revenue_share"] * 100
    segment_table["Share of earlier revenue (%)"] = seg["earlier_share"] * 100
    render(segment_table, {"Customers": "{:,.0f}", "Median lifetime revenue": "{:,.0f}", "Share of lifetime revenue (%)": "{:.1f}", "Share of earlier revenue (%)": "{:.1f}"})
    st.caption("Earlier revenue leaves out each customer's last 365 days before the cutoff, so the segment shares do not depend on the most recent year alone.")
    st.subheader("Value tiers")
    tiers = table("value_tiers")[["tier", "customers", "median_revenue", "revenue_share"]].copy()
    tiers["revenue_share"] = tiers["revenue_share"] * 100
    tiers = tiers.rename(columns={"tier": "Tier", "customers": "Customers", "median_revenue": "Median lifetime revenue", "revenue_share": "Share of lifetime revenue (%)"})
    render(tiers, {"Customers": "{:,.0f}", "Median lifetime revenue": "{:,.0f}", "Share of lifetime revenue (%)": "{:.1f}"})
    st.caption("Tiers use whole-customer cutoffs (501 customers in the top tier), so the top 10% reads 36.2% here and 36.3% in the exact figure above.")

with tabs[2]:
    trend = with_dates(table("churn_trend"), "ref_date")
    dec = table("decile_intervals")
    models = table("model_comparison")
    overall = (dec["rows"] * dec["churn_rate"]).sum() / dec["rows"].sum()
    top = dec[dec["decile"] == dec["decile"].max()].iloc[0]
    st.subheader("Behavioural churn proxy")
    st.markdown("A customer counts as churned when no order follows within 90 days of a reference date. Only customers with at least 3 earlier orders are scored. This is inactivity, not a confirmed cancellation (D-017).")
    cols = st.columns(3)
    cols[0].metric("Churn rate, test period", f"{overall:.1%}")
    interval = f"{top['cluster_low']:.1%} to {top['cluster_high']:.1%} (customer-level bootstrap)"
    cols[1].metric("Highest-risk decile", f"{top['churn_rate']:.1%}", help=interval)
    cols[2].metric("Highest-risk decile vs overall", f"{top['churn_rate'] / overall:.1f}x")
    st.subheader("Churn rate by reference date")
    trend_line = alt.Chart(trend).mark_line().encode(
        x=alt.X("ref_date:T", title=None, axis=alt.Axis(format="%Y", tickCount="year")),
        y=alt.Y("churn_rate:Q", title="Churn rate", axis=alt.Axis(format="%"), scale=alt.Scale(zero=True)),
    )
    test_window = alt.Data(values=[{
        "start": "2022-03-01T00:00:00",
        "end": "2022-08-01T00:00:00",
        "label": "Test period",
        "dates": "2022-03-01 to 2022-08-01",
    }])
    band = alt.Chart(test_window).mark_rect(color="#878787", opacity=0.15).encode(
        x="start:T",
        x2="end:T",
        tooltip=[alt.Tooltip("label:N", title="Period"), alt.Tooltip("dates:N", title="Dates")],
    )
    st.altair_chart(band + trend_line)
    st.caption("The grey band is the test period (reference dates 2022-03-01 to 2022-08-01); hover over it for the dates. The model is trained on earlier dates only, with a gap between (D-019).")
    st.subheader("Churn rate by predicted-risk decile (test period)")
    dbase = alt.Chart(dec).encode(x=alt.X("decile:O", title="Risk decile (10 = highest predicted risk)", axis=alt.Axis(labelAngle=0)))
    bars = dbase.mark_bar().encode(y=alt.Y("churn_rate:Q", title="Churn rate", axis=alt.Axis(format="%")))
    whiskers = dbase.mark_rule().encode(y="cluster_low:Q", y2="cluster_high:Q")
    st.altair_chart(bars + whiskers)
    ranges = [f"{low:.1%} to {high:.1%}" for low, high in zip(dec["cluster_low"], dec["cluster_high"])]
    decile_table = dec[["decile", "rows", "customers"]].rename(columns={"decile": "Decile", "rows": "Snapshots", "customers": "Distinct customers"})
    decile_table["Churn rate (%)"] = dec["churn_rate"] * 100
    decile_table["Bootstrap interval"] = ranges
    render(decile_table, {"Snapshots": "{:,.0f}", "Distinct customers": "{:,.0f}", "Churn rate (%)": "{:.1f}"})
    st.caption(f"The interval is a customer-level bootstrap, because one customer appears in many snapshots; in decile 10 it is {top['width_ratio']:.1f} times wider than a naive interval. Deciles 1 and 2 had no churners, so their intervals collapse to zero, and the bootstrap is too narrow for the rare events in deciles 3 to 5.")
    st.subheader("Model comparison (test period)")
    order = list(models["model"])
    mbase = alt.Chart(models).encode(y=alt.Y("model:N", sort=order, title=None, axis=alt.Axis(labelLimit=300)))
    mrule = mbase.mark_rule().encode(
        x=alt.X("ci_low:Q", title="PR-AUC (dot) with its interval", scale=alt.Scale(zero=True)),
        x2="ci_high:Q",
    )
    mdot = mbase.mark_point(filled=True, size=80).encode(x="pr_auc:Q")
    st.altair_chart((mrule + mdot).properties(height=200))
    scores = models[["model", "pr_auc", "roc_auc", "top10_precision", "top10_capture", "mean_predicted", "ece"]]
    scores = scores.rename(columns={"model": "Model", "pr_auc": "PR-AUC", "roc_auc": "ROC-AUC", "top10_precision": "Precision, top 10%", "top10_capture": "Churners captured, top 10%", "mean_predicted": "Mean predicted churn", "ece": "Calibration error"})
    render(scores, {name: "{:.3f}" for name in scores.columns if name != "Model"})
    predicted = models.set_index("model")["mean_predicted"]
    st.caption(f"A model with no skill scores about {overall:.1%} PR-AUC, the churn rate. Logistic regression is the final model; boosting is a cross-check and is not clearly better, since the intervals overlap. Both under-predict the churn level (mean predicted {predicted['logistic']:.1%} and {predicted['boosting']:.1%} against {overall:.1%} observed); the cause is not established. The rules give no probabilities, so they have no predicted level or calibration error.")
    st.subheader("What drives the predictions: feature groups")
    groups = table("shap_groups").rename_axis("group").reset_index()
    long_groups = groups.melt(id_vars="group", value_vars=["logistic", "boosting"], var_name="model", value_name="importance")
    drivers = alt.Chart(long_groups).mark_bar().encode(
        y=alt.Y("group:N", sort=list(groups["group"]), title=None, axis=alt.Axis(labelLimit=300)),
        x=alt.X("importance:Q", title="Importance (summed SHAP values of the group)"),
        yOffset=alt.YOffset("model:N", sort=["logistic", "boosting"]),
        color=alt.Color("model:N", title=None, sort=["logistic", "boosting"], legend=alt.Legend(orient="top")),
    )
    st.altair_chart(drivers)
    agree = groups.set_index("group")["shap_corr"]
    st.caption(f"A group's value is the sum of its features' SHAP values, because single-feature rankings disagree between the models (D-025). Per customer, the two models agree on the groups that carry the prediction (correlation {agree['frequency and volume']:.2f} for frequency and volume, {agree['silence']:.2f} for silence). These are associations inside the model, not causes of churn.")

with tabs[3]:
    hist = with_dates(table("monthly_revenue"), "month")
    scores = table("revenue_forecast_scores")
    season = table("forecast_by_season")
    fwd = with_dates(table("revenue_forward"), "month")
    span = f"{fwd['month'].iloc[0]:%b %Y} to {fwd['month'].iloc[-1]:%b %Y}"
    hw_total = fwd["holt-winters"].sum()
    year_ago = fwd["last_year"].sum()
    st.subheader("Next three months: a planning scenario")
    cols = st.columns(3)
    cols[0].metric(f"Forecast, {span}", f"{hw_total:,.0f}", f"{hw_total / year_ago - 1:+.1%} vs a year earlier", help="Holt-Winters method, the method with the lowest past error.")
    cols[1].metric("Same months a year earlier", f"{year_ago:,.0f}")
    cols[2].metric("Flat (naive) forecast", f"{fwd['naive'].sum():,.0f}")
    past_error = scores[scores["months"] == "all months"].set_index("method")["mae"]
    lines = fwd.melt(id_vars="month", value_vars=METHODS, var_name="method", value_name="revenue")
    lines["what"] = lines["method"].map(METHOD_TEXT)
    lines["past_error"] = lines["method"].map(past_error)
    method_tip = [
        alt.Tooltip("method:N", title="Method"),
        alt.Tooltip("what:N", title="What it does"),
        alt.Tooltip("past_error:Q", title="Past error (lower is better)", format=",.0f"),
    ]
    point_tip = [
        alt.Tooltip("month:T", title="Month", format="%b %Y"),
        alt.Tooltip("revenue:Q", title="Forecast", format=",.0f"),
    ] + method_tip
    month_axis = alt.Axis(format="%b %Y", tickCount={"interval": "month", "step": 6}, labelAngle=0)
    x_month = alt.X("month:T", title=None, axis=month_axis)
    past = alt.Chart(hist.tail(36)).mark_line(color="#555555").encode(
        x=x_month,
        y=alt.Y("revenue:Q", title="Revenue", scale=alt.Scale(zero=True)),
    )
    divider = hist["month"].max() + (fwd["month"].min() - hist["month"].max()) / 2
    divider_frame = pd.DataFrame({"x": [divider]})
    divider_rule = alt.Chart(divider_frame).mark_rule(color="#666666", strokeDash=[2, 4]).encode(x="x:T")
    actual_label = alt.Chart(divider_frame).mark_text(align="right", baseline="top", dx=-6, color="#666666").encode(x="x:T", y=alt.value(2), text=alt.value("actual"))
    forecast_label = alt.Chart(divider_frame).mark_text(align="left", baseline="top", dx=6, color="#666666").encode(x="x:T", y=alt.value(2), text=alt.value("forecast"))
    colour = alt.Color(
        "method:N",
        title=None,
        sort=METHODS,
        scale=alt.Scale(domain=METHODS, range=METHOD_COLORS),
        legend=alt.Legend(orient="top"),
    )
    future = alt.Chart(lines).encode(
        x=x_month,
        y=alt.Y("revenue:Q", title="Revenue", scale=alt.Scale(zero=True)),
        color=colour,
    )
    future_line = future.mark_line().encode(
        size=alt.Size("method:N", scale=alt.Scale(domain=METHODS, range=[2, 2, 2, 3.5]), legend=None),
        tooltip=method_tip,
    )
    future_points = future.mark_point(filled=True, size=70, opacity=1).encode(tooltip=point_tip)
    st.altair_chart(past + divider_rule + actual_label + forecast_label + future_line + future_points)
    st.caption("Grey: actual revenue. The dotted line marks where the actual data ends and the forecast begins. Hover over a coloured line to see what the method does and how far off it has been before (the error in the table below the next chart). The forecast cannot be checked against data, because months after October 2022 are incomplete (D-010). It is the spending of a fixed panel of about 5,000 consumers, and the method's advantage in November to January was measured on only two seasons of tests.")
    outlook = pd.DataFrame({
        "Month": fwd["month"].dt.strftime("%b %Y"),
        "Forecast": fwd["holt-winters"],
        "Likely range (80%)": [f"{low:,.0f} to {high:,.0f}" for low, high in zip(fwd["low"], fwd["high"])],
        "Same month last year": fwd["last_year"],
        "Change (%)": (fwd["holt-winters"] / fwd["last_year"] - 1) * 100,
    })
    render(outlook, {"Forecast": "{:,.0f}", "Same month last year": "{:,.0f}", "Change (%)": "{:+.1f}"})
    st.caption("Forecast is the Holt-Winters method. The likely range is an 80% band built from the past forecast errors of that method, so it shows how far off the forecast has been before.")
    st.subheader("How well did each method forecast?")
    sbars = alt.Chart(scores).mark_bar().encode(
        x=alt.X("method:N", sort=METHODS, title=None, axis=alt.Axis(labelAngle=0)),
        xOffset=alt.XOffset("months:N"),
        y=alt.Y("mae:Q", title="Mean absolute error (revenue)"),
        color=alt.Color("months:N", title=None, legend=alt.Legend(orient="top")),
    )
    st.altair_chart(sbars)
    errors = scores.copy()
    errors["wape"] = errors["wape"] * 100
    errors["bias"] = errors["bias"] * 100
    errors = errors.rename(columns={"months": "Months", "method": "Method", "forecasts": "Forecasts", "mae": "Mean absolute error", "wape": "Error as % of revenue", "bias": "Bias (%)"})
    render(errors, {"Forecasts": "{:,.0f}", "Mean absolute error": "{:,.0f}", "Error as % of revenue": "{:.1f}", "Bias (%)": "{:.1f}"})
    st.caption("Tested on rolling origins, 3 months ahead. Event months are the Prime Day months, where every method struggles. Holt-Winters has the lowest error, but it beats the flat forecast at only 19 of 32 origins (D-028).")
    st.subheader("Where Holt-Winters helps: error by season")
    by_season = season.rename(columns={"method": "Method", "Feb-Oct": "February to October", "Nov-Jan": "November to January"})
    render(by_season, {"February to October": "{:,.0f}", "November to January": "{:,.0f}"})
    st.caption("From February to October Holt-Winters is about level with the flat forecast; the gain is in November to January, measured on 19 forecasts from only two seasons.")

with tabs[4]:
    grid = table("net_benefit")
    sizes = table("ab_sample_sizes")
    detect = table("ab_detectable")
    dec10 = table("decile_intervals")
    st.warning("These are model-based estimates under stated assumptions. The save rate and the margin are assumptions, not measurements, and this dashboard cannot show that a retention campaign makes anyone stay. That needs an experiment, designed below.")
    st.subheader("Net benefit of a monthly retention campaign")
    left, middle, right = st.columns(3)
    costs = sorted(grid["cost"].unique().tolist())
    margins = sorted(grid["margin"].unique().tolist())
    saves = sorted(grid["save_rate"].unique().tolist())
    cost = left.select_slider("Cost per contacted customer", options=costs, value=costs[1])
    margin = middle.select_slider("Margin on retained revenue", options=margins, value=margins[1], format_func=lambda m: f"{m:.0%}")
    save = right.select_slider("Save rate (share of would-be churners who stay)", options=saves, value=saves[1], format_func=lambda s: f"{s:.0%}")
    row = grid[(grid["cost"] == cost) & (grid["margin"] == margin) & (grid["save_rate"] == save)].iloc[0]
    contacted = row["deciles"] if isinstance(row["deciles"], str) else "none"
    cols = st.columns(3)
    cols[0].metric("Risk deciles contacted", contacted)
    cols[1].metric("Customers per campaign", f"{row['customers_per_campaign']:,.0f}")
    cols[2].metric("Net benefit per monthly campaign", f"{row['net_per_campaign']:,.0f}")
    view = grid[grid["cost"] == cost].pivot(index="margin", columns="save_rate", values="net_per_campaign")
    view.index = [f"Margin {m:.0%}" for m in view.index]
    view.columns = [f"Save rate {s:.0%}" for s in view.columns]
    render(view, "{:,.0f}", index=True)
    st.caption("Net benefit per monthly campaign at the chosen cost, for every margin and save rate. The campaign contacts only the deciles that pay back under each set of assumptions (D-023, D-024). Revenue is not profit, and only an experiment can measure a save rate.")
    st.subheader("Testing it: how large an experiment would be needed?")
    need = sizes.pivot(index="decile", columns="reduction", values="per_arm")
    need.columns = [f"{r:.0%} fewer churners" for r in need.columns]
    need.index = [f"Decile {d}" for d in need.index]
    render(need, "{:,.0f}", index=True)
    n20 = int(need.loc["Decile 10", "20% fewer churners"])
    n10 = int(dec10["customers"].iloc[-1])
    st.caption(f"Customers needed per arm to detect a relative drop in churn (5% significance, 80% power). In decile 10 a 20% drop needs {n20:,} per arm, {2 * n20:,} in total, but the panel has only {n10:,} distinct customers there, so this experiment cannot run on this panel.")
    seen = detect.pivot(index="decile", columns="per_arm", values="detectable_reduction")
    seen = seen * 100
    seen.columns = [f"{n:,} per arm" for n in seen.columns]
    seen.index = [f"Decile {d}" for d in seen.index]
    render(seen, "{:.0f}", index=True)
    st.caption("Smallest relative drop in churn (%) that an experiment of that size could detect. Design: randomise at customer level, enrol each customer once, primary outcome no order in 90 days, analyse as assigned (D-029).")

with tabs[5]:
    st.subheader("What these numbers are and are not")
    limits = [
        "**A panel, not a company.** The data are the purchases of about 5,000 consumers, so revenue here is not any company's revenue.",
        "**Revenue is spending, not profit.** It includes gift cards (D-007).",
        "**Data cutoff.** Orders after 2022-10-31 are incomplete because customers exported their histories on different dates (D-010).",
        "**Churn is a behavioural proxy.** No order in 90 days after a reference date, for customers with at least 3 earlier orders (D-017). The data hold no confirmed cancellations.",
        "**Validation is temporal.** Models train on earlier dates and are tested on March to August 2022, with a gap between (D-019). The test period has no October to December reference dates.",
        "**Calibration.** Both models under-predict the churn level by roughly one percentage point; the cause is not established.",
        "**Everything here is observational.** Segment differences and feature importances describe the data and the models; they do not show that any action would change behaviour. A save rate has to be measured in an experiment, and the panel is too small to run one.",
        "**The forecast is a planning scenario.** It cannot be checked against data, and its advantage in November to January was measured on only two seasons of tests (D-028).",
        "**Not done:** segment migration over time, a bootstrap interval for net benefit, and XGBoost and MLflow, which are not used.",
    ]
    st.markdown("\n".join(f"- {item}" for item in limits))