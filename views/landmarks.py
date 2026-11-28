from urllib.parse import urlencode

import pandas as pd
import streamlit as st

from walks import BLOCK_POINTS, DIRECTORY


def landmark_link(name):
    point = BLOCK_POINTS.get("Block IV" if name == "KE Auditorium (Block IV)" else name)
    if point:
        query = f"{point['lat']},{point['lon']}"
    elif name == "Jonas Hall":
        query = "12.9316458,77.6063852"
    else:
        query = f"{name}, CHRIST University Central Campus, Hosur Road, Bengaluru"
    url = "https://www.google.com/maps/search/?" + urlencode({"api": 1, "query": query})
    return url, "Map pin" if point or name == "Jonas Hall" else "Map search"


st.header("Campus landmarks")
st.write("Choose a place and open its map. A pin marks the building or area. A search helps you find a place whose pin is still unconfirmed.")
places = pd.DataFrame(DIRECTORY)
kind = st.selectbox("Type of place", ["All places", *sorted(places["place_type"].unique())])
if kind != "All places":
    places = places[places["place_type"] == kind]

places = places.copy()
links = [landmark_link(name) for name in places["landmark"]]
places["map"] = [url for url, _ in links]
places["location"] = [label for _, label in links]
st.dataframe(places[["landmark", "map", "location", "place_type", "detail"]], hide_index=True, column_config={
    "landmark": "Place", "place_type": "Type of place", "detail": "What’s there?",
    "map": st.column_config.LinkColumn("Map", display_text="Open map"), "location": "Location detail",
})
