"""
Streamlit Data Visualization Dashboard
Displays core operational metrics, user segmentation, churn risk, and AI strategies.
Applicable Track: All (Product Operations, Data Operations, Data Analysis, Platform Strategy)

Run: streamlit run python/dashboard.py
"""

import json

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Intelligent Operations Platform", layout="wide")

# ── Page Config ──
st.title("Intelligent User Growth & Data-Driven Operations Platform")
st.markdown("*AI-Powered E-Commerce Operations Analysis Dashboard*")

# ── Load Data ──
@st.cache_data
def load_data():
    orders = pd.read_csv("data/order_info.csv")
    orders["order_time"] = pd.to_datetime(orders["order_time"])
    behavior = pd.read_csv("data/user_behavior_log.csv")
    risk = pd.read_csv("data/user_churn_risk.csv")
    strategies = {}
    try:
        with open("data/strategies_output.json", "r", encoding="utf-8") as f:
            strategies = json.load(f)
    except FileNotFoundError:
        pass
    return orders, behavior, risk, strategies


orders, behavior, risk, strategies = load_data()

# ── Sidebar Filters ──
st.sidebar.header("Filters")
date_range = st.sidebar.date_input(
    "Date Range",
    value=(orders["order_time"].min().date(), orders["order_time"].max().date()),
)

# ── KPI Row ──
st.header("Core KPIs")
col1, col2, col3, col4, col5 = st.columns(5)

paid_orders = orders[orders["order_status"] == "paid"]
total_gmv = paid_orders["order_amount"].sum()
total_orders = paid_orders["order_id"].nunique()
total_users = paid_orders["user_id"].nunique()
aov = total_gmv / total_orders if total_orders else 0
avg_risk = risk["churn_probability"].mean() * 100

with col1:
    st.metric("Total GMV", f"¥{total_gmv:,.0f}")
with col2:
    st.metric("Total Orders", f"{total_orders:,}")
with col3:
    st.metric("Paying Users", f"{total_users:,}")
with col4:
    st.metric("Avg Order Value", f"¥{aov:,.2f}")
with col5:
    st.metric("Avg Churn Risk", f"{avg_risk:.1f}%")

# ── Row 1: GMV Trend + Churn Distribution ──
st.header("Trends & Risk Monitoring")
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Daily GMV Trend (7-Day MA)")
    daily_gmv = (
        paid_orders.groupby(paid_orders["order_time"].dt.date)["order_amount"]
        .sum()
        .reset_index()
    )
    daily_gmv.columns = ["date", "gmv"]
    daily_gmv["gmv_7d_ma"] = daily_gmv["gmv"].rolling(7).mean()
    fig = go.Figure()
    fig.add_trace(
        go.Bar(x=daily_gmv["date"], y=daily_gmv["gmv"], name="Daily GMV", opacity=0.4)
    )
    fig.add_trace(
        go.Scatter(
            x=daily_gmv["date"],
            y=daily_gmv["gmv_7d_ma"],
            name="7-Day MA",
            line=dict(color="red", width=2),
        )
    )
    fig.update_layout(height=350, margin=dict(l=0, r=0, t=0, b=0))
    st.plotly_chart(fig, use_container_width=True)

with col_right:
    st.subheader("User Churn Risk Distribution")
    fig = px.histogram(
        risk,
        x="churn_probability",
        nbins=40,
        color="risk_tier",
        color_discrete_map={"Low": "green", "Medium": "orange", "High": "red"},
        labels={"churn_probability": "Churn Probability"},
    )
    fig.update_layout(height=350, margin=dict(l=0, r=0, t=0, b=0))
    st.plotly_chart(fig, use_container_width=True)

# ── Row 2: Funnel + User Segments ──
st.header("User Behavior Analysis")
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Behavior Funnel")
    behavior_counts = behavior["behavior_type"].value_counts()
    funnel_order = ["impression", "click", "cart", "order", "pay"]
    funnel_values = [behavior_counts.get(b, 0) for b in funnel_order]
    fig = go.Figure(
        go.Funnel(
            y=funnel_order,
            x=funnel_values,
            textposition="inside",
            textinfo="value+percent previous",
        )
    )
    fig.update_layout(height=350, margin=dict(l=0, r=0, t=0, b=0))
    st.plotly_chart(fig, use_container_width=True)

with col_right:
    st.subheader("Category Conversion Rate")
    cat_analysis = (
        behavior.groupby("category_id")
        .agg(
            impressions=("behavior_type", lambda x: (x == "impression").sum()),
            orders=("behavior_type", lambda x: (x == "order").sum()),
        )
        .reset_index()
    )
    cat_analysis["cvr"] = (
        cat_analysis["orders"] / cat_analysis["impressions"] * 100
    )
    cat_analysis = cat_analysis[cat_analysis["impressions"] > 100].nlargest(10, "cvr")
    fig = px.bar(
        cat_analysis,
        x="category_id",
        y="cvr",
        labels={"cvr": "Conversion Rate (%)"},
        color="cvr",
        color_continuous_scale="blues",
    )
    fig.update_layout(height=350, margin=dict(l=0, r=0, t=0, b=0))
    st.plotly_chart(fig, use_container_width=True)

# ── Row 3: AI Strategy Engine ──
st.header("AI-Generated Operational Strategies")

if strategies and "strategies" in strategies:
    cols = st.columns(len(strategies["strategies"]))
    for i, (col, s) in enumerate(
        zip(cols, strategies["strategies"])
    ):
        with col:
            with st.container(border=True):
                st.subheader(f"Strategy {i+1}")
                st.markdown(f"**{s['name']}**")
                st.caption(f"Target: {s['target_segment']}")
                st.markdown(f"*{s['expected_impact']}*")
                with st.expander("Details"):
                    st.write(s["action"])
                    st.caption(f"Metrics: {s['key_metrics']}")

    st.divider()
    st.subheader("Overall Assessment")
    st.info(strategies.get("overall_assessment", "N/A"))
else:
    st.warning(
        "No strategies generated yet. Run `python python/llm_strategy_engine.py` first."
    )

# ── Footer ──
st.divider()
st.caption(
    "Intelligent Operations Platform | Built with Python + SQL + AI | "
    "For Product Operations / Data Operations / Data Analysis / Platform Strategy tracks"
)
