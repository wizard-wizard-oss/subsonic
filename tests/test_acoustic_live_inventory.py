import threading
import unittest
from unittest.mock import Mock

from pimedia.storage.database import Database
from pimedia.webapp.schema import MIGRATIONS
from pimedia.webapp.storage.acoustic import AcousticRepository
from pimedia.webapp.acoustic.service import AcousticAnalysis


class LiveInventoryTest(unittest.TestCase):
    def test_known_titles_are_claimed_while_scan_is_blocked(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            db = Database(d+"/test.db", MIGRATIONS[35:])
            repo = AcousticRepository(db)
            repo.discover(0, [("quiet", 1, 60, "", ""), ("popular", 100, 60, "", "")])
            started, release, finished = threading.Event(), threading.Event(), threading.Event()
            library = Mock()

            def albums(user, cursor):
                started.set()
                release.wait(5)
                finished.set()
                return []

            library.analysis_albums.side_effect = albums
            service = AcousticAnalysis(repo, library, Mock())
            try:
                first = service.next(None)
                self.assertEqual(first.job.song, "popular")
                self.assertTrue(started.wait(2))
                self.assertEqual(service.next(None).job.song, "quiet")
                self.assertEqual(service.next(None).status, "waiting")
            finally:
                release.set()
                finished.wait(5)
                with service.inventory_lock:
                    db.close()
