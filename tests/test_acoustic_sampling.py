import os
import tempfile
import unittest
from unittest.mock import Mock

from pimedia.storage.database import Database
from pimedia.webapp.schema import MIGRATIONS
from pimedia.webapp.storage.acoustic import AcousticRepository
from pimedia.webapp.acoustic.service import AcousticAnalysis, DIMENSIONS
from tests.test_acoustic_details import detail_measures


def track(song, plays, artist="Band", genre="Rock", duration=5):
    return dict(id=song, plays=plays, artist=artist, genre=genre, duration=duration)


class SamplingTest(unittest.TestCase):
    def setUp(self):
        self.db = Database(":memory:", MIGRATIONS)
        self.addCleanup(self.db.close)
        self.repo = AcousticRepository(self.db)
        self.library = Mock()
        self.library.song.side_effect = lambda user, key: {"id": key}
        self.service = AcousticAnalysis(self.repo, self.library, Mock())

    def inventory(self, songs):
        self.library.analysis_albums.side_effect = [[{"id": "a"}], []]
        self.library.album.return_value = {"songs": songs}
        self.service.inventory_lock.acquire()
        self.service.inventory(None)

    def record(self, job, index, axis=0):
        vector = [0] * DIMENSIONS
        vector[axis] = 1
        return self.service.passage(dict(detail_measures(), song=job.song, token=job.token, index=index, vector=vector, duration=600, features=[.5,.5,.5]))

    def test_global_priority_checkpoint_and_expiry(self):
        self.inventory([track("quiet", 0), track("long", 93, duration=600), track("mid", 3)])
        first = self.service.next(None).job
        self.assertEqual(first.song, "long")
        self.assertEqual(self.service.next(None).job.song, "mid")
        self.assertEqual(self.record(first, 0).status, "more")
        self.assertEqual(self.record(first, 0).status, "expired")
        resumed = self.repo.claim(10**10)
        self.assertEqual((resumed.song, resumed.passage), ("long", 1))
        self.assertEqual(self.record(first, 1).status, "expired")
        for i in range(1, 40):
            result = self.record(resumed, i, 1)
        self.assertEqual(result.status, "saved")
        vector = self.repo.vector("long")
        self.assertGreater(vector[0], 0)
        self.assertGreater(vector[1], vector[0])
        self.assertEqual(self.service.progress().done, 1)

    def test_filters_preserve_acoustic_order_and_known_different_genre(self):
        self.inventory([track("s",10),track("same",9,"Bând"),track("rock",8,"Else"),
                        track("jazz",7,"Other","Jazz"),track("unknown",6,"Other","")])
        for i in range(5):
            self.record(self.service.next(None).job, 0)
        self.assertEqual([s["id"] for s in self.service.matches(None,"s",False,True).songs], ["jazz"])
        self.assertIn({"id":"same"}, self.service.matches(None,"s",True,False).songs)
        self.assertNotIn({"id":"same"}, self.service.matches(None,"s").songs)

    def test_upgrade_preserves_old_signature_and_requires_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory,"upgrade.db")
            db = Database(path, MIGRATIONS[:36])
            db.execute("INSERT INTO acoustic_tracks(song,vector) VALUES ('old',X'10')")
            db.execute("UPDATE acoustic_scan SET cursor=-1")
            db.close()
            db = Database(path,MIGRATIONS[:37])
            repo = AcousticRepository(db)
            self.assertEqual(db.one("SELECT vector FROM acoustic_tracks WHERE song='old'")[0], b'\x10')
            self.assertEqual(db.one("SELECT listed FROM acoustic_tracks WHERE song='old'")[0],0)
            self.assertEqual(repo.cursor(),0)
            self.assertEqual(db.query("PRAGMA foreign_key_check"),[])
            db.close()
