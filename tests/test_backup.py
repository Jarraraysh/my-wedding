"""Il backup deve bastare per ripartire."""
import sqlite3
import tempfile
import unittest
import zipfile
from contextlib import closing
from pathlib import Path
from unittest import mock

from wedding import backup, config, database


class Backup(unittest.TestCase):
    def setUp(self):
        database.init()
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def test_contains_database_and_photos_but_no_password(self):
        (config.PHOTOS_DIR / "location.jpg").write_bytes(b"\xff\xd8\xfffoto")
        config.PASSWORD_FILE.write_text("segreta")
        self.addCleanup(config.PASSWORD_FILE.unlink)
        target = backup.create(self.folder)
        self.assertEqual(target.stat().st_mode & 0o777, 0o600)
        with zipfile.ZipFile(target) as archive:
            self.assertEqual(sorted(archive.namelist()), ["foto/location.jpg", "wedding.db"])
            archive.extractall(self.folder / "ripristino")
        with closing(sqlite3.connect(self.folder / "ripristino" / "wedding.db")) as con, database.connect() as live:
            for table in ("settings", "households", "guests"):
                query = f"select * from {table} order by id"
                self.assertEqual(con.execute(query).fetchall(), [tuple(row) for row in live.execute(query)])

    def test_keeps_only_the_latest_and_nothing_else_is_touched(self):
        for day in range(1, 5):
            (self.folder / f"matrimonio-2020-01-0{day}-000000.zip").touch()
        (self.folder / "altro.zip").touch()
        with mock.patch.object(backup, "KEEP", 2):
            new = backup.create(self.folder)
        self.assertEqual({file.name for file in self.folder.iterdir()},
                         {"altro.zip", "matrimonio-2020-01-04-000000.zip", new.name})
