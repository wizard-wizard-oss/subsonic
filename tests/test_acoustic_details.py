import struct
import tempfile
import unittest
from unittest.mock import Mock

from pimedia.storage.database import Database
from pimedia.webapp.schema import MIGRATIONS
from pimedia.webapp.storage.acoustic import AcousticRepository
from pimedia.webapp.acoustic.service import AcousticAnalysis
from pimedia.webapp.acoustic.entities import Checkpoint


def detail_measures(value=.25, seconds=5):
    return dict(vector=[value]*200, features=[.3,.5,.5], tags=[value]*50,
                melMean=[.1]*96, melVariance=[.2]*96, chroma=[1/12]*12,
                envelope=[.1]*(50*seconds))


def detailed_fields(job, index=0, value=.25):
    return dict(song=job.song, token=job.token, index=index, duration=35, **detail_measures(value))


class DetailedAcousticTest(unittest.TestCase):
    def test_selected_reference_gets_priority_and_can_resume_after_three_passages(self):
        db=Database(':memory:',MIGRATIONS)
        self.addCleanup(db.close)
        repo=AcousticRepository(db)
        library=Mock()
        library.song.return_value={'id':'marsch','duration':446}
        service=AcousticAnalysis(repo,library,Mock())
        repo.discover(0,[('other',100,60,'',''),('marsch',0,446,'spitzer','electronic')],finished=True)
        db.execute("INSERT INTO acoustic_legacy VALUES ('marsch',?,NULL,1,1)",(bytes([18]*200),))
        task=service.next(None,'marsch').to_api()
        self.assertEqual(task['job']['song'],'marsch')
        self.assertEqual(task['previewPassages'],3)
        self.assertEqual(service.next(None,'marsch').status,'waiting')
        job=task['job']
        for index in range(3):
            fields=dict(song=job['song'],token=job['token'],duration=446,index=index,**detail_measures())
            if index==2: fields['release']=True
            result=service.passage(fields)
        self.assertEqual(result.status,'paused')
        self.assertEqual(db.one("SELECT detail_passage,detail_complete,token FROM acoustic_tracks WHERE song='marsch'")[:],(3,0,None))
        self.assertEqual(repo.mix_track('marsch').has_passages,1)
        self.assertEqual(service.next(None,'marsch').job.passage,3)

    def test_passages_are_individual_and_resumable(self):
        db = Database(":memory:", MIGRATIONS)
        self.addCleanup(db.close)
        repo = AcousticRepository(db)
        service = AcousticAnalysis(repo, Mock(), Mock())
        repo.discover(0, [("song", 0, 35, "", "")], finished=True)
        first = repo.claim(1)
        self.assertEqual(service.passage(detailed_fields(first)).status, "more")
        self.assertEqual(service.passage(detailed_fields(first)).status, "expired")
        resumed = repo.claim(10**10)
        self.assertEqual(resumed.passage, 1)
        self.assertEqual(service.passage(detailed_fields(resumed, 1, .75)).status, "saved")
        rows = db.query("SELECT position,seconds,embedding,tags,envelope FROM acoustic_passages ORDER BY position")
        self.assertEqual([(r[0],r[1]) for r in rows], [(0,5),(30,5)])
        self.assertEqual([struct.unpack('<200f', r[2])[0] for r in rows], [.25,.75])
        self.assertEqual([struct.unpack('<50f', r[3])[0] for r in rows], [.25,.75])
        self.assertEqual(len(rows[0][4]), 1000)
        self.assertEqual(service.progress().detailed, 1)
        self.assertEqual(service.next(None).status, "complete")

    def test_invalid_details_do_not_advance_checkpoint(self):
        db = Database(":memory:", MIGRATIONS)
        self.addCleanup(db.close)
        repo = AcousticRepository(db)
        service = AcousticAnalysis(repo, Mock(), Mock())
        repo.discover(0, [("song", 0, 35, "", "")], finished=True)
        job = repo.claim(1)
        fields = detailed_fields(job)
        fields['tags'] = [float('nan')]*50
        with self.assertRaises(ValueError):
            service.passage(fields)
        self.assertEqual(service.passage(detailed_fields(job)).status, "more")

    def test_migration_preserves_existing_profiles_and_partial_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            path = directory+"/db"
            db = Database(path, MIGRATIONS[:39])
            db.execute("INSERT INTO acoustic_tracks(song,listed,complete,vector,construction,passage,duration) VALUES ('old',1,1,X'FF','[1]',4,60)")
            db.execute("INSERT INTO acoustic_tracks(song,listed,passage,accumulated,duration) VALUES ('partial',1,2,X'01',60)")
            db.execute("INSERT INTO acoustic_legacy VALUES ('old',X'EE',NULL,4,1)")
            db.execute("INSERT INTO acoustic_device_rate VALUES (1,'device',1,4)")
            db.execute("UPDATE acoustic_scan SET cursor=-1")
            db.close()
            db = Database(path, MIGRATIONS)
            self.addCleanup(db.close)
            repo = AcousticRepository(db)
            service = AcousticAnalysis(repo, Mock(), Mock())
            self.assertEqual(repo.vector('old'), b'\xff')
            self.assertEqual(db.one("SELECT construction FROM acoustic_tracks WHERE song='old'")[0], '[1]')
            self.assertEqual(db.one("SELECT passage,accumulated FROM acoustic_tracks WHERE song='partial'")[:], (2,b'\x01'))
            self.assertEqual(db.one("SELECT vector FROM acoustic_legacy WHERE song='old'")[0], b'\xee')
            self.assertEqual(db.one("SELECT passages FROM acoustic_device_rate")[0], 4)
            progress = service.progress()
            self.assertEqual((progress.analysed,progress.done,progress.detailed,progress.remaining), (1,1,0,2))
            job = repo.claim(1)
            self.assertEqual((job.song,job.passage), ('partial',0))
            job = repo.claim(1)
            self.assertEqual((job.song,job.passage), ('old',0))
            self.assertFalse(db.query('PRAGMA foreign_key_check'))


class SilentSourceTest(unittest.TestCase):
    def test_preview_reads_only_the_reserved_five_second_passage(self):
        from unittest.mock import patch
        from pimedia.webapp.acoustic.source import AcousticSource
        from pimedia.webapp.errors import Forbidden
        repo=Mock()
        repo.leased.return_value=True
        repo.checkpoint.return_value=Checkpoint(446,None,None)
        user=Mock()
        user.can.return_value=True
        source=AcousticSource(repo,Mock(),Mock(),'')
        source.local_path=Mock(return_value='marsch.mp3')
        with patch('pimedia.webapp.acoustic.source.decode_pcm',return_value=b'\x00\x10'*80000) as decode:
            self.assertEqual(len(source.sample(user,'marsch','token',1)),160000)
            decode.assert_called_once_with('marsch.mp3',15,5,16000)
            repo.checkpoint.return_value=None
            with self.assertRaises(Forbidden):source.sample(user,'marsch','token',2)

    def test_reserved_audio_uses_download_or_authorized_local_path(self):
        from pathlib import Path
        from pimedia.webapp.acoustic.source import AcousticSource
        from pimedia.webapp.entities import User
        from pimedia.webapp.errors import Forbidden
        from pimedia.webapp.subsonic import SubsonicError
        db = Database(":memory:", MIGRATIONS)
        self.addCleanup(db.close)
        repo = AcousticRepository(db)
        repo.discover(0, [("song", 0, 5, "", "")], finished=True)
        job = repo.claim(10**10, 7)
        library = Mock()
        library.song_path.return_value = "song.mp3"
        server = Mock()
        server.open.return_value.status = 206
        server.open.return_value.headers = {"Content-Type":"audio/mpeg"}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"song.mp3"
            path.write_bytes(b"audio")
            source = AcousticSource(repo, library, server, directory)
            stream_only = User(7,"listener","salt","token",roles=frozenset(("stream",)))
            downloader = User(7,"listener","salt","token",roles=frozenset(("stream","download")))
            with self.assertRaises(Forbidden):
                source.open(User(8,"other","salt","token"),"song",job.token,"")
            local = source.open(stream_only,"song",job.token,"bytes=0-1")
            self.assertEqual(local.path, str(path.resolve()))
            server.open.assert_not_called()
            remote = source.open(downloader,"song",job.token,"bytes=0-1")
            self.assertEqual(server.open.call_args.args[1], "download")
            self.assertEqual(server.open.call_args.kwargs['headers'], {"Range":"bytes=0-1"})
            self.assertIs(remote.upstream, server.open.return_value)
            server.open.return_value.status = 200
            server.open.return_value.headers = {"Content-Type":"application/x-download"}
            self.assertIs(source.open(downloader,"song",job.token,"").upstream, server.open.return_value)
            self.assertEqual(source.open(downloader,"song",job.token,"bytes=0-1").path, str(path.resolve()))
            library.song_path.return_value = "../secret.mp3"
            with self.assertRaises(SubsonicError):
                source.open(stream_only,"song",job.token,"")


class StorageBudgetTest(unittest.TestCase):
    def test_low_disk_pauses_and_releases_work_without_losing_checkpoint(self):
        from pimedia.webapp.acoustic.capacity import StorageMonitor
        with tempfile.TemporaryDirectory() as directory:
            path = directory+"/db"
            db = Database(path, MIGRATIONS)
            self.addCleanup(db.close)
            repo = AcousticRepository(db)
            repo.discover(0, [("song",0,35,"","")], finished=True)
            usage = Mock(return_value=Mock(total=36*2**30, free=3*2**30))
            monitor = StorageMonitor(path, disk_usage=usage)
            service = AcousticAnalysis(repo, Mock(), Mock(), storage=monitor)
            self.assertTrue(service.progress().storage.paused)
            self.assertEqual(service.next(None).status,"storage_full")
            usage.return_value.free = 5*2**30
            job = service.next(None).job
            self.assertEqual(service.passage(detailed_fields(job)).status,"more")
            usage.return_value.free = 3*2**30
            self.assertEqual(service.passage(detailed_fields(job,1)).status,"storage_full")
            self.assertEqual(db.one("SELECT count(*) FROM acoustic_passages")[0],1)
            usage.return_value.free = 5*2**30
            resumed = service.next(None).job
            self.assertEqual(resumed.passage,1)
            self.assertEqual(service.passage(detailed_fields(resumed,1)).status,"saved")


class HistoricalPassageAuditTest(unittest.TestCase):
    def test_audit_keeps_generations_separate_and_skips_unanalysed_tracks(self):
        from pimedia.webapp.storage.acoustic import historical_passages
        db = Database(":memory:", MIGRATIONS)
        self.addCleanup(db.close)
        db.execute("INSERT INTO acoustic_tracks(song,listed,plays,passage,detail_passage) VALUES ('a',1,21,4,2),('b',1,3,0,0)")
        db.execute("INSERT INTO acoustic_legacy VALUES ('a',X'FF',NULL,7,1)")
        rows = historical_passages(db.connection(), "", 1)
        self.assertEqual([(r.song,r.inventory_plays,r.legacy_passages,r.prior_passages,r.detailed_passages) for r in rows],
                         [('a',21,7,4,2)])
        self.assertEqual(historical_passages(db.connection(), 'a', 1), [])
