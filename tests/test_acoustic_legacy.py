import unittest
from unittest.mock import Mock
from pimedia.storage.database import Database
from pimedia.webapp.schema import MIGRATIONS
from pimedia.webapp.storage.acoustic import AcousticRepository
from pimedia.webapp.acoustic.service import AcousticAnalysis
from pimedia.webapp.mixes import MixError
from pimedia.webapp.subsonic import SubsonicError
from pimedia.webapp.acoustic.mixer import CANDIDATE_PAGE, genre_score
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
        self.assertTrue(service.mix(None,{"song":"old"}).partial)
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

    def test_popular_titles_are_processed_first_even_with_legacy_signatures(self):
        db = Database(":memory:", MIGRATIONS[35:])
        self.addCleanup(db.close)
        repo = AcousticRepository(db)
        repo.discover(0, [("long", 99, 600, "", ""), ("short", 50, 60, "", ""),
                          ("new", 0, 900, "", "")], finished=True)
        for key in ("short", "long"):
            db.execute("INSERT INTO acoustic_legacy VALUES (?, ?, NULL, 1, 1)", (key, b"old"))
        self.assertEqual([row.song for row in repo.upcoming(0, 5)], ["long", "short", "new"])
        self.assertEqual([repo.claim(1).song for _ in range(3)], ["long", "short", "new"])

    def test_mix_continues_after_inaccessible_candidates(self):
        db = Database(":memory:", MIGRATIONS[35:])
        self.addCleanup(db.close)
        repo = AcousticRepository(db)
        private = [f"private-{i}" for i in range(CANDIDATE_PAGE + 3)]
        keys = ["seed", *private, "public"]
        repo.discover(0, [(key, 1, 10, key, "rock") for key in keys], finished=True)
        for key in keys:
            vector = b"\xff\x00" if key != "public" else b"\x00\xff"
            db.execute("INSERT INTO acoustic_legacy VALUES (?, ?, NULL, 1, 1)", (key, vector))
        self.assertEqual(repo.mix_seed("seed").song, "seed")
        self.assertEqual({profile.song for profile in repo.mix_candidates("seed", "", 10)}, set(sorted([*private, "public"])[:10]))
        library = Mock()
        def song(user, key):
            if key in private:
                raise SubsonicError(70)
            return {"id": key}
        library.song.side_effect = song
        service = AcousticAnalysis(repo, library, Mock())
        self.assertEqual(service.mix(None, {"song": "seed", "weights": {"genre": 4, "texture": 5, "construction": 0}}).songs, [{"id": "seed"}, {"id": "public"}])

    def test_rescan_excludes_missing_titles_without_removing_profiles(self):
        db = Database(":memory:", MIGRATIONS[35:])
        self.addCleanup(db.close)
        repo = AcousticRepository(db)
        repo.discover(0, [("removed", 10, 10, "a", "rock"), ("kept", 1, 10, "b", "rock")], finished=True)
        for key in ("removed", "kept"):
            db.execute("INSERT INTO acoustic_legacy VALUES (?, ?, NULL, 1, 1)", (key, b"old"))
        repo.scan_refresh(1)
        repo.discover(0, [("kept", 1, 10, "b", "rock")])
        self.assertEqual(set(repo.examples()), {"removed", "kept"})
        repo.discover(1, [], finished=True)
        self.assertEqual(repo.examples(), ["kept"])
        self.assertEqual(repo.progress_counts().analysed, 2)
        self.assertEqual(repo.progress_counts().usable, 1)
        self.assertEqual(db.query("PRAGMA foreign_key_check"), [])
        repo.restart()
        repo.discover(0, [("removed", 10, 10, "a", "rock")], finished=True)
        self.assertEqual(repo.examples(), ["removed"])

    def test_inventory_migration_preserves_existing_profiles(self):
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            path = directory + "/db"
            db = Database(path, MIGRATIONS[:40])
            db.execute("INSERT INTO acoustic_tracks(song, listed, vector, complete) VALUES ('old', 1, X'FF', 1)")
            db.execute("INSERT INTO acoustic_legacy VALUES ('old', X'AA', NULL, 1, 1)")
            db.execute("INSERT INTO acoustic_passages VALUES ('old',0,5,X'01',X'02',X'03',X'04',X'05',X'06',X'07')")
            db.close()
            db = Database(path, MIGRATIONS)
            self.addCleanup(db.close)
            self.assertEqual(AcousticRepository(db).vector("old"), b"\xff")
            self.assertEqual(db.one("SELECT vector FROM acoustic_legacy WHERE song='old'")[0], b"\xaa")
            self.assertEqual(db.one("SELECT envelope FROM acoustic_passages WHERE song='old'")[0], b"\x07")
            self.assertEqual(db.query("PRAGMA foreign_key_check"), [])

    def test_compact_genres_retain_their_family(self):
        for left, right in (("deephouse", "house"), ("drumandbass", "techno"), ("rhythmandblues", "soul")):
            with self.subTest(left=left):
                self.assertEqual(genre_score(left, right), .5)

    def test_quick_mix_favors_same_movement_and_excludes_reference_artist(self):
        db = Database(":memory:", MIGRATIONS[35:])
        self.addCleanup(db.close)
        repo = AcousticRepository(db)
        repo.discover(0, [("seed",10,10,"artist a","soul"), ("same-artist",9,10,"artist a","soul"),
                          ("soul-neighbor",8,10,"artist b","soul"), ("distant",7,10,"artist c","metal")], finished=True)
        for key, vector in (("seed",b'\xff\x00'),("same-artist",b'\xff\x00'),
                            ("soul-neighbor",b'\xfa\x10'),("distant",b'\x00\xff')):
            db.execute("INSERT INTO acoustic_legacy VALUES (?, ?, NULL, 1, 1)",(key,vector))
        library = Mock()
        library.song.side_effect=lambda user,key: {"id":key}
        service = AcousticAnalysis(repo,library,Mock())
        self.assertEqual(service.mix(None,{"song":"seed"}).songs,
                         [{"id":"soul-neighbor"}])
        weighted = service.mix(None,{"song":"seed","weights":{"genre":4,"texture":5,"construction":0}})
        self.assertEqual(weighted.songs[0],{"id":"seed"})
        self.assertIn({"id":"same-artist"},weighted.songs)

    def test_quick_mix_prioritizes_signature_over_id3_and_missing_construction(self):
        db=Database(':memory:',MIGRATIONS[35:])
        self.addCleanup(db.close)
        repo=AcousticRepository(db)
        repo.discover(0,[(key,0,10,key,genre) for key,genre in
                         [('seed','techno'),('same','techno'),('untagged',''),('rock','rock')]],finished=True)
        for key,vector in [('seed',[255,0]),('same',[240,120]),('untagged',[255,0]),('rock',[250,10])]:
            db.execute('UPDATE acoustic_tracks SET vector=?,complete=1 WHERE song=?',(bytes(vector),key))
        db.execute("UPDATE acoustic_tracks SET construction='[1,0,0,0,1,0,0,0]' WHERE song IN ('seed','same')")
        library=Mock()
        library.song.side_effect=lambda user,key:{'id':key}
        result=AcousticAnalysis(repo,library,Mock()).mix(None,{'song':'seed'})
        self.assertEqual(result.songs[:2],[{'id':'untagged'},{'id':'rock'}])
