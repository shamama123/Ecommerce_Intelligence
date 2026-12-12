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