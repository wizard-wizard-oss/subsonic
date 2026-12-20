import math
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import Mock

from pimedia.webapp.acoustic.entities import MixTrack


def pulsing_envelope(seconds=12, bpm=120):
    return tuple(.1+.8*max(0.,math.cos(2*math.pi*bpm*i/3000))**8 for i in range(50*seconds))


class CueAnalysisTest(unittest.TestCase):
    def test_browser_preparation_sends_short_pcm_and_policy_without_estimating_tempo(self):
        import base64
        from pimedia.webapp.acoustic.cues import CueAnalyzer
        from pimedia.webapp.acoustic.service import AcousticAnalysis
        with tempfile.TemporaryDirectory() as directory:
            path=str(Path(directory)/'clip.wav')
            Path(path).touch()
            source=Mock()
            source.local_path.return_value=path
            repo=Mock()
            repo.mix_track.side_effect=lambda song:MixTrack(song,b'\xff','',song,100,None)
            from pimedia.webapp.acoustic.details import PassageDetails
            from tests.test_acoustic_details import detail_measures
            repo.cue_passages.side_effect=[[PassageDetails.from_fields(detail_measures(),90,5)],
                [PassageDetails.from_fields(detail_measures(),position,5) for position in (0,10,20)]]
            pcm=b'\x00\x10'*8000*12
            decode=Mock(return_value=pcm)
            legacy=Mock(side_effect=AssertionError('server beat estimation'))
            analyzer=CueAnalyzer(repo,source,decoder=legacy,pcm_decoder=decode)
            result=AcousticAnalysis(repo,Mock(),Mock(),cues=analyzer).refine_transition(Mock(),
                {'source':'a','target':'b','offset':20,'client':True}).to_api()
            self.assertEqual(result['status'],'ready')
            self.assertEqual(result['source']['position'],88)
            self.assertEqual(result['target']['position'],20)
            self.assertEqual(result['policy']['sampleRate'],8000)
            self.assertEqual(result['policy']['envelopeRate'],50)
            self.assertEqual(base64.b64decode(result['source']['pcm']),pcm)
            self.assertEqual(result['source']['signature'],[255])
            self.assertEqual([entry['position'] for entry in result['entries']],[0,10,20])
            self.assertEqual(result['reference']['position'],90)
            self.assertEqual([call.args[1:] for call in decode.call_args_list],[(88,12),(20,12)])
            legacy.assert_not_called()

    def test_extended_probe_is_bounded_and_covers_long_tracks(self):
        from pimedia.webapp.acoustic.cues import CueAnalyzer
        source=Mock()
        source.local_path.return_value='clip.wav'
        repo=Mock()
        repo.mix_track.side_effect=lambda song:MixTrack(song,b'\xff','',song,600 if song=='a' else 500,None)
        decode=Mock(return_value=b'\x00\x10'*8000*60)
        result=CueAnalyzer(repo,source,pcm_decoder=decode).prepare(Mock(),
            {'source':'a','target':'b','offset':90,'extended':True})
        self.assertEqual(result.status,'ready')
        self.assertEqual([call.args[1:] for call in decode.call_args_list],[(540,60),(60,60)])

    def test_existing_passage_positions_are_read_in_order_with_a_bounded_entry(self):
        from pimedia.storage.database import Database
        from pimedia.webapp.acoustic.details import PassageDetails
        from pimedia.webapp.schema import MIGRATIONS
        from pimedia.webapp.storage.acoustic import AcousticRepository
        from tests.test_acoustic_details import detail_measures
        db=Database(':memory:',MIGRATIONS)
        self.addCleanup(db.close)
        repo=AcousticRepository(db)
        repo.discover(0,[('track',0,300,'','')],finished=True)
        for position in (0,30,60,90,270):
            p=PassageDetails.from_fields(detail_measures(),position,5)
            db.execute('INSERT INTO acoustic_passages VALUES (?,?,?,?,?,?,?,?,?,?)',('track',p.position,p.seconds,
                p.embedding,p.tags,p.features,p.mel_mean,p.mel_variance,p.chroma,p.envelope))
        self.assertEqual([p.position for p in repo.cue_passages('track',60)],[0,30,60])
        self.assertEqual([p.position for p in repo.cue_passages('track')],[270])

    def test_refinement_uses_short_authorized_clips_and_later_entry(self):
        from pimedia.webapp.acoustic.cues import CueAnalyzer
        with tempfile.TemporaryDirectory() as directory:
            paths={song:Path(directory)/(song+'.wav') for song in ('a','b')}
            for path in paths.values():
                path.touch()
            source=Mock()
            source.local_path.side_effect=lambda user,song:str(paths[song])
            repository=Mock()
            repository.mix_track.side_effect=lambda song:MixTrack(song,b'\xff','techno',song,100,None)
            decoder=Mock(return_value=pulsing_envelope())
            analyzer=CueAnalyzer(repository,source,decoder=decoder)
            result=analyzer.refine(Mock(),{'source':'a','target':'b','offset':20}).to_api()['transition']
            self.assertTrue(result['aligned'])
            self.assertGreaterEqual(result['offset'],20)
            self.assertGreaterEqual(result['start'],94)
            self.assertEqual(len(decoder.call_args_list),2)
            self.assertTrue(all(call.args[2]<=12 for call in decoder.call_args_list))
            second=analyzer.refine(Mock(),{'source':'a','target':'b','offset':20}).to_api()
            self.assertEqual(second['transition'],result)
            self.assertEqual(decoder.call_count,2)

    def test_non_streaming_user_cannot_analyse_a_file(self):
        from pimedia.webapp.acoustic.source import AcousticSource
        from pimedia.webapp.errors import Forbidden
        source=AcousticSource(Mock(),Mock(),Mock(),'')
        user=Mock()
        user.can.return_value=False
        with self.assertRaises(Forbidden):
            source.local_path(user,'a')
        source.library.song_path.assert_not_called()

    def test_decoder_extracts_pulsation_from_a_real_short_wav(self):
        from pimedia.webapp.acoustic.cues import decode_envelope
        from pimedia.webapp.acoustic.maths import AcousticMath
        import shutil
        import struct
        if not shutil.which('ffmpeg'):
            self.skipTest('ffmpeg required for this decoder integration test')
        with tempfile.TemporaryDirectory() as directory:
            path=str(Path(directory)/'pulse.wav')
            rate=8000
            with wave.open(path,'wb') as audio:
                audio.setparams((1,2,rate,0,'NONE','not compressed'))
                audio.writeframes(b''.join(struct.pack('<h',int(20000*math.sin(2*math.pi*400*i/rate)*
                    (.1+.8*max(0.,math.cos(2*math.pi*2*i/rate))**8))) for i in range(12*rate)))
            envelope=decode_envelope(path,0,10)
            self.assertEqual(len(envelope),500)
            pulse=AcousticMath.pulse(envelope,50,75,175,.4)
            self.assertIsNotNone(pulse)
            self.assertAlmostEqual(pulse.bpm,120,delta=2)
