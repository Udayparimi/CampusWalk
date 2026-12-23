"""Open a short-lived SQLite connection for each read or write."""
import csv
import os
import sqlite3
from contextvars import ContextVar

# The Streamlit script runs in a separate context for each session.
session_database = ContextVar("session_database", default=None)
from contextlib import closing
from datetime import date, datetime
from zoneinfo import ZoneInfo
from pathlib import Path

import pandas as pd

from walks import LANDMARKS

DATA = Path(__file__).resolve().parent.parent / "data"


def campus_today(now=None):
    zone = ZoneInfo("Asia/Kolkata")
    return (datetime.now(zone) if now is None else now.astimezone(zone)).date()


def database_path():
    return session_database.get() or Path(os.environ.get("CAMPUSWALK_DB", DATA / "campuswalk.sqlite3"))


def connect():
    return sqlite3.connect(database_path(), timeout=60)


def initialize():
    """Create and seed the database once, even on simultaneous first visits."""
    database_path().parent.mkdir(parents=True, exist_ok=True)
    with closing(connect()) as db, db:
        if db.execute("PRAGMA user_version").fetchone()[0] == 4:
            return
        db.execute("BEGIN IMMEDIATE")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version > 4:
            raise sqlite3.DatabaseError("This database was created by a newer CampusWalk release.")
        if version == 4:
            return
        db.execute("""CREATE TABLE IF NOT EXISTS walks (
            id INTEGER PRIMARY KEY,
            start TEXT NOT NULL, finish TEXT NOT NULL CHECK (finish <> start),
            minutes INTEGER NOT NULL CHECK (minutes BETWEEN 1 AND 240),
            source TEXT NOT NULL CHECK (source IN ('Sample', 'Recorded')),
            walked_on TEXT,
            CHECK (source = 'Sample' OR walked_on IS NOT NULL)
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS map_routes (
            start TEXT NOT NULL, finish TEXT NOT NULL, metres INTEGER NOT NULL,
            minutes INTEGER NOT NULL, restricted INTEGER NOT NULL, checked_on TEXT NOT NULL,
            source_url TEXT NOT NULL, PRIMARY KEY (start, finish)
        )""")
        if "via" not in [row[1] for row in db.execute("PRAGMA table_info(map_routes)")]:
            db.execute("ALTER TABLE map_routes ADD COLUMN via TEXT")
        with (DATA / "map_routes.csv").open(encoding="utf-8", newline="") as file:
            db.executemany("""INSERT OR REPLACE INTO map_routes (start, finish, metres, minutes, restricted, checked_on, source_url, via) VALUES
                (:start, :finish, :metres, :minutes, :restricted, :checked_on, :source_url, :via)""",
                           csv.DictReader(file))
        db.execute("PRAGMA user_version = 4")


def read_map_routes():
    with closing(connect()) as db:
        return pd.read_sql_query("SELECT start, finish, metres, minutes, restricted, checked_on, source_url, via FROM map_routes ORDER BY metres, start", db)


def read_walks():
    with closing(connect()) as db:
        return pd.read_sql_query("SELECT start, finish, minutes, source, walked_on FROM walks WHERE source = 'Recorded' ORDER BY id", db)


def save_walk(start, finish, minutes, walked_on):
    if start not in LANDMARKS or finish not in LANDMARKS or start == finish:
        raise ValueError("Choose two different campus landmarks.")
    if type(minutes) is not int or not 1 <= minutes <= 240:
        raise ValueError("Enter a whole number of minutes between 1 and 240.")
    if type(walked_on) is not date or walked_on > campus_today():
        raise ValueError("Choose today or an earlier date.")
    with closing(connect()) as db, db:
        db.execute("INSERT INTO walks(start, finish, minutes, source, walked_on) VALUES (?, ?, ?, 'Recorded', ?)",
                   (start, finish, minutes, walked_on.isoformat()))


def check_database():
    with closing(connect()) as db:
        return db.execute("PRAGMA quick_check").fetchone()[0]
