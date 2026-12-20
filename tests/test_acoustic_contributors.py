import unittest
from unittest.mock import Mock, patch
from pimedia.storage.database import Database
from pimedia.webapp.schema import MIGRATIONS
from pimedia.webapp.storage.acoustic import AcousticRepository
from pimedia.webapp.acoustic.service import AcousticAnalysis
from tests.test_acoustic_details import detail_measures


class ContributorsTest(unittest.TestCase):
    def test_only_accepted_passages_count_and_separate_browsers(self):
        db = Database(":memory:", MIGRATIONS)
        self.addCleanup(db.close)
        repo = AcousticRepository(db)
        repo.discover(0, [(str(i),0,5,"","") for i in range(4)], finished=True)
        service = AcousticAnalysis(repo,Mock(),Mock())
        user = Mock(id=7)
        for i,device in enumerate(("a"*32,"b"*32,"a"*32,None)):
            job = repo.claim(1000,7)
            fields=dict(detail_measures(),song=job.song,token=job.token,index=0,duration=5,
                        vector=[1]*200,device=device)
            with patch("pimedia.webapp.acoustic.service.time.time",return_value=1000+i):
                self.assertEqual(service.passage(fields,user).status,"saved")
                self.assertEqual(service.passage(fields,user).status,"expired")
        with patch("pimedia.webapp.acoustic.service.time.time",return_value=1010):
            stats=service.contributors(0).to_api()
            self.assertEqual(stats["count"],2)
            self.assertEqual(stats["tracksRate"],4)
            self.assertEqual(stats["passagesRate"],4)
            self.assertEqual(stats["devices"][0]["tracksRate"],2)
        with patch("pimedia.webapp.acoustic.service.time.time",return_value=1130):
            self.assertEqual(service.contributors(0).count,0)
