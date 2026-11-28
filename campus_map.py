"""Mark building areas on CHRIST's illustrated plan. Coordinates use the poster artwork."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import streamlit as st

# Coordinates on the poster scaled to 707 x 1000, before cropping.
AREAS = {
    "Main Gate": (130, 294), "South Gate": (578, 294),
    "Block I": (280, 247), "Block II": (400, 248),
    "Block III": (516, 250), "Jonas Hall": (565, 251),
    "Block IV": (557, 346), "Central Block": (255, 343),
    "Auditorium Block": (139, 344), "Christ Junior College": (189, 343),
    "Sports Complex": (389, 338),
    "UG Library (beside Block I)": (335, 269),
}
for venue, building in {
    "Knowledge Centre (Central Block)": "Central Block",
    "KE Auditorium (Block IV)": "Block IV",
    "Main Auditorium (Auditorium Block)": "Auditorium Block",
    "Block I Mini Auditorium": "Block I",
}.items():
    AREAS[venue] = AREAS[building]


@st.cache_data
def campus_plan():
    path = Path(__file__).parent / "data" / "central-campus-map.png"
    with Image.open(path) as image:
        return image.resize((1414, 2000)).crop((190, 409, 1220, 763)).convert("RGB")


def map_position(name):
    x, y = AREAS[name]
    return x * 2 - 190, y * 2 - 409


def route_plan(start, finish):
    image = campus_plan().copy()
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=23)
    for name, label, color in [(start, "A", "#194879"), (finish, "B", "#a54210")]:
        if name in AREAS:
            x, y = map_position(name)
            if AREAS.get(start) == AREAS.get(finish):
                x += -17 if label == "A" else 17
            draw.ellipse((x-17, y-17, x+17, y+17), fill=color, outline="white", width=3)
            draw.text((x, y), label, font=font, fill="white", anchor="mm")
    return image
