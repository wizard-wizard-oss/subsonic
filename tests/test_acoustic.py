import unittest
from pimedia.storage.database import Database
from pimedia.webapp.schema import MIGRATIONS
from pimedia.webapp.storage.acoustic import AcousticRepository
from pimedia.webapp.acoustic.details import PassageDetails
from tests.test_acoustic_details import detail_measures


class AcousticTest(unittest.TestCase):
    def test_public_coverage_counts_distinct_profiles_and_inventory_estimate(self):
        from unittest.mock import Mock
        from pimedia.webapp.acoustic.service import AcousticAnalysis
        from pimedia.webapp.entities import LibraryStatistics
        db = Database(':memory:', MIGRATIONS)
        self.addCleanup(db.close)
        repo = AcousticRepository(db)
        repo.discover(0, [(s,0,5,'','') for s in ('initial','detailed','pending')])
        db.execute("INSERT INTO acoustic_legacy VALUES ('initial',X'FF',NULL,1,1)")
        db.execute("INSERT INTO acoustic_legacy VALUES ('detailed',X'FF',NULL,1,1)")
        db.execute("UPDATE acoustic_tracks SET vector=X'FF',complete=1,detail_complete=1 WHERE song='detailed'")
        db.execute("INSERT INTO acoustic_tracks(song,listed) VALUES ('unlisted',0)")
        db.execute("INSERT INTO acoustic_legacy VALUES ('unlisted',X'FF',NULL,1,1)")
        statistics = Mock()
        statistics.get.return_value = LibraryStatistics(1,1,10,0,0,1)
        service = AcousticAnalysis(repo,Mock(),statistics)
        self.assertEqual(service.coverage().to_api(),{'total':10,'initial':1,'detailed':1,'leaders':[]})

    def test_home_contributors_credit_only_completed_detailed_analyses_by_account(self):
        from unittest.mock import Mock
        from pimedia.webapp.acoustic.service import AcousticAnalysis
        from pimedia.webapp.storage.users import UserRepository
        db=Database(':memory:',MIGRATIONS)
        self.addCleanup(db.close)
        repo=AcousticRepository(db)
        users=UserRepository(db)
        manu=users.save_login('Manu','s','t',('stream',)).id
        roberto=users.save_login('Roberto','s','t',('stream',)).id
        repo.discover(0,[(key,0,5,'','') for key in ('one','two','three','unfinished','anonymous')],finished=True)
        for key,owner in [('one',manu),('two',manu),('three',roberto),('anonymous',None)]:
            db.execute('UPDATE acoustic_tracks SET vector=?,complete=1,detail_complete=1,owner_id=? WHERE song=?',
                       (b'\xff',owner,key))
        db.execute("UPDATE acoustic_tracks SET owner_id=? WHERE song='unfinished'",(roberto,))
        self.assertEqual(AcousticAnalysis(repo,Mock(),Mock()).coverage().to_api()['leaders'],
                         [{'name':'Manu','tracks':2},{'name':'Roberto','tracks':1}])

    def test_three_workers_and_expired_reservation(self):
        db = Database(':memory:', MIGRATIONS)
        repo = AcousticRepository(db)
        repo.discover(0, [(s,0,5,'','') for s in 'abc'], finished=True)
        jobs = [repo.claim(10) for _ in range(3)]
        self.assertEqual({j.song for j in jobs}, {'a', 'b', 'c'})
        self.assertIsNone(repo.claim(11))
        repo.save(jobs[0].song, jobs[0].token, 0, 5, b'x', True, 11, details=PassageDetails.from_fields(detail_measures(),0,5))
        self.assertIn(repo.claim(10000).song, {jobs[1].song, jobs[2].song})
        self.assertEqual(repo.counts()[0], 1)

    def test_rank_uses_sound_and_rejects_late_result(self):
        from unittest.mock import Mock
        from pimedia.webapp.acoustic.service import AcousticAnalysis, DIMENSIONS
        db = Database(':memory:', MIGRATIONS)
        repo = AcousticRepository(db)
        library = Mock()
        library.song.side_effect = lambda user, key: {"id": key}
        service = AcousticAnalysis(repo, library, Mock())
        repo.discover(0, [(s,0,5,s,'') for s in ['seed','near','distant']], finished=True)
        stale = repo.claim(0)
        jobs = [repo.claim(10000) for _ in range(3)]
        for job in jobs:
            values = [0] * DIMENSIONS
            values[1 if job.song == 'distant' else 0] = 1
            service.passage(dict(detail_measures(), **job.to_api(), index=0, vector=values, features=[.5,.5,.5]))
        repo.fail(stale.song, stale.token, 0)
        self.assertEqual(service.progress().done, 3)
        self.assertEqual(service.matches(None, 'seed').songs, [{"id": "near"}, {"id": "distant"}])
        self.assertEqual(service.next(None).status, 'complete')

    def test_reopen_keeps_signatures(self):
        import os
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, 'test.db')
            db = Database(path, MIGRATIONS)
            repo = AcousticRepository(db)
            repo.discover(0, [('a',0,5,'','')], finished=True)
            job = repo.claim(0)
            repo.save(job.song, job.token, 0, 5, b'x', True, 1, details=PassageDetails.from_fields(detail_measures(),0,5))
            db.close()
            reopened = Database(path, MIGRATIONS)
            self.assertEqual(AcousticRepository(reopened).vector('a'), b'x')
            self.assertFalse(reopened.query('PRAGMA foreign_key_check'))
            reopened.close()
