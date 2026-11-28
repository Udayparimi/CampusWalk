"""Release checks using temporary SQLite databases and the shipped data files."""
import csv
import math
import os
import sqlite3
import tempfile
import unittest
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import date, time
from itertools import permutations
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from core import database
from walks import BLOCK_POINTS, LANDMARKS, departure


class ReleaseChecks(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, CAMPUSWALK_DB=str(self.folder / "walks.sqlite3")))

    def test_parallel_writers_and_readers(self):
        pairs = list(permutations(LANDMARKS, 2)) * 3

        def record(index_and_pair):
            index, (start, finish) = index_and_pair
            database.initialize()
            database.save_walk(start, finish, index % 240 + 1, date.today())
            if index % 50 == 0:
                self.assertEqual(len(database.read_map_routes()), 54)
                self.assertEqual(database.check_database(), "ok")

        with ThreadPoolExecutor(max_workers=16) as pool:
            list(pool.map(record, enumerate(pairs)))
        rows = database.read_walks()
        expected = Counter((a, b, i % 240 + 1) for i, (a, b) in enumerate(pairs))
        self.assertEqual(Counter(rows[["start", "finish", "minutes"]].itertuples(index=False, name=None)), expected)

    def test_every_minute_of_day(self):
        for clock in range(1440):
            for duration in (1, 3.5, 239.5, 240):
                for extra in (0, 1, 120):
                    minute = clock - math.ceil(duration) - extra
                    hour, rem = divmod(minute % 1440, 60)
                    expected = f"{hour % 12 or 12}:{rem:02d} {'AM' if hour < 12 else 'PM'}"
                    self.assertEqual(departure(time(clock // 60, clock % 60), duration, extra),
                                     (expected, minute < 0))

    def test_failed_import_rolls_back_and_can_retry(self):
        with (database.DATA / "map_routes.csv").open(encoding="utf-8") as f:
            lines = f.readlines()
        (self.folder / "map_routes.csv").write_text("".join(lines[:2]) + "broken\n", encoding="utf-8")
        with patch.object(database, "DATA", self.folder), self.assertRaises(sqlite3.IntegrityError):
            database.initialize()
        with closing(database.connect()) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT count(*) FROM sqlite_master WHERE type='table'").fetchone()[0], 0)
        database.initialize()
        self.assertEqual(len(database.read_map_routes()), 54)

    def test_future_database_preserves_version_and_rows(self):
        database.initialize()
        database.save_walk("Block III", "Block IV", 3, date.today())
        with closing(database.connect()) as db, db:
            db.execute("PRAGMA user_version=5")
        with self.assertRaises(sqlite3.DatabaseError):
            database.initialize()
        with closing(database.connect()) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 5)
        self.assertEqual(database.read_walks().minutes.tolist(), [3])

    def test_all_route_records_and_direction_links(self):
        database.initialize()
        with (database.DATA / "map_routes.csv").open(encoding="utf-8") as f:
            expected = sorted(csv.DictReader(f), key=lambda r: (r["start"], r["finish"]))
        actual = database.read_map_routes().sort_values(["start", "finish"]).astype(str)
        self.assertEqual(actual.to_dict("records"), expected)
        endpoints = {}
        for r in expected:
            u = urlparse(r["source_url"])
            self.assertEqual((u.scheme, u.netloc, u.path), ("https", "www.google.com", "/maps/dir/"))
            q = parse_qs(u.query)
            self.assertEqual(q["travelmode"], ["walking"])
            self.assertIn(r["restricted"], ("0", "1"))
            self.assertGreater(int(r["metres"]), 0)
            self.assertGreater(int(r["minutes"]), 0)
            for field, key in (("start", "origin"), ("finish", "destination")):
                name, location = r[field], q[key][0]
                self.assertIn(name, LANDMARKS)
                self.assertEqual(endpoints.setdefault(name, location), location)
                if name in BLOCK_POINTS:
                    point = BLOCK_POINTS[name]
                    self.assertEqual(location, f"{point['lat']},{point['lon']}")
