"""Landmarks and walking-time calculations."""
import csv
import math
from pathlib import Path
from datetime import date, datetime, timedelta


with (Path(__file__).parent / "data" / "landmarks.csv").open(encoding="utf-8", newline="") as file:
    DIRECTORY = list(csv.DictReader(file))
LANDMARKS = [entry["landmark"] for entry in DIRECTORY]

with (Path(__file__).parent / "data" / "block_points.csv").open(encoding="utf-8", newline="") as file:
    BLOCK_POINTS = {row["block"]: row for row in csv.DictReader(file)}


def direct_distance(start, finish):
    """Approximate straight-line metres between two nearby map points."""
    a, b = BLOCK_POINTS[start], BLOCK_POINTS[finish]
    lat1, lat2 = math.radians(float(a["lat"])), math.radians(float(b["lat"]))
    lon_delta = math.radians(float(b["lon"]) - float(a["lon"]))
    east = lon_delta * math.cos((lat1 + lat2) / 2)
    metres = 6371000 * math.hypot(lat2 - lat1, east)
    return round(metres / 10) * 10


def route_walks(rows, start, finish):
    return rows[(rows.start == start) & (rows.finish == finish) & (rows.source == "Recorded")]


def departure(arrival, minutes, extra):
    target = datetime.combine(date.today(), arrival)
    leave = target - timedelta(minutes=math.ceil(minutes) + extra)
    return leave.strftime("%I:%M %p").lstrip("0"), leave.date() < target.date()
