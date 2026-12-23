from datetime import datetime, timedelta
from core.database import campus_today
from html import escape
from math import ceil
from urllib.parse import urlencode

import streamlit as st

from campus_map import AREAS, route_plan
from core.database import read_map_routes, read_walks
from walks import BLOCK_POINTS, departure, direct_distance, route_walks

start, finish = st.session_state.route_start, st.session_state.route_finish
current = route_walks(read_walks(), start, finish)
routes = read_map_routes()
matched = routes[(routes.start == start) & (routes.finish == finish)]
mapped = None if matched.empty else matched.iloc[0]
minutes = current.minutes.median() if not current.empty else None
if minutes is None and mapped is not None:
    minutes = mapped.minutes

plan, atlas = st.columns([1, 1.16], gap="large")
with plan:
    if minutes is None:
        st.info("This direction needs its first timed walk. You can still look up directions below.")
    else:
        with st.container(border=True, key="schedule"):
            ticket = st.empty()
            mode = st.radio("Plan your time", ["Leave at", "Arrive by"], horizontal=True)
            chosen = st.time_input("Departure time" if mode == "Leave at" else "Arrival time",
                                   value=None, step=60, key=f"time_{mode}")
            extra = 0
            if mode == "Arrive by":
                extra = st.number_input("Extra minutes to arrive early", 0, 120, value=None) or 0
            if chosen is None:
                st.caption("Choose a time above to calculate your arrival or the latest time to leave.")
            if chosen is not None:
                if mode == "Leave at":
                    start_time = datetime.combine(campus_today(), chosen)
                    arrival = start_time + timedelta(minutes=ceil(minutes))
                    result = arrival.strftime("%I:%M %p").lstrip("0")
                    day = "Next day · " if arrival.date() > start_time.date() else ""
                    heading = "Estimated arrival"
                else:
                    result, previous = departure(chosen, minutes, extra)
                    day = "Previous day · " if previous else ""
                    heading = "Leave by"
                ticket.html(f'<section class="pass"><div><span class="small">{heading}</span>'
                        f'<h2>{result}</h2><p>{day}{escape(start)} → {escape(finish)}</p></div>'
                        f'<div class="stub"><strong>{minutes:g} min</strong>walking time</div></section>')

    if mapped is not None:
        a, b = st.columns(2)
        a.metric("Walking distance", f"{mapped.metres} m")
        b.metric("Typical walk", f"{minutes:g} min")
    elif minutes is not None:
        st.metric("Typical recorded walk", f"{minutes:g} min")
    if not current.empty:
        st.caption(f"Recorded timings · median of {len(current)} walk(s) in this direction.")
    elif mapped is not None:
        st.caption(f"Google Maps walking-time estimate via {mapped.via} · checked {mapped.checked_on}.")

with atlas:
    st.subheader("Campus map")
    st.write(f"**A · {start}** → **B · {finish}**")
    if mapped is not None:
        url = mapped.source_url
        if not current.empty:
            st.caption(f"Mapped distance checked {mapped.checked_on}. Timings come from your saved walks.")
        if "SG Palya" in mapped.via:
            st.warning("This mapped route uses streets outside campus.")
        if mapped.restricted:
            st.caption("Google Maps flags restricted access or private roads.")
    else:
        def endpoint(name):
            if name in BLOCK_POINTS:
                point = BLOCK_POINTS[name]
                return f"{point['lat']},{point['lon']}"
            return f"{name}, CHRIST University, Hosur Road, Bengaluru"
        url = "https://www.google.com/maps/dir/?" + urlencode(dict(
            api=1, origin=endpoint(start), destination=endpoint(finish), travelmode="walking"))
        st.caption("Check the pins before starting. This direction has no verified map measurement yet.")
    st.link_button("Open walking directions in Google Maps", url, type="primary", width="stretch")

    try:
        st.image(route_plan(start, finish), width="stretch")
    except OSError:
        st.info("The campus illustration is unavailable. Use the walking directions below.")
    missing = [name for name in (start, finish) if name not in AREAS]
    if missing:
        st.caption("Location unmarked on this plan: " + ", ".join(missing) + ".")
    st.caption("Building areas on CHRIST’s illustrated campus plan. Open walking directions to follow the path.")
    if start in BLOCK_POINTS and finish in BLOCK_POINTS:
        with st.expander("Map pins and straight-line distance"):
            st.metric("Straight-line distance", f"≈ {direct_distance(start, finish)} m")
            for name in (start, finish):
                point = BLOCK_POINTS[name]
                st.markdown(f"[{name}]({point['source_url']}) · {point['reference']}")
            st.caption("Map references include © OpenStreetMap contributors · [ODbL](https://www.openstreetmap.org/copyright)")
    st.page_link("views/record.py", label="Record a walk on this route", icon=":material/timer:")
    st.page_link("views/compare.py", label="Compare walking times", icon=":material/bar_chart:")
