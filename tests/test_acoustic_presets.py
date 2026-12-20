import math
import unittest
from unittest.mock import Mock

from pimedia.storage.database import Database
from pimedia.webapp.acoustic.details import PassageDetails
from pimedia.webapp.acoustic.service import AcousticAnalysis
from pimedia.webapp.schema import MIGRATIONS
from pimedia.webapp.storage.acoustic import AcousticRepository
from tests.test_acoustic_details import detail_measures


def measures(bpm, energy=.5, bass=1.):
    fields = detail_measures()
    fields['vector'] = [1., .2] + [0.] * 198
    fields['features'] = [energy, .9, .3]
    fields['melMean'] = [bass] * 24 + [.1] * 72
    fields['envelope'] = [.1 + .8 * max(0., math.cos(2 * math.pi * bpm * i / 3000)) ** 8
                          for i in range(250)]
    return fields


class PresetMixTest(unittest.TestCase):
    def setUp(self):
        self.db = Database(':memory:', MIGRATIONS)
        self.addCleanup(self.db.close)
        self.repo = AcousticRepository(self.db)
        library = Mock()
        library.song.side_effect = lambda user, key: {'id': key, 'duration': 35}
        self.service = AcousticAnalysis(self.repo, library, Mock())

    def fill(self, tracks):
        self.repo.discover(0, [(key, 0, 35, key, genre) for key, genre, _, _ in tracks], finished=True)
        for key, _, bpm, vector in tracks:
            self.db.execute('UPDATE acoustic_tracks SET vector=?,complete=1 WHERE song=?', (bytes(vector), key))
            if bpm is None:
                continue
            for position in (0, 30):
                tempo, energy = bpm if isinstance(bpm, tuple) else (bpm, .5)
                detail = PassageDetails.from_fields(measures(tempo, energy), position, 5)
                self.db.execute('INSERT INTO acoustic_passages VALUES (?,?,?,?,?,?,?,?,?,?)',
                                (key, position, 5, detail.embedding, detail.tags, detail.features,
                                 detail.mel_mean, detail.mel_variance, detail.chroma, detail.envelope))
            self.db.execute('UPDATE acoustic_tracks SET detail_complete=1 WHERE song=?', (key,))

    def test_options_offer_only_server_defined_presets(self):
        self.assertEqual(self.service.mix_configuration().to_api().get('presets'),
                         ['transgenre', 'progressive_tempo', 'ascending_energy'])
        with self.assertRaises(ValueError):
            self.service.mix(None, {'song': 'seed', 'preset': 'custom'})

    def test_transgenre_favors_cross_family_repetitive_sounding_tracks(self):
        self.fill([('seed', 'techno', 120, [255, 0]), ('same', 'techno', 120, [255, 0]),
                   ('bridge', 'house', 120, [250, 10]),
                   ('stoner', 'stoner rock', 120, [248, 20]), ('distant', 'jazz', 120, [0, 255]),
                   ('legacy', 'rock', None, [240, 40])])
        mix = self.service.mix(None, {'song': 'seed', 'preset': 'transgenre'})
        self.assertEqual([song['id'] for song in mix.songs], ['seed', 'bridge', 'stoner', 'legacy'])
        self.assertTrue(mix.partial)

    def test_techno_orders_measured_tempo_and_returns_transition_plan(self):
        self.fill([('seed', 'techno', 110, [255, 0]), ('fast', 'techno', 120, [250, 10]),
                   ('medium', 'techno', 114, [240, 30]), ('slow', 'techno', 95, [255, 0]),
                   ('rock', 'rock', 115, [0, 255]), ('legacy', 'techno', None, [255, 0])])
        mix = self.service.mix(None, {'song': 'seed', 'preset': 'progressive_tempo'}).to_api()
        self.assertEqual([song['id'] for song in mix['songs']], ['seed', 'medium', 'fast'])
        self.assertTrue(mix['partial'])
        self.assertEqual([(t['source'], t['target']) for t in mix['transitions']], [('seed', 'medium'), ('medium', 'fast')])
        self.assertTrue(all(0 < t['seconds'] <= 5 for t in mix['transitions']))
        self.assertTrue(all(t['aligned'] for t in mix['transitions']))

    def test_strong_incompatible_pulsations_use_a_short_soft_fade(self):
        self.fill([('seed', 'techno', 100, [255, 0]), ('fast', 'techno', 140, [250, 10])])
        mix = self.service.mix(None, {'song': 'seed', 'preset': 'progressive_tempo'}).to_api()
        self.assertGreater(mix['transitions'][0]['seconds'],0)
        self.assertEqual(mix['transitions'][0]['style'],'soft')
        self.assertFalse(mix['transitions'][0]['aligned'])

    def test_pulsation_uses_a_real_envelope_and_rejects_flat_signal(self):
        from pimedia.webapp.acoustic.maths import AcousticMath
        beat = AcousticMath.pulse(measures(120)['envelope'], 50, 90, 160, .4)
        self.assertAlmostEqual(beat.bpm, 120, delta=2)
        self.assertIsNone(AcousticMath.pulse([.1] * 250, 50, 90, 160, .4))

    def test_style_parameters_are_internal_and_inherit_the_profile(self):
        from pimedia.webapp.acoustic.presets import PRESETS, parameters_for, style_parameters
        electronic = style_parameters(PRESETS['progressive_tempo'],'electronic')
        self.assertGreater(electronic.periodicity_weight, PRESETS['progressive_tempo'].periodicity_weight)
        self.assertEqual(electronic.minimum_similarity, PRESETS['progressive_tempo'].minimum_similarity)
        self.assertEqual(parameters_for('progressive_tempo', 'techno'), PRESETS['progressive_tempo'])
        self.assertEqual(parameters_for('progressive_tempo', 'folk'), PRESETS['progressive_tempo'])

    def test_base_distances_and_trajectories(self):
        from pimedia.webapp.acoustic.maths import AcousticMath
        middle = AcousticMath.slerp((1, 0), (0, 1), .5)
        self.assertAlmostEqual(middle[0], middle[1])
        self.assertAlmostEqual(math.hypot(*middle), 1)
        self.assertEqual(AcousticMath.wasserstein((1, 0, 0), (0, 0, 1)), 1)
        self.assertAlmostEqual(AcousticMath.jensen_shannon((1, 0), (0, 1)), 1)
        self.assertEqual(AcousticMath.spectral_entropy((1, 0)), 0)
        self.assertAlmostEqual(AcousticMath.spectral_entropy((1, 1)), 1)
        self.assertEqual(AcousticMath.spectral_flux(((1, 0), (0, 1))), 1)
        self.assertAlmostEqual(AcousticMath.sequence_distance((0, .5, 1), (0, 0, .5, 1)), 0)
        self.assertEqual(AcousticMath.percussivity([.1]*250, 3), 0)
        self.assertGreater(AcousticMath.percussivity(measures(120)['envelope'], 3), .4)

    def test_energy_progression_uses_sound_instead_of_genre_metadata(self):
        self.fill([('seed', 'funk', (110,.3), [255, 0]), ('high', 'soul', (110,.9), [250, 10]),
                   ('middle', 'funk', (110,.6), [240, 30]), ('low', 'funk', (110,.1), [255, 0]),
                   ('close', 'rock', (110,.8), [255, 0]), ('distant', 'funk', (110,.85), [0, 255])])
        mix = self.service.mix(None, {'song': 'seed', 'preset': 'ascending_energy'})
        self.assertEqual([song['id'] for song in mix.songs], ['seed', 'middle', 'close', 'high'])

    def test_progression_rejects_acoustically_different_families_even_with_same_id3_genre(self):
        from pimedia.webapp.acoustic.details import TAG_LABELS
        self.fill([('seed','techno',(120,.3),[255,0]),('close','',(120,.8),[250,10]),
                   ('wrong','techno',(120,.9),[255,0])])
        for key,label,energy in [('seed','electronic',.3),('close','electronic',.8),('wrong','rock',.9)]:
            fields=measures(120,energy)
            fields['tags']=[.05]*len(TAG_LABELS)
            fields['tags'][TAG_LABELS.index(label)]=.9
            detail=PassageDetails.from_fields(fields,0,5)
            self.db.execute('UPDATE acoustic_passages SET tags=? WHERE song=?',(detail.tags,key))
        mix=self.service.mix(None,{'song':'seed','preset':'ascending_energy'})
        self.assertEqual([song['id'] for song in mix.songs],['seed','close'])

    def test_progression_rejects_abrupt_vocal_change(self):
        from pimedia.webapp.acoustic.details import TAG_LABELS
        self.fill([('seed','techno',(120,.3),[255,0]),('close','techno',(120,.8),[250,10]),
                   ('singer','techno',(120,.9),[255,0])])
        fields=measures(120,.9)
        fields['tags'][TAG_LABELS.index('male vocalists')]=.98
        detail=PassageDetails.from_fields(fields,0,5)
        self.db.execute('UPDATE acoustic_passages SET tags=? WHERE song=?',(detail.tags,'singer'))
        mix=self.service.mix(None,{'song':'seed','preset':'ascending_energy'})
        self.assertEqual([song['id'] for song in mix.songs],['seed','close'])

    def test_reference_can_guide_without_being_played(self):
        self.fill([('seed', 'techno', 110, [255, 0]), ('fast', 'techno', 120, [250, 10]),
                   ('medium', 'techno', 114, [240, 30])])
        mix = self.service.mix(None, {'song': 'seed', 'preset': 'progressive_tempo',
                                     'includeReference': False}).to_api()
        self.assertEqual([song['id'] for song in mix['songs']], ['medium', 'fast'])
        self.assertEqual([(t['source'],t['target']) for t in mix['transitions']], [('medium', 'fast')])

    def test_progressive_profiles_do_not_repeat_artists(self):
        self.fill([('seed','techno',(110,.3),[255,0]),('first','techno',(112,.4),[253,8]),
                   ('repeat','techno',(114,.5),[250,10]),('other','techno',(120,.8),[247,12])])
        self.db.execute("UPDATE acoustic_tracks SET artist_key='trentemoller' WHERE song IN ('first','repeat')")
        for preset in ('progressive_tempo','ascending_energy'):
            with self.subTest(preset=preset):
                mix=self.service.mix(None,{'song':'seed','preset':preset})
                ids=[song['id'] for song in mix.songs]
                self.assertEqual(len({'first','repeat'} & set(ids)),1)
                self.assertIn('other',ids)

    def test_progressive_shortlist_prioritizes_tracks_with_measured_passages(self):
        from dataclasses import replace
        from pimedia.webapp.acoustic.presets import PresetMixer, PRESETS
        self.fill([('seed','techno',110,[255,0]),('legacy-a','techno',None,[255,0]),
                   ('legacy-b','techno',None,[255,0]),('measured','techno',120,[242,30])])
        seed=self.repo.mix_track('seed')
        profile,*candidates=PresetMixer(self.repo,None).profiles(
            seed,replace(PRESETS['progressive_tempo'],shortlist=2))
        self.assertIn('measured',[candidate.track.song for candidate in candidates])

    def test_transgenre_shortlist_preserves_a_bridge_to_a_different_family(self):
        from dataclasses import replace
        from pimedia.webapp.acoustic.presets import PresetMixer, PRESETS
        self.fill([('seed','techno',110,[255,0]),('house','house',110,[255,0]),
                   ('trance','trance',110,[255,1]),('rock','rock',110,[242,30])])
        seed=self.repo.mix_track('seed')
        profile,*candidates=PresetMixer(self.repo,None).profiles(
            seed,replace(PRESETS['transgenre'],shortlist=2))
        self.assertIn('rock',[candidate.track.song for candidate in candidates])

    def test_transgenre_avoids_a_greedy_dead_end(self):
        self.fill([('seed','techno',120,[255,0]),('dead','house',120,[255,0]),
                   ('bridge','trance',120,[250,20]),('arrive','rock',120,[248,25])])
        self.db.execute("UPDATE acoustic_tracks SET construction='[1]'")
        for key, start, end in [('seed',[1.,0.],[1.,0.]),('dead',[1.,0.],[0.,1.]),
                                ('bridge',[1.,.25],[1.,.25]),('arrive',[1.,.25],[1.,.25])]:
            for position,vector in [(0,start),(30,end)]:
                fields=measures(120); fields['vector']=vector+[0.]*198
                passage=PassageDetails.from_fields(fields,position,5)
                self.db.execute('UPDATE acoustic_passages SET embedding=? WHERE song=? AND position=?',
                                (passage.embedding,key,position))
        mix=self.service.mix(None,{'song':'seed','preset':'transgenre'})
        self.assertEqual([song['id'] for song in mix.songs],['seed','bridge','arrive'])

    def test_energy_mix_includes_fades_and_can_start_at_a_later_measured_passage(self):
        self.fill([('seed','techno',(120,.3),[255,0]),('more','techno',(120,.9),[250,10])])
        self.db.execute("UPDATE acoustic_tracks SET duration=100")
        self.db.execute("UPDATE acoustic_passages SET position=95 WHERE position=30")
        first=measures(120,.2);first['envelope']=[.1]*250;first['features']=[.2,0.,0.]
        for position,fields in [(0,first),(20,measures(120,.9))]:
            detail=PassageDetails.from_fields(fields,position,5)
            self.db.execute('INSERT OR REPLACE INTO acoustic_passages VALUES (?,?,?,?,?,?,?,?,?,?)',
                            ('more',position,5,detail.embedding,detail.tags,detail.features,
                             detail.mel_mean,detail.mel_variance,detail.chroma,detail.envelope))
        mix=self.service.mix(None,{'song':'seed','preset':'ascending_energy'}).to_api()
        self.assertEqual([song['id'] for song in mix['songs']],['seed','more'])
        self.assertTrue(mix['transitions'][0]['aligned'])
        self.assertGreaterEqual(mix['transitions'][0]['offset'],20)

    def test_intensity_considers_rhythmic_attacks_in_addition_to_loudness(self):
        from pimedia.webapp.acoustic.maths import AcousticMath
        weights=(.55,.25,.12,.08)
        self.assertGreater(AcousticMath.intensity(.5,.8,.7,.5,weights),
                           AcousticMath.intensity(.6,.05,.2,.3,weights))

    def test_tempo_consensus_uses_the_majority_of_local_measures(self):
        from types import SimpleNamespace
        from pimedia.webapp.acoustic.maths import Pulse
        from pimedia.webapp.acoustic.mix_profiles import TrackSound
        passages=lambda *bpms:[SimpleNamespace(pulse=Pulse(60/bpm,0,.8)) for bpm in bpms]
        self.assertAlmostEqual(TrackSound.tempo_of(passages(120,121,90),.08),120.5)
        self.assertAlmostEqual(TrackSound.tempo_of(passages(160,80,161),.08),160,delta=1)
        self.assertIsNone(TrackSound.tempo_of(passages(100,135),.08))

    def test_reference_without_genre_can_still_generate_an_acoustic_mix(self):
        self.fill([('seed','',(110,.3),[255,0]),('rock','rock',(110,.9),[250,10]),
                   ('techno','techno',(115,.8),[247,12])])
        for preset in ('transgenre','ascending_energy'):
            with self.subTest(preset=preset):
                result=self.service.mix(None,{'song':'seed','preset':preset})
                self.assertGreater(len(result.songs),1)
                if preset=='transgenre':
                    self.assertTrue(result.partial)

    def test_energy_progression_preserves_dark_spectral_colour(self):
        self.fill([('seed','techno',(120,.3),[255,0]),('dark','techno',(120,.7),[250,10]),
                   ('bright','techno',(120,.95),[250,10])])
        bright=measures(120,.95)
        bright['melMean']=[.5]*24+[.6]*72
        detail=PassageDetails.from_fields(bright,0,5)
        self.db.execute("UPDATE acoustic_passages SET mel_mean=? WHERE song='bright'",(detail.mel_mean,))
        result=self.service.mix(None,{'song':'seed','preset':'ascending_energy'})
        self.assertEqual([song['id'] for song in result.songs],['seed','dark'])

    def test_partial_passage_far_from_the_outro_uses_global_texture(self):
        from types import SimpleNamespace
        from pimedia.webapp.acoustic.selection import transition_distance
        source=SimpleNamespace(track=SimpleNamespace(duration=100,vector=(1,0)),
                               outro=SimpleNamespace(position=0,seconds=5,vector=(0,1),mel=(0,1)))
        target=SimpleNamespace(track=SimpleNamespace(vector=(1,0)),
                               intro=SimpleNamespace(position=0,seconds=5,vector=(1,0),mel=(1,0)))
        self.assertEqual(transition_distance(source,target),0)

    def test_progressive_mix_can_extend_to_two_hours_when_there_are_enough_titles(self):
        tracks=[('seed','techno',(120,.2),[255,0])]
        tracks.extend((f's{i}','techno',(120,.22+.02*i),[255,0]) for i in range(1,31))
        self.fill(tracks)
        self.db.execute("UPDATE acoustic_tracks SET duration=300")
        self.service.library.song.side_effect=lambda user,key:{'id':key,'duration':300}
        result=self.service.mix(None,{'song':'seed','preset':'ascending_energy'})
        duration=sum(song['duration'] for song in result.songs)
        self.assertGreaterEqual(duration,5400)
        self.assertLessEqual(duration,7200)
        self.assertGreaterEqual(int(result.songs[-1]['id'][1:]),25)

    def test_progressive_duration_is_bounded_by_current_library_metadata(self):
        tracks=[('seed','techno',(120,.2),[255,0])]
        tracks.extend((f's{i}','techno',(120,.22+.02*i),[255,0]) for i in range(1,31))
        self.fill(tracks)
        self.db.execute('UPDATE acoustic_tracks SET duration=180')
        self.service.library.song.side_effect=lambda user,key:{'id':key,'duration':360}
        result=self.service.mix(None,{'song':'seed','preset':'ascending_energy'})
        self.assertLessEqual(sum(song['duration'] for song in result.songs),7200)
        self.assertGreaterEqual(sum(song['duration'] for song in result.songs),4500)

    def test_almost_flat_intensity_is_not_presented_as_a_progression(self):
        from pimedia.webapp.mixes import MixError
        self.fill([('seed','techno',(120,.5),[255,0]),('near','techno',(120,.53),[255,0])])
        with self.assertRaisesRegex(MixError,'acoustic.mix_progression_limited'):
            self.service.mix(None,{'song':'seed','preset':'ascending_energy'})

    def test_signature_reserve_can_extend_a_short_mix_after_real_analysis(self):
        self.fill([('seed','techno',(120,.3),[255,0]),('reserve','unknown',None,[250,10])])
        result=self.service.mix(None,{'song':'seed','preset':'ascending_energy'}).to_api()
        self.assertEqual([song['id'] for song in result['songs']],['seed'])
        self.assertEqual(result['reserve'],['reserve'])
        self.assertEqual(result['enrichment'],[])
        for position in (0,30):
            detail=PassageDetails.from_fields(measures(120,.8),position,5)
            self.db.execute('INSERT INTO acoustic_passages VALUES (?,?,?,?,?,?,?,?,?,?)',
                            ('reserve',position,5,detail.embedding,detail.tags,detail.features,detail.mel_mean,
                             detail.mel_variance,detail.chroma,detail.envelope))
        self.db.execute("UPDATE acoustic_tracks SET detail_passage=2 WHERE song='reserve'")
        extended=self.service.mix(None,{'song':'seed','preset':'ascending_energy',
            'continuation':{'candidate':'reserve','existing':['seed'],'seconds':35}}).to_api()
        self.assertEqual([song['id'] for song in extended['songs']],['reserve'])
        self.assertEqual(extended['transitions'][0]['source'],'seed')
        self.assertEqual(extended['insertAt'],1)

    def test_new_measurement_fits_between_unplayed_tracks_without_reversing_progression(self):
        self.fill([('seed','techno',(120,.3),[255,0]),('next','techno',(120,.5),[250,10]),
                   ('middle','techno',(120,.7),[252,8]),('end','techno',(120,.9),[250,10])])
        result=self.service.mix(None,{'song':'seed','preset':'ascending_energy',
            'continuation':{'candidate':'middle','existing':['seed','next','end'],'seconds':105,'protected':1}}).to_api()
        self.assertEqual(result['insertAt'],2)
        self.assertEqual([(t['source'],t['target']) for t in result['transitions']],[('next','middle'),('middle','end')])

    def test_same_mood_prefers_rhythmic_similarity_and_distinct_artists(self):
        import json
        self.fill([('seed','techno',120,[255,0]),('a_match','techno',120,[255,0]),
                   ('z_wrong','techno',140,[255,0]),('other','techno',120,[255,0])])
        self.db.execute("UPDATE acoustic_tracks SET artist_key='artist' WHERE song IN ('a_match','z_wrong')")
        near=[1,0,0,.1,.9,.4,.05,.1]
        far=[1,0,0,.1,.2,.9,.3,.1]
        for key in ('seed','a_match','other','z_wrong'):
            self.db.execute("UPDATE acoustic_tracks SET construction=? WHERE song=?",
                            (json.dumps(far if key=='z_wrong' else near),key))
        result=self.service.mix(None,{'song':'seed'})
        self.assertEqual({song['id'] for song in result.songs},{'a_match','other'})

    def test_unavailable_strongest_title_does_not_leave_a_flat_mix(self):
        from pimedia.webapp.mixes import MixError
        from pimedia.webapp.subsonic import SubsonicError
        self.fill([('seed','techno',(120,.3),[255,0]),('slight','techno',(120,.33),[255,0]),
                   ('strong','techno',(120,.9),[255,0])])
        def song(user,key):
            if key=='strong':
                raise SubsonicError(70)
            return {'id':key,'duration':35}
        self.service.library.song.side_effect=song
        with self.assertRaisesRegex(MixError,'acoustic.mix_progression_limited'):
            self.service.mix(None,{'song':'seed','preset':'ascending_energy'})
