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
    for col, (title, key, fmt) in zip(st.columns(4), tiles):
        change = last[key] / before[key] - 1
        col.metric(title, fmt.format(last[key]), f"{change:+.1%}")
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