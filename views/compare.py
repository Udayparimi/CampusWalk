import altair as alt
import streamlit as st

from core.database import read_map_routes, read_walks
from walks import route_walks

start, finish = st.session_state.route_start, st.session_state.route_finish
rows = read_walks()
current = route_walks(rows, start, finish)
st.subheader("How consistent is this walk?")
if current.empty:
    st.info("Record this route to see its walking times here.")
else:
    points = current.tail(50).reset_index(drop=True).copy()
    points["Walk"] = points.index + 1
    dots = alt.Chart(points).mark_circle(size=150, color="#99d6ee").encode(
        x=alt.X("minutes:Q", title="Walking time (minutes)", scale=alt.Scale(zero=True)),
        y=alt.Y("Walk:O", title="Walk", sort="ascending"),
        tooltip=["Walk:O", "minutes:Q", "source:N"])
    st.altair_chart(dots.properties(height=max(100, min(320, len(points)*30))), width="stretch")
    st.caption(f"{start} → {finish} · {current.source.iloc[0]} timings. Each dot is one walk. Showing the latest {len(points)}.")

st.subheader("How do routes compare?")
source = st.radio("Compare routes using", ["Map distances", "Recorded timings"], horizontal=True)
if source == "Map distances":
    routes = read_map_routes()
    origins = sorted(routes.start.unique())
    origin = st.selectbox("Compare walks starting from", origins,
                          index=origins.index(start) if start in origins else 0)
    summary = routes.loc[routes.start == origin].copy()
    measure, title = "metres", "Mapped walking distance (metres)"
    tips = ["Route:N", "metres:Q", "minutes:Q", "checked_on:N"]
    st.caption(f"Compare the Google Maps walking distances from {origin}. Each direction was checked separately.")
else:
    if rows.empty:
        st.info("Record a walk to compare observed route timings.")
        st.stop()
    summary = rows.groupby(["start", "finish"]).minutes.agg(Median="median", Walks="size").reset_index()
    measure, title = "Median", "Median recorded time (minutes)"
    tips = ["Route:N", "Median:Q", "Walks:Q"]
summary["Route"] = summary.finish if source == "Map distances" else summary.start + " → " + summary.finish
bars = alt.Chart(summary).mark_bar(color="#bddc74", cornerRadiusEnd=4).encode(
    x=alt.X(f"{measure}:Q", title=title),
    y=alt.Y("Route:N", sort="-x", title=None, axis=alt.Axis(labelLimit=155)),
    tooltip=tips)
st.altair_chart(bars, width="stretch")
