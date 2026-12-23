import os
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
from core import database


def session():
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=60).run()
    app.switch_page("views/record.py").run()
    assert not app.exception
    return app


def record(app):
    app.number_input[0].set_value(11)
    app.button[0].click().run()
    assert app.success and not app.exception


class WalkSessions(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ))
        os.environ.pop("CAMPUSWALK_DB", None)

    def test_private_rerun(self):
        a, b = session(), session()
        record(a)
        self.assertEqual(a.run().dataframe[0].value["Minutes"].tolist(), [11])
        self.assertFalse(b.run().dataframe)

    def test_persistent_opt_in(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        os.environ["CAMPUSWALK_DB"] = str(Path(folder) / "walks.sqlite3")
        record(session())
        self.assertEqual(session().dataframe[0].value["Minutes"].tolist(), [11])

    def test_midnight_in_bengaluru(self):
        before = datetime(2026, 5, 1, 18, 29, tzinfo=timezone.utc)
        after = datetime(2026, 5, 1, 18, 30, tzinfo=timezone.utc)
        self.assertEqual(database.campus_today(before), date(2026, 5, 1))
        self.assertEqual(database.campus_today(after), date(2026, 5, 2))
        with patch.object(database, "campus_today", return_value=date(2026, 5, 2)):
            app = session()
            self.assertEqual(app.date_input[0].value, date(2026, 5, 2))
            record(app)
            self.assertEqual(str(app.dataframe[0].value["Date walked"].iloc[0]), "2026-05-02")

    def test_open_form_across_midnight(self):
        with patch.object(database, "campus_today", return_value=date(2026, 5, 2)) as today:
            app = session()
            app.date_input[0].set_value(date(2026, 5, 1))
            today.return_value = date(2026, 5, 3)
            record(app)
            self.assertEqual(str(app.dataframe[0].value["Date walked"].iloc[0]), "2026-05-01")
