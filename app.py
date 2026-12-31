"""Streamlit dashboard for the Data Quality Monitoring System."""

from __future__ import annotations

import uuid
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from data_quality.generator import generate_orders
from data_quality.storage import load_latest_result, save_result
from data_quality.validator import REQUIRED_COLUMNS, validate_orders


ROOT = Path(__file__).parent
DB_PATH = ROOT / "data" / "quality_monitor.db"

st.set_page_config(page_title="Data Quality Monitor", page_icon="◈", layout="wide")
st.markdown("""
<style>
    .stApp { background: #0b1020; color: #e6edf7; }
    [data-testid="stSidebar"] { background: #111a2d; border-right: 1px solid #24314b; }
    [data-testid="stMetric"] { background: linear-gradient(145deg,#17233a,#121b2e); border: 1px solid #293957; padding: 20px 24px; border-radius: 14px; min-height: 124px; height: 100%; box-sizing: border-box; }
    [data-testid="stMetricLabel"] { color: #9baecc; white-space: normal !important; overflow: visible !important; text-overflow: clip !important; line-height: 1.35; min-height: 2.7em; align-items: flex-start !important; }
    [data-testid="stMetricLabel"] p { white-space: normal !important; overflow: visible !important; text-overflow: clip !important; }
    [data-testid="stMetricValue"], [data-testid="stMetricValue"] p { color: #f4f7fb; white-space: nowrap !important; overflow: visible !important; text-overflow: clip !important; font-size: clamp(1.45rem, 2.4vw, 2.25rem); line-height: 1.2; }
    div.block-container { padding-top: 2rem; }
    h1,h2,h3 { color: #f3f6fb; }
    .subtitle { color: #9aabc6; margin-top: -12px; }
    .section-card { background: #111a2d; border: 1px solid #24314b; border-radius: 14px; padding: 16px; }
</style>
""", unsafe_allow_html=True)


def current_result():
    saved = load_latest_result(DB_PATH)
    if saved is None:
        result = validate_orders(generate_orders())
        save_result(DB_PATH, result, str(uuid.uuid4()))
        return result.raw, result.issues, result.metrics
    raw, issues, metrics = saved
    # A fresh run object is not needed for the UI; read cleaned separately only when displayed.
    return raw, issues, metrics


raw_data, issue_data, metrics = current_result()
st.title("◈  Data Quality Monitor")
st.markdown('<p class="subtitle">A practical quality control room for your order data pipeline</p>', unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## Workspace")
    st.caption("Orders pipeline · SQLite")
    st.markdown("---")
    if st.button("↻  Run validation again", width="stretch"):
        result = validate_orders(generate_orders(seed=42))
        save_result(DB_PATH, result, str(uuid.uuid4()))
        st.rerun()
    st.markdown("### Filter issues")
    issue_types = sorted(issue_data["issue_type"].dropna().unique().tolist()) if not issue_data.empty else []
    selected_types = st.multiselect("Issue type", issue_types, default=issue_types)
    rows_to_show = st.slider("Rows in report", 10, 100, 30, 10)

top_row = st.columns(3, gap="large")
top_row[0].metric("Total records", f"{metrics['total_records']:,}", width="stretch")
top_row[1].metric("Valid records", f"{metrics['valid_records']:,}", width="stretch")
top_row[2].metric("Invalid records", f"{metrics['invalid_records']:,}", width="stretch")

bottom_row = st.columns(2, gap="large")
bottom_row[0].metric("Duplicate records", f"{metrics['duplicate_records']:,}", width="stretch")
bottom_row[1].metric("Missing values", f"{metrics['missing_values']:,}", width="stretch")

left, right = st.columns([1, 1.4], gap="large")
with left:
    st.subheader("Overall quality score")
    score = float(metrics["quality_score"])
    gauge = go_figure = px.pie(values=[score, 100-score], names=["Valid", "Needs attention"], hole=0.78,
                               color_discrete_sequence=["#36d6b5", "#25344f"])
    gauge.update_traces(textinfo="none", hovertemplate="%{label}: %{value:.1f}%<extra></extra>")
    gauge.update_layout(showlegend=False, height=265, margin=dict(t=15,b=15,l=15,r=15),
                        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                        annotations=[dict(text=f"{score:.1f}%<br><span style='font-size:12px;color:#9aabc6'>quality score</span>", x=.5,y=.5,showarrow=False,font=dict(size=27,color="#f4f7fb"))])
    st.plotly_chart(gauge, width="stretch", config={"displayModeBar": False})
with right:
    st.subheader("Issue distribution")
    if issue_data.empty:
        st.info("No issues found in the latest run.")
    else:
        counts = issue_data["issue_type"].value_counts().rename_axis("Issue type").reset_index(name="Count")
        chart = px.bar(counts, x="Count", y="Issue type", orientation="h", text="Count",
                       color="Count", color_continuous_scale=["#4263a5", "#58d6bf"])
        chart.update_layout(height=265, margin=dict(t=8,b=8,l=8,r=10), paper_bgcolor="rgba(0,0,0,0)",
                            plot_bgcolor="rgba(0,0,0,0)", font_color="#aebbd0", coloraxis_showscale=False,
                            xaxis_title="Occurrences", yaxis_title="", yaxis={"categoryorder":"total ascending"})
        chart.update_traces(textposition="outside", cliponaxis=False)
        st.plotly_chart(chart, width="stretch", config={"displayModeBar": False})

st.subheader("Missing value analysis")
missing_counts = []
for column in REQUIRED_COLUMNS:
    missing = raw_data[column].isna() | raw_data[column].astype("string").str.strip().eq("").fillna(False)
    missing_counts.append({"Column": column, "Missing values": int(missing.sum())})
missing_frame = pd.DataFrame(missing_counts).sort_values("Missing values", ascending=False)
missing_chart = px.bar(missing_frame, x="Column", y="Missing values", color="Missing values",
                       color_continuous_scale=["#4263a5", "#ffb454"])
missing_chart.update_layout(height=250, margin=dict(t=10,b=10,l=10,r=10), paper_bgcolor="rgba(0,0,0,0)",
                            plot_bgcolor="rgba(0,0,0,0)", font_color="#aebbd0", coloraxis_showscale=False)
st.plotly_chart(missing_chart, width="stretch", config={"displayModeBar": False})

st.subheader("Validation results")
visible = issue_data[issue_data["issue_type"].isin(selected_types)] if not issue_data.empty else issue_data
st.caption(f"Showing {min(len(visible), rows_to_show)} of {len(visible):,} matching issues")
st.dataframe(visible.head(rows_to_show), width="stretch", hide_index=True)
csv_data = visible.to_csv(index=False).encode("utf-8")
st.download_button("⬇  Download validation report (CSV)", csv_data, "validation_report.csv", "text/csv")
st.caption("Data source: deterministic generated orders · Results stored in data/quality_monitor.db")

