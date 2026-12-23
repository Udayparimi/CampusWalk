from core.database import campus_today
import os

import streamlit as st

from core.database import read_walks, save_walk
from walks import route_walks

start, finish = st.session_state.route_start, st.session_state.route_finish
st.subheader("How long did your walk take?")
st.write(f"Time your walk from **{start}** to **{finish}**, then enter the result.")
if os.environ.get("CAMPUSWALK_DB"):
    st.warning("Shared storage is enabled. Other visitors can view and download saved routes, minutes and dates.")
else:
    st.caption("Walks are private to this session. Download them before leaving to keep a copy.")
with st.form(f"record_walk_{start}_{finish}", clear_on_submit=True):
    a, b = st.columns(2)
    minutes = a.number_input("Walking time (whole minutes)", 1, 240, value=None, placeholder="Enter minutes")
    today = campus_today()
    walked_on = b.date_input("Date walked", value=today, max_value=today,
                             key=f"walk_date_{start}_{finish}")
    if st.form_submit_button("Save walk", type="primary"):
        if minutes is None or walked_on is None:
            st.warning("Enter the walking time and date before saving.")
        else:
            save_walk(start, finish, minutes, walked_on)
            st.success(f"Saved your {minutes}-minute walk. The planner now includes it for this direction.")
saved = route_walks(read_walks(), start, finish)
if not saved.empty:
    st.dataframe(saved[["walked_on", "minutes"]].rename(columns={"walked_on": "Date walked", "minutes": "Minutes"}),
                 hide_index=True)
st.page_link("views/planner.py", label="See my departure time", icon=":material/arrow_forward:")
