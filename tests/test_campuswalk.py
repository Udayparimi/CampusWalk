import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from datetime import date, time, timedelta
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from core.database import check_database, database_path, initialize, read_map_routes, read_walks, save_walk
from walks import departure, route_walks

ROOT = Path(__file__).resolve().parents[1]


class CampusWalkTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.enterContext(patch.dict(os.environ, CAMPUSWALK_DB=str(Path(folder.name) / "test.sqlite3")))

    def test_first_launch_and_repeat_launch(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda _: initialize(), range(4)))
        self.assertTrue(read_walks().empty)
        routes = read_map_routes()
        self.assertEqual(len(routes), 54)
        self.assertEqual(len(routes.drop_duplicates(["start", "finish"])), 54)
        self.assertTrue(routes["source_url"].str.startswith("https://www.google.com/maps/dir/").all())
        self.assertEqual(check_database(), "ok")

    def test_upgrade_preserves_observations_and_hides_old_demo(self):
        with closing(sqlite3.connect(database_path())) as db, db:
            db.execute("CREATE TABLE walks(id INTEGER PRIMARY KEY, start TEXT, finish TEXT, minutes INTEGER, source TEXT, walked_on TEXT)")
            db.executemany("INSERT INTO walks VALUES(NULL,'Main Gate','Central Block',?,?,?)", [
                (6, "Sample", None), (8, "Recorded", "2026-11-27")])
            db.execute("PRAGMA user_version = 1")
        initialize()
        self.assertEqual(read_walks().minutes.tolist(), [8])
        self.assertEqual(len(read_map_routes()), 54)

    def test_reopen_in_new_python_process(self):
        initialize()
        save_walk("Main Gate", "Central Block", 9, date.today())
        script = ("from core.database import initialize, read_walks, check_database; "
                  "initialize(); r=read_walks(); print(len(r), r[r.source=='Recorded'].minutes.tolist(), check_database())")
        output = subprocess.check_output([sys.executable, "-B", "-c", script], cwd=ROOT, text=True)
        self.assertEqual(output.strip(), "1 [9] ok")

    def test_reject_invalid_walks(self):
        initialize()
        for walk in [
            ("Block I", "Block I", 5, date.today()),
            ("Unknown", "Block I", 5, date.today()),
            ("Main Gate", "Block I", 0, date.today()),
            ("Main Gate", "Block I", 241, date.today()),
            ("Main Gate", "Block I", 5, date.today() + timedelta(days=1)),
        ]:
            with self.subTest(walk=walk), self.assertRaises(ValueError):
                save_walk(*walk)
        self.assertTrue(read_walks().empty)

    def test_departure_and_direction(self):
        initialize()
        save_walk("Main Gate", "Central Block", 6, date.today())
        route = route_walks(read_walks(), "Main Gate", "Central Block")
        self.assertEqual(departure(time(10), route.minutes.median(), 2), ("9:52 AM", False))
        self.assertEqual(departure(time(0, 2), 5.5, 2), ("11:54 PM", True))
        self.assertTrue(route_walks(read_walks(), "Block III", "Central Block").empty)
        save_walk("Main Gate", "Central Block", 9, date.today())
        self.assertEqual(route_walks(read_walks(), "Main Gate", "Central Block").minutes.tolist(), [6, 9])
        self.assertEqual(len(route_walks(read_walks(), "Central Block", "Main Gate")), 0)

    def test_database_view_only_exposes_public_walk_fields(self):
        initialize()
        save_walk("Block III", "Block IV", 4, date.today())
        with closing(sqlite3.connect(database_path())) as db, db:
            db.execute("ALTER TABLE walks ADD COLUMN private_note TEXT")
            db.execute("UPDATE walks SET private_note = 'local-only'")
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
        app.switch_page("views/database.py").run()
        app.radio[0].set_value("Recorded").run()
        self.assertEqual(list(app.dataframe[0].value.columns),
                         ["From", "To", "Observed minutes", "Date walked"])

    def test_planner_shows_route_map(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
        self.assertFalse(any(button.label == "View the campus map" for button in app.sidebar.button))
        self.assertTrue(app.get("image"))
        self.assertFalse(app.exception)

    def test_full_student_flow(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
        self.assertFalse(app.exception or app.error)
        self.assertEqual(app.metric[0].value, "270 m")
        self.assertIsNone(app.time_input[0].value)
        app.time_input[0].set_value(time(23, 59)).run()
        self.assertTrue(any("12:02 AM" in h.proto.body and "Next day" in h.proto.body for h in app.get("html")))
        app.radio[0].set_value("Arrive by").run()
        self.assertIsNone(app.time_input[0].value)
        app.time_input[0].set_value(time(0, 2)).run()
        self.assertTrue(any("11:59 PM" in h.proto.body and "Previous day" in h.proto.body for h in app.get("html")))
        self.assertTrue(any("Google Maps walking-time estimate" in c.value for c in app.caption))
        app.switch_page("views/record.py").run()
        app.button[0].click().run()
        self.assertTrue(app.warning)
        app.number_input[0].set_value(9)
        app.button[0].click().run()
        self.assertTrue(app.success)
        self.assertEqual(app.dataframe[0].value["Minutes"].tolist(), [9])
        app.switch_page("views/planner.py").run()
        self.assertTrue(any("Recorded timings" in c.value for c in app.caption))
        app.switch_page("views/compare.py").run()
        self.assertEqual(len(app.get("vega_lite_chart")), 2)
        app.radio[0].set_value("Recorded timings").run()
        self.assertEqual(len(app.get("vega_lite_chart")), 2)
        app.switch_page("views/database.py").run()
        app.button[0].click().run()
        self.assertTrue(any("Connected" in m.value for m in app.success))
        self.assertEqual([m.value for m in app.metric], ["54", "1", "1"])
        app.radio[0].set_value("Recorded").run()
        self.assertEqual(len(app.dataframe[0].value), 1)
        self.assertTrue(app.get("download_button"))
        app.switch_page("views/landmarks.py").run()
        self.assertEqual(len(app.dataframe[0].value), 19)
        self.assertFalse(app.exception or app.error)
