"""Interactive commercial KPI dashboard (Streamlit). Reads saved tables only; computes nothing new.

What: six tabs over the saved result tables.
Why: lets a non-technical reader explore the findings; every number comes from a tested script.
Objective: Objective 8 (interactive KPI dashboard).
Run: python -m streamlit run dashboard/app.py
"""
import sys
from pathlib import Path

import altair as alt
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dashboard import data  # noqa: E402

SEGMENTS = ["Champions", "Regular", "Light", "Slipping", "At risk", "Inactive"]

st.set_page_config(page_title="Commercial Intelligence", layout="wide")


@st.cache_data
def table(name):
    return data.load(name)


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
    monthly = table("monthly_revenue")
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
    show = seg[["segment", "customers", "median_revenue"]].rename(columns={"median_revenue": "Median lifetime revenue"})
    show["Median lifetime revenue"] = show["Median lifetime revenue"].round(0)
    show["Share of lifetime revenue (%)"] = (seg["revenue_share"] * 100).round(1)
    show["Share of earlier revenue (%)"] = (seg["earlier_share"] * 100).round(1)
    st.dataframe(show, hide_index=True)
    st.caption("Earlier revenue leaves out each customer's last 365 days before the cutoff, so the segment shares do not depend on the most recent year alone.")
    st.subheader("Value tiers")
    tiers = table("value_tiers")[["tier", "customers", "median_revenue", "revenue_share"]].copy()
    tiers["median_revenue"] = tiers["median_revenue"].round(0)
    tiers["revenue_share"] = (tiers["revenue_share"] * 100).round(1)
    tiers = tiers.rename(columns={"median_revenue": "Median lifetime revenue", "revenue_share": "Share of lifetime revenue (%)"})
    st.dataframe(tiers, hide_index=True)
    st.caption("Tiers use whole-customer cutoffs (501 customers in the top tier), so the top 10% reads 36.2% here and 36.3% in the exact figure above.")

with tabs[2]:
    trend = table("churn_trend")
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
    test_window = alt.Data(values=[{"start": "2022-03-01", "end": "2022-08-01"}])
    band = alt.Chart(test_window).mark_rect(opacity=0.15).encode(x="start:T", x2="end:T")
    st.altair_chart(band + trend_line)
    st.caption("The shaded band is the test period (reference dates 2022-03-01 to 2022-08-01). The model is trained on earlier dates only, with a gap between (D-019).")
    st.subheader("Churn rate by predicted-risk decile (test period)")
    dbase = alt.Chart(dec).encode(x=alt.X("decile:O", title="Risk decile (10 = highest predicted risk)", axis=alt.Axis(labelAngle=0)))
    bars = dbase.mark_bar().encode(y=alt.Y("churn_rate:Q", title="Churn rate", axis=alt.Axis(format="%")))
    whiskers = dbase.mark_rule().encode(y="cluster_low:Q", y2="cluster_high:Q")
    st.altair_chart(bars + whiskers)
    ranges = [f"{low:.1%} to {high:.1%}" for low, high in zip(dec["cluster_low"], dec["cluster_high"])]
    show = dec[["decile", "rows", "customers"]].rename(columns={"rows": "Snapshots", "customers": "Distinct customers"})
    show["Churn rate (%)"] = (dec["churn_rate"] * 100).round(1)
    show["Bootstrap interval"] = ranges
    st.dataframe(show, hide_index=True)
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
    scores = models[["model", "pr_auc", "roc_auc", "top10_precision", "top10_capture", "mean_predicted", "ece"]].round(3)
    scores = scores.rename(columns={"pr_auc": "PR-AUC", "roc_auc": "ROC-AUC", "top10_precision": "Precision, top 10%", "top10_capture": "Churners captured, top 10%", "mean_predicted": "Mean predicted churn", "ece": "Calibration error"})
    scores = scores.astype(object).fillna("–")
    st.dataframe(scores, hide_index=True)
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