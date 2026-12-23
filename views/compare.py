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
    timings = current["minutes"]
    typical, slower = timings.quantile([0.5, 0.9])
    a, b, c = st.columns(3)
    a.metric("Walks", len(timings))
    b.metric("Median time", f"{typical:.1f} min")
    if len(timings) >= 10:
        c.metric("90th percentile", f"{slower:.1f} min")
        st.caption("About nine in ten recorded walks took this long or less. Future times may vary.")
    else:
        c.metric("Longest walk", f"{timings.max():.1f} min")
        st.caption("The 90th percentile appears after ten walks. These figures use all matching timings.")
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

columns = ["Route", "metres", "minutes", "checked_on"] if source == "Map distances" else ["Route", "Median", "Walks"]
with st.expander("View and download route comparison"):
    comparison = summary[columns].sort_values(measure, kind="stable")
    st.dataframe(comparison, hide_index=True, width="stretch")
    st.download_button("Download comparison CSV", comparison.to_csv(index=False).encode("utf-8-sig"),
                       file_name="route-comparison.csv", mime="text/csv")
