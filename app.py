import logging
from base64 import b64encode
import os
import tempfile
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

from core.database import initialize, read_map_routes, session_database
from walks import LANDMARKS

st.set_page_config(page_title="CampusWalk · CHRIST Central Campus", page_icon="👟", layout="wide")
shared_storage = bool(os.environ.get("CAMPUSWALK_DB"))
if not shared_storage:
    if "walk_storage" not in st.session_state:
        st.session_state.walk_storage = tempfile.TemporaryDirectory(prefix="campuswalk-")
    session_database.set(Path(st.session_state.walk_storage.name) / "walks.sqlite3")
else:
    session_database.set(None)
st.html(Path(__file__).with_name("style.css"))

plan_page = st.Page("views/planner.py", title="Plan a walk", icon=":material/directions_walk:", default=True)
record_page = st.Page("views/record.py", title="Record a walk", icon=":material/timer:", url_path="record")
compare_page = st.Page("views/compare.py", title="Compare routes", icon=":material/bar_chart:", url_path="compare")
db_page = st.Page("views/database.py", title="Walk database", icon=":material/database:", url_path="database")
directory = st.Page("views/landmarks.py", title="Campus landmarks", icon=":material/location_on:", url_path="landmarks")
page = st.navigation([plan_page, record_page, compare_page, directory, db_page])
st.sidebar.title("CampusWalk")
st.sidebar.caption("Plan your walk, compare routes or record a timing.")


mark = b64encode(Path(__file__).with_name("campus-mark.svg").read_bytes()).decode("ascii")
st.html(f"""<header class="walkhead"><div class="brandline">CHRIST · BENGALURU CENTRAL CAMPUS</div>
<h1>CampusWalk</h1><p>Plan a walk between campus landmarks.</p>
<div class="campus-mark" style="background-image:url(data:image/svg+xml;base64,{mark})" aria-hidden="true"></div></header>""")
try:
    if page.url_path == "landmarks":
        # Keep the route when its widgets are off screen.
        for key in ("route_start", "route_finish"):
            if key in st.session_state:
                st.session_state[key] = st.session_state[key]
    else:
        initialize()
        routes = read_map_routes()
        with st.container(border=True, key="route_panel"):
            a, b = st.columns(2)
            start = a.selectbox("A  ·  Walk from", LANDMARKS, key="route_start")
            mapped = set(routes.loc[routes.start == start, "finish"])
            destinations = sorted((p for p in LANDMARKS if p != start), key=lambda p: p not in mapped)
            if st.session_state.get("route_finish") not in destinations:
                st.session_state.route_finish = destinations[0]
            b.selectbox("B  ·  Walk to", destinations, key="route_finish",
                        format_func=lambda place: f"{place} · mapped" if place in mapped else place)
    if page.url_path != "landmarks":
        if shared_storage:
            st.html('<div class="scope-note">Shared database · Everyone with access can see recorded routes, minutes and dates.</div>')
        else:
            st.html('<div class="scope-note">Private session · Export walks before leaving. Records expire with this session.</div>')
    page.run()
except (OSError, sqlite3.Error, pd.errors.DatabaseError):
    logging.exception("CampusWalk storage error")
    st.error("CampusWalk could not access its data. Check that the data folder is writable and try again.")
