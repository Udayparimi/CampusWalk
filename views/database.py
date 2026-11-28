import streamlit as st

from core.database import check_database, read_map_routes, read_walks

st.header("Walk database")
st.write("CampusWalk saves anonymous timings to a local SQLite file. Each saved walk can help the next student plan the same route.")
rows = read_walks()
a, b, c = st.columns(3)
routes = read_map_routes()
a.metric("Mapped directions", len(routes))
b.metric("Recorded walks", len(rows))
c.metric("Directions walked", len(rows[["start", "finish"]].drop_duplicates()))
if st.button("Check database connection"):
    if check_database() == "ok":
        st.success("Connected. SQLite checked the database file and found no integrity errors.")
    else:
        st.error("SQLite reported a database integrity problem.")
show = st.radio("Show data", ["Mapped routes", "Recorded"], horizontal=True)
view = routes if show == "Mapped routes" else rows
if st.checkbox("Show only the direction selected above"):
    view = view[(view.start == st.session_state.route_start) & (view.finish == st.session_state.route_finish)]
display = view.drop(columns=["id", "source"], errors="ignore").rename(columns={
    "start": "From", "finish": "To", "minutes": "Map estimate (min)" if show == "Mapped routes" else "Observed minutes",
    "metres": "Mapped metres", "checked_on": "Date checked", "source_url": "Directions",
    "restricted": "Access warning", "walked_on": "Date walked"
})
st.dataframe(display, hide_index=True, column_config={"Directions": st.column_config.LinkColumn(display_text="View route")})
st.download_button("Download these rows as CSV", display.to_csv(index=False).encode("utf-8"),
                   file_name="campuswalk-data.csv", mime="text/csv")
