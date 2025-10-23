import streamlit as st
import pandas as pd
import altair as alt
import json
from pathlib import Path

st.set_page_config(page_title="Visualizations", page_icon="📊")

st.title("📊 Visualizations")
st.caption("A few quick charts to see what’s going on with the data you added.")

# locate files
root = Path(__file__).resolve().parent.parent
CSV_PATH = root / "data.csv"
JSON_PATH = root / "data.json"

# load CSV
try:
    if CSV_PATH.exists() and CSV_PATH.stat().st_size > 0:
        csv_df = pd.read_csv(CSV_PATH)
    else:
        csv_df = pd.DataFrame(columns=["timestamp", "category", "value", "numeric_value", "notes"])
except Exception as e:
    st.error(f"Could not read CSV: {e}")
    csv_df = pd.DataFrame(columns=["timestamp", "category", "value", "numeric_value", "notes"])

# convert timestamps for time graphs
if not csv_df.empty and "timestamp" in csv_df.columns:
    csv_df["date"] = pd.to_datetime(csv_df["timestamp"], errors="coerce").dt.date

# load JSON
try:
    if JSON_PATH.exists() and JSON_PATH.stat().st_size > 0:
        with open(JSON_PATH, "r") as f:
            json_data = json.load(f)
    else:
        json_data = {"chart_title": "Chart", "data_points": []}
except Exception as e:
    st.error(f"Could not read JSON: {e}")
    json_data = {"chart_title": "Chart", "data_points": []}

# raw data preview 
show_raw = st.checkbox("Show raw data") 
if show_raw:
    st.subheader("CSV (first few rows)")
    st.dataframe(csv_df.head(), use_container_width=True)
    st.subheader("JSON content")
    st.json(json_data)

st.header("📈 Charts")

#chart 1 
st.subheader("Distribution")
st.caption("Shows how your numeric values are spread out.")

if csv_df.empty or "numeric_value" not in csv_df.columns or csv_df["numeric_value"].dropna().empty:
    st.info("Add some numeric data in the Survey page to see this.")
else:
    df_hist = csv_df.dropna(subset=["numeric_value"])
    hist = alt.Chart(df_hist).mark_bar(color="#6EC1E4").encode(
        x=alt.X("numeric_value:Q", bin=alt.Bin(maxbins=20), title="Value"),
        y=alt.Y("count():Q", title="Count")
    ).properties(height=300)
    st.altair_chart(hist, use_container_width=True)

# chart 2 
st.subheader("📆 Trends over time")
st.caption("Pick categories and smooth them out with a rolling average.")

# session defaults
if "chosen_categories" not in st.session_state:
    st.session_state.chosen_categories = []
if "window_days" not in st.session_state:
    st.session_state.window_days = 1

if csv_df.empty or "date" not in csv_df.columns or csv_df["date"].isna().all():
    st.info("Need timestamped rows from Survey first.")
else:
    cats = sorted([c for c in csv_df["category"].dropna().unique()])
    default = st.session_state.chosen_categories or cats

    chosen = st.multiselect("Choose categories", options=cats, default=default) 
    st.session_state.chosen_categories = chosen

    win = st.slider("Rolling window (days)", 1, 7, st.session_state.window_days) 
    st.session_state.window_days = win

    df2 = csv_df.copy()
    if chosen:
        df2 = df2[df2["category"].isin(chosen)]
    df2 = df2.dropna(subset=["numeric_value"])

    if df2.empty:
        st.info("No data to plot after filtering.")
    else:
        daily = df2.groupby("date", as_index=False)["numeric_value"].mean().rename(columns={"numeric_value": "avg"})
        daily["roll"] = daily["avg"].rolling(window=win, min_periods=1).mean()

        base = alt.Chart(daily).encode(x=alt.X("date:T", title="Date"))
        line1 = base.mark_line(color="#F4A261").encode(y="avg:Q")
        line2 = base.mark_line(color="#2A9D8F", strokeDash=[4, 2]).encode(y="roll:Q")
        st.altair_chart(line1 + line2, use_container_width=True)

#chart 3 (dynamic JSON) 
st.subheader("🌐 JSON chart")
st.caption("Bars from data.json — you can sort or switch to hours view.")

if "json_sort" not in st.session_state:
    st.session_state.json_sort = "Original"
if "json_hours" not in st.session_state:
    st.session_state.json_hours = False

pts = json_data.get("data_points", [])
title = json_data.get("chart_title", "Chart")

if not isinstance(pts, list) or len(pts) == 0:
    st.info('Edit data.json to include something like {"data_points": [{"label": "Item A", "value": 15}, ...]}')
else:
    dfj = pd.DataFrame(pts)
    if not {"label", "value"}.issubset(dfj.columns):
        st.error("Each JSON item needs 'label' and 'value'.")
    else:
        left, right = st.columns(2)
        sort_by = left.selectbox(
            "Sort",
            ["Original", "Label (A→Z)", "Value (low→high)", "Value (high→low)"],
            index=["Original", "Label (A→Z)", "Value (low→high)", "Value (high→low)"].index(st.session_state.json_sort)
        )
        st.session_state.json_sort = sort_by

        show_hours = right.checkbox("Treat values as minutes → show hours", value=st.session_state.json_hours)
        st.session_state.json_hours = show_hours

        work = dfj.copy()
        work["display"] = work["value"] / 60 if show_hours else work["value"]
        y_label = "Hours" if show_hours else "Value"

        if sort_by == "Label (A→Z)":
            work = work.sort_values("label")
        elif sort_by == "Value (low→high)":
            work = work.sort_values("display")
        elif sort_by == "Value (high→low)":
            work = work.sort_values("display", ascending=False)

        st.write(f"**{title}**")

        donut = (
            alt.Chart(work)
            .mark_arc(innerRadius=60)  
            .encode(
                theta=alt.Theta("display:Q"),
                color=alt.Color("label:N", legend=alt.Legend(title="Label")),
                tooltip=["label", "value"]
            )
            .properties(height=320)
        )
        st.altair_chart(donut, use_container_width=True)
