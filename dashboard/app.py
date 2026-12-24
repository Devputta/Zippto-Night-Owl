from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", page_icon=str(Path(__file__).parent / "logo.svg"),
                   layout="wide")


@st.cache_data
def load():
    d = pd.read_parquet(Path(__file__).parent / "orders.parquet")
    d["week"] = pd.to_datetime(d.week).dt.strftime("%Y-%m-%d")
    d["hour_band"] = pd.cut(d.hr, [-1, 3, 9, 15, 19, 23],
                            labels=["00-04 night", "04-10", "10-16", "16-20", "20-24"]).astype(str)
    return d


d = load()
logo, title = st.columns([1, 10], vertical_alignment="center")
logo.image(str(Path(__file__).parent / "logo.svg"), width=80)
title.title("Zippto Night Owl")
st.markdown("**Are late-night orders making or losing money?**")
everything = d
COLORS = {"day": "#F5B700", "night": "#8B7CF6"}

BANDS = ["00-04 night", "04-10", "10-16", "16-20", "20-24"]
GROUPS = {"free_delivery": "Free delivery", "control": "Control", "unassigned": "Not in test"}


# a new number gives every filter a new key, so all of them start fresh
st.session_state.setdefault("reset_count", 0)


def reset():
    st.session_state.reset_count += 1


def short(day):
    return pd.to_datetime(day).strftime("%d %b")


with st.sidebar:
    n = st.session_state.reset_count
    st.header("Filters")
    since = st.toggle("Since launch only (28 Sep)", value=True, key=f"since_{n}")
    if since:
        d = d[d.since_launch]
    weeks = sorted(d.week.unique())
    cities = st.multiselect("City", sorted(d.city.unique()), placeholder="All cities", key=f"city_{n}")
    bands = st.multiselect("Time of day", BANDS, placeholder="All hours", key=f"bands_{n}")
    groups = st.multiselect("Experiment group", list(GROUPS), format_func=GROUPS.get,
                            placeholder="All customers", key=f"group_{n}")
    start, end = st.select_slider("Weeks", options=weeks, value=(weeks[0], weeks[-1]),
                                  format_func=short, key=f"weeks_{n}")
    d = d[d.week.between(start, end)]
    for column, picked in [("city", cities), ("hour_band", bands), ("exp_group", groups)]:
        if picked:
            d = d[d[column].isin(picked)]
    st.button("Reset filters", on_click=reset, width="stretch")

if d.empty:
    st.warning("No orders match these filters.")
    st.stop()

k = st.columns(3) + st.columns(3)
k[0].metric(":material/shopping_bag: Orders", f"{len(d):,}", help="Delivered orders in the current selection", border=True)
k[1].metric(":material/payments: GMV", f"₹{d.gmv.sum()/1e7:.2f} Cr", help="Gross order value before refunds", border=True)
k[2].metric(":material/shopping_cart: AOV", f"₹{d.gmv.mean():.0f}", help="GMV divided by delivered orders", border=True)
k[3].metric(":material/account_balance_wallet: Margin / order", f"{'−' if d.margin.mean() < 0 else ''}₹{abs(d.margin.mean()):.2f}", help="Net revenue minus rider, packaging and night store cost. Refunds not deducted", border=True)
k[4].metric(":material/autorenew: Repeat rate", f"{(d.customer.value_counts() >= 2).mean():.1%}", help="Customers with 2 or more orders in the selection", border=True)
k[5].metric(":material/schedule: On-time", f"{d.on_time.mean():.1%}", help="Delivered within promised minutes, among delivered orders", border=True)
st.caption("Repeat rate: share of customers with 2+ orders in the current selection. "
           "Night store cost is spread evenly over night orders in each city and week.")

metrics = {"Margin per order": ("margin", "mean", "₹,.1f"), "Orders": ("gmv", "size", ",.0f"),
           "GMV": ("gmv", "sum", "₹,.3s"), "AOV": ("gmv", "mean", "₹,.0f"),
           "On-time rate": ("on_time", "mean", ".1%")}


def style(fig, fmt):
    prefix = "₹" if fmt.startswith("₹") else ""
    fig.update_layout(yaxis_title=None, xaxis_title=None, legend_title=None)
    fig.update_yaxes(tickprefix=prefix, tickformat=".0%" if "%" in fmt else None)
    return fig


overview, experiment, drill = st.tabs(["Overview", "Free delivery test", "Drill down"])

with overview:
    choice = st.selectbox("Chart metric", list(metrics))
    column, how, fmt = metrics[choice]

    def summary(by):
        return d.groupby(by, as_index=False).agg(value=(column, how))

    fig = px.line(summary(["week", "band"]), x="week", y="value", color="band",
                  color_discrete_map=COLORS, markers=True, title=f"{choice} by week")
    fig.update_xaxes(type="category")
    fig.add_hline(y=0, line_dash="dot", line_color="gray")
    st.plotly_chart(style(fig, fmt))

    left, right = st.columns(2)
    for box, by, name in [(left, "city", "city"), (right, "hour_band", "hour band")]:
        fig = px.bar(summary(by), x=by, y="value", text="value", title=f"{choice} by {name}")
        fig.update_traces(marker_color="#8B7CF6", textposition="outside", cliponaxis=False,
                          texttemplate=("₹" if fmt.startswith("₹") else "") + "%{y:" + fmt.lstrip("₹") + "}")
        fig.update_xaxes(type="category", categoryorder="array",
                         categoryarray=BANDS if by == "hour_band" else None)
        box.plotly_chart(style(fig, fmt))

    grid = d.pivot_table(index="city", columns="hour_band", values=column, aggfunc=how)
    money = "₹" if fmt.startswith("₹") else ""
    heat = px.imshow(grid, aspect="auto", title=f"{choice}: city × time of day",
                     color_continuous_scale="RdYlGn" if choice == "Margin per order" else "Purples",
                     color_continuous_midpoint=0 if choice == "Margin per order" else None)
    heat.update_traces(texttemplate=money + "%{z:" + fmt.lstrip("₹") + "}")
    heat.update_layout(xaxis_title=None, yaxis_title=None)
    heat.update_xaxes(type="category", categoryorder="array", categoryarray=BANDS)
    st.plotly_chart(heat)

with experiment:
    users = {"free_delivery": 21098, "control": 20902}  # all assigned users
    e = everything[(everything.band == "night") & everything.since_launch
                   & everything.exp_group.isin(list(users))]
    w = e.groupby(["week", "exp_group"]).size().unstack()
    for group, n in users.items():
        w[group] = w[group] / n
    lift = (w.free_delivery / w.control - 1).rename("lift").reset_index()
    fig = px.bar(lift, x="week", y="lift", text="lift",
                 title="Weekly lift in night orders per assigned user")
    fig.add_hline(y=0, line_color="gray")
    fig.update_traces(marker_color="#8B7CF6", texttemplate="%{y:.0%}", textposition="outside", cliponaxis=False)
    fig.update_xaxes(type="category")
    st.plotly_chart(style(fig, ".0%"))
    st.caption("All assigned users, since launch; sidebar filters do not apply. Weekly values are descriptive, not tested one by one.")

    money = (e.groupby("exp_group").margin_before_store.sum()
             / pd.Series(users)).rename("value").reset_index()
    money["exp_group"] = money.exp_group.map(GROUPS)
    fig = px.bar(money, x="exp_group", y="value", text="value",
                 title="Night margin per assigned user, before store cost")
    fig.update_traces(marker_color="#8B7CF6", texttemplate="₹%{y:.2f}", textposition="outside", cliponaxis=False)
    st.plotly_chart(style(fig, "₹"))

with drill:
    st.subheader("City → store → hour")
    city = st.selectbox("City", sorted(d.city.unique()))
    in_city = d[d.city == city]
    store = st.selectbox("Store", ["All stores"] + sorted(in_city.store.unique()))
    level = "store" if store == "All stores" else "hr"
    if store != "All stores":
        in_city = in_city[in_city.store == store]
    table = in_city.groupby(level, as_index=False).agg(
        orders=("gmv", "size"), gmv=("gmv", "sum"), aov=("gmv", "mean"),
        margin_per_order=("margin", "mean"), on_time=("on_time", "mean"))
    table["on_time"] = table.on_time * 100
    money = st.column_config.NumberColumn(format="₹%.2f")
    st.dataframe(table, hide_index=True, column_config={
        "orders": st.column_config.NumberColumn(format="localized"),
        "gmv": money, "aov": money, "margin_per_order": money,
        "on_time": st.column_config.NumberColumn(format="%.1f%%")})
