import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="UAC Care Load", layout="wide")
st.title("UAC System Capacity and Care Load")

df = pd.read_csv("uac_clean.csv", parse_dates=["date"], index_col="date")

lo, hi = df.index.min().date(), df.index.max().date()
dates = st.sidebar.date_input("Date range", (lo, hi), min_value=lo, max_value=hi)
if len(dates) != 2:
    st.stop()
level = st.sidebar.selectbox("Time granularity", ["Daily", "Weekly", "Monthly"])
metrics = st.sidebar.multiselect("Load metrics", ["total_load", "cbp_custody", "hhs_care"],
                                 default=["total_load"])
log = st.sidebar.checkbox("Log scale")

d = df.loc[str(dates[0]):str(dates[1])]
if d.empty:
    st.warning("No reports in this range.")
    st.stop()

transfers = d.cbp_out.sum()
backlog = d[d.backlog].net_intake.mean()
k = st.columns(5)
k[0].metric("Children under care (latest)", f"{d.total_load.iloc[-1]:,.0f}")
k[1].metric("Avg net intake", f"{d.net_intake.mean():.1f}")
k[2].metric("Volatility (%)", f"{d.volatility_14d.mean():.2f}")
k[3].metric("Backlog rate", "None" if pd.isna(backlog) else f"{backlog:.1f}")
k[4].metric("Discharge offset", f"{d.hhs_discharge.sum() / transfers:.2f}" if transfers else "n/a")

cols = ["total_load", "cbp_custody", "hhs_care", "net_intake"]
view = d[cols]
if level != "Daily":
    view = view.resample("W" if level == "Weekly" else "MS").mean()

st.subheader("System load")
if metrics:
    st.plotly_chart(px.line(view, y=metrics, log_y=log))

st.subheader("CBP vs HHS load")
left, right = st.columns(2)
left.plotly_chart(px.line(view, y="cbp_custody", title="CBP custody"))
right.plotly_chart(px.line(view, y="hhs_care", title="HHS care"))

st.subheader("Net intake and backlog")
st.plotly_chart(px.bar(view, y="net_intake"))
monthly_backlog = d.backlog.resample("MS").sum()
st.plotly_chart(px.bar(monthly_backlog, title="Backlog reports per month"))
st.caption("Averages are per reporting day. HHS care changes do not fully match "
           "transfers minus discharges, especially in 2023.")
