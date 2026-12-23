from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")


@st.cache_data
def load():
    d = pd.read_parquet(Path(__file__).parent / "orders.parquet")
    d["week"] = pd.to_datetime(d.week).dt.strftime("%Y-%m-%d")
    d["hour_band"] = pd.cut(d.hr, [-1, 3, 9, 15, 19, 23],
                            labels=["00-04 night", "04-10", "10-16", "16-20", "20-24"]).astype(str)
    return d


d = load()
st.title("Zippto Night Owl")

since = st.sidebar.toggle("Since launch only (28 Sep)", value=True)
if since:
    d = d[d.since_launch]
for label, col in [("City", "city"), ("Hour band", "hour_band"), ("Week starting", "week"),
                   ("Experiment group", "exp_group")]:
    picked = st.sidebar.multiselect(label, sorted(d[col].unique()), placeholder="All")
    if picked:
        d = d[d[col].isin(picked)]

if d.empty:
    st.warning("No orders match these filters.")
    st.stop()

k = st.columns(6)
k[0].metric("Orders", f"{len(d):,}")
k[1].metric("GMV", f"₹{d.gmv.sum()/1e7:.2f} Cr")
k[2].metric("AOV", f"₹{d.gmv.mean():.0f}")
k[3].metric("Margin / order", f"₹{d.margin.mean():.2f}")
k[4].metric("Repeat rate", f"{(d.customer.value_counts() >= 2).mean():.1%}")
k[5].metric("On-time", f"{d.on_time.mean():.1%}")
st.caption("Repeat rate: share of customers with 2+ orders in the current selection. "
           "Night store cost is spread evenly over night orders in each city and week.")

metrics = {"Orders": ("gmv", "size"), "GMV": ("gmv", "sum"), "AOV": ("gmv", "mean"),
           "Margin per order": ("margin", "mean"), "On-time rate": ("on_time", "mean")}
choice = st.selectbox("Chart metric", list(metrics), index=3)


def summary(by):
    return d.groupby(by, as_index=False).agg(value=metrics[choice])


st.plotly_chart(px.line(summary(["week", "band"]), x="week", y="value", color="band",
                        markers=True, title=f"{choice} by week"))
left, right = st.columns(2)
left.plotly_chart(px.bar(summary("city"), x="city", y="value", title=f"{choice} by city"))
right.plotly_chart(px.bar(summary("hour_band"), x="hour_band", y="value", title=f"{choice} by hour band"))

st.subheader("Drill down: city → store → hour")
city = st.selectbox("City", sorted(d.city.unique()))
in_city = d[d.city == city]
store = st.selectbox("Store", ["All stores"] + sorted(in_city.store.unique()))
level = "store" if store == "All stores" else "hr"
if store != "All stores":
    in_city = in_city[in_city.store == store]
table = in_city.groupby(level, as_index=False).agg(
    orders=("gmv", "size"), gmv=("gmv", "sum"), aov=("gmv", "mean"),
    margin_per_order=("margin", "mean"), on_time=("on_time", "mean"))
st.dataframe(table.round(2), hide_index=True)
