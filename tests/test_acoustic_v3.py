import unittest
from pimedia.webapp.acoustic.sampling import interval_for
from pimedia.webapp.acoustic.structure import construct
from pimedia.webapp.acoustic.mixer import weighted_score
from tests.test_acoustic_details import detail_measures


class AcousticV3Test(unittest.TestCase):
    def test_intervals_and_structure(self):
        self.assertEqual([interval_for(n) for n in (180,360,600,601)], [30,20,15,10])
        state = None
        for i in range(4):
            state, profile = construct(state, [1.,0.], [i/4,.8,.2], i, i == 3)
        self.assertGreater(profile[0],.9)  # répétition des signatures
        self.assertGreater(profile[1],0)  # montée d’énergie
        self.assertLess(profile[2],.01)  # variations de texture faibles
        self.assertGreater(weighted_score((1,0,0),(1,0,0)), weighted_score((0,1,1),(1,0,0)))

    def test_upgrade_preserves_legacy_and_owner(self):
        from pimedia.storage.database import Database
        from pimedia.webapp.schema import MIGRATIONS
        from pimedia.webapp.storage.acoustic import AcousticRepository
        from pimedia.webapp.acoustic.service import AcousticAnalysis
        from unittest.mock import Mock
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            path=directory+"/db"
            db=Database(path,MIGRATIONS[:37])
            db.execute("INSERT INTO acoustic_tracks(song,listed,complete,vector,passage,duration) VALUES ('old',1,1,X'FF',1,10)")
            db.close()
            db=Database(path,MIGRATIONS)
            repo=AcousticRepository(db)
            self.assertEqual(db.one("SELECT vector FROM acoustic_legacy WHERE song='old'")[0], b'\xff')
            self.assertEqual(repo.counts(),(0,1,0))
            self.assertEqual(repo.vector("old"),b"\xff")
            job=repo.claim(1,42)
            self.assertEqual(job.song,"old")
            service=AcousticAnalysis(repo,Mock(),Mock())
            fields=dict(detail_measures(),song="old",token=job.token,index=0,duration=10,vector=[1]*200)
            self.assertEqual(service.passage(fields,Mock(id=43)).status,"expired")
            self.assertEqual(service.passage(fields,Mock(id=42)).status,"saved")
            self.assertIsNotNone(repo.mix_seed("old"))
            self.assertFalse(db.query("PRAGMA foreign_key_check"))
            db.close()
