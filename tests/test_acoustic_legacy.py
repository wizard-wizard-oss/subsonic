import unittest
from unittest.mock import Mock
from pimedia.storage.database import Database
from pimedia.webapp.schema import MIGRATIONS
from pimedia.webapp.storage.acoustic import AcousticRepository
from pimedia.webapp.acoustic.service import AcousticAnalysis
from pimedia.webapp.mixes import MixError
from pimedia.webapp.entities import LibraryStatistics


class LegacyProfilesTest(unittest.TestCase):
    def test_existing_signatures_are_searchable_during_upgrade(self):
        db = Database(":memory:", MIGRATIONS[35:])
        self.addCleanup(db.close)
        repo = AcousticRepository(db)
        repo.discover(0, [("old",9,10,"can","rock"),("neighbor",8,10,"fela","world")], finished=True)
        for key in ("old","neighbor"):
            db.execute("INSERT INTO acoustic_legacy VALUES (?, ?, NULL, 1, 1)",(key,bytes([255,0])))
        library = Mock()
        library.song.side_effect=lambda user,key: {"id":key}
        service=AcousticAnalysis(repo,library,Mock())
        self.assertEqual(service.progress().usable,2)
        self.assertEqual(service.matches(None,"old").songs,[{"id":"neighbor"}])
        self.assertEqual(service.pairs(None).pairs[0].differentGenre,True)
        mix=service.mix(None,{"song":"old","weights":{"genre":1,"texture":1,"construction":1}})
        self.assertEqual(mix.songs,[{"id":"old"},{"id":"neighbor"}])
        self.assertTrue(mix.partial)
        self.assertFalse(service.mix(None,{"song":"old"}).partial)
        with self.assertRaises(MixError):
            service.mix(None,{"song":"old","weights":{"genre":0,"texture":0,"construction":5}})

    def test_progress_distinguishes_saved_signatures_and_remaining_work(self):
        db = Database(":memory:", MIGRATIONS[35:])
        self.addCleanup(db.close)
        repo = AcousticRepository(db)
        repo.discover(0, [(key, 0, 5, "", "") for key in ("old", "both", "pending", "failed")])
        db.execute("INSERT INTO acoustic_tracks(song) VALUES ('not-listed')")
        for key in ("old", "both", "not-listed"):
            db.execute("INSERT INTO acoustic_legacy VALUES (?, ?, NULL, 1, 1)", (key, b"old"))
        db.execute("UPDATE acoustic_tracks SET complete=1, detail_complete=1, vector=? WHERE song='both'", (b"new",))
        db.execute("UPDATE acoustic_tracks SET available=-1 WHERE song='failed'")
        stats = Mock()
        stats.get.return_value = LibraryStatistics(1, 1, 6, 0, 0, 1)
        service = AcousticAnalysis(repo, Mock(), stats)
        progress = service.progress()
        self.assertEqual((progress.analysed, progress.usable, progress.done), (3, 2, 1))
        self.assertEqual((progress.remaining, progress.failed, progress.total, progress.known), (2, 1, 6, 4))
        self.assertEqual((progress.unanalysed, progress.enrichment), (1, 1))
        repo.discover(1, [("not-listed", 0, 5, "", "")], finished=True)
        progress = service.progress()
        self.assertEqual((progress.analysed, progress.usable, progress.remaining), (3, 3, 3))

    def test_new_titles_are_processed_before_legacy_enrichment(self):
        db = Database(":memory:", MIGRATIONS[35:])
        self.addCleanup(db.close)
        repo = AcousticRepository(db)
        repo.discover(0, [("long", 99, 600, "", ""), ("short", 50, 60, "", ""),
                          ("new", 0, 900, "", "")], finished=True)
        for key in ("short", "long"):
            db.execute("INSERT INTO acoustic_legacy VALUES (?, ?, NULL, 1, 1)", (key, b"old"))
        self.assertEqual([row["song"] for row in repo.upcoming(0, 5)], ["new", "short", "long"])
        self.assertEqual([repo.claim(1).song for _ in range(3)], ["new", "short", "long"])
