"""Streamlit dashboard.  Run:  streamlit run app/dashboard.py"""
import sys
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trainload.io import add_session_loads, daily_summary, load_sessions  # noqa: E402

st.set_page_config(page_title="Training Load Dashboard", layout="wide")
st.title("Training Load & Readiness")
st.caption("Session-RPE, TRIMP, ACWR (EWMA), monotony and HRV readiness.")

# --- Sidebar: athlete profile and data --------------------------------------
with st.sidebar:
    st.header("Athlete")
    hr_rest = st.number_input("Resting HR (bpm)", 30, 100, 52)
    hr_max = st.number_input("Max HR (bpm)", 140, 230, 192)
    sex = st.selectbox("Sex (for TRIMP weighting)", ["male", "female"])
    load_metric = st.radio("Load metric", ["srpe_load", "trimp"],
                           format_func={"srpe_load": "Session-RPE (AU)", "trimp": "TRIMP"}.get)
    upload = st.file_uploader("Upload your own CSV", type="csv")
    st.markdown("Columns: `date, duration_min, rpe, hr_avg` (+ optional `rmssd`)")

source = upload if upload is not None else ROOT / "data" / "sample_sessions.csv"
try:
    sessions = add_session_loads(load_sessions(source), hr_rest, hr_max, sex)
except ValueError as err:
    st.error(str(err))
    st.stop()
daily = daily_summary(sessions, load_col=load_metric)
latest = daily.dropna(subset=["acwr_ewma"]).iloc[-1]

# --- KPI row ----------------------------------------------------------------
c1, c2, c3, c4 = st.columns(4)
c1.metric("7-day load", f"{daily['load'].tail(7).sum():,.0f}")
c2.metric("ACWR (EWMA)", f"{latest['acwr_ewma']:.2f}", latest["zone"], delta_color="off")
c3.metric("Monotony", f"{latest['monotony']:.2f}")
if "status" in daily:
    c4.metric("HRV readiness", daily["status"].iloc[-1])

# --- Charts -----------------------------------------------------------------
fig = go.Figure()
fig.add_bar(x=daily.index, y=daily["load"], name="Daily load", marker_color="#9db4c0")
fig.add_scatter(x=daily.index, y=daily["acwr_ewma"], name="ACWR (EWMA)",
                yaxis="y2", line=dict(color="#c2410c", width=2.5))
fig.add_hrect(y0=0.8, y1=1.3, yref="y2", fillcolor="green", opacity=0.08, line_width=0)
fig.update_layout(
    title="Daily load and acute:chronic workload ratio",
    yaxis=dict(title="Load"),
    yaxis2=dict(title="ACWR", overlaying="y", side="right", range=[0, 2.2]),
    legend=dict(orientation="h", y=-0.15), height=420,
)
st.plotly_chart(fig, width="stretch")

if "z" in daily:
    hrv = go.Figure()
    hrv.add_scatter(x=daily.index, y=daily["ln_rmssd"], mode="markers", name="ln RMSSD")
    hrv.add_scatter(x=daily.index, y=daily["baseline"], name="Rolling baseline",
                    line=dict(dash="dash"))
    hrv.update_layout(title="Morning HRV vs personal baseline", height=320)
    st.plotly_chart(hrv, width="stretch")

with st.expander("Daily table"):
    st.dataframe(daily.round(2), width="stretch")

st.info(
    "ACWR zones are a monitoring aid, not an injury predictor. "
    "See the README for the scientific debate around this metric."
)
