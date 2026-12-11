"""Un titre par album : Deezer, compteurs Subsonic puis hasard."""
import random
import unittest
from unittest.mock import Mock
from pimedia.shared.providers.deezer import DeezerTrack
from pimedia.shared.providers.metadata import ProviderUnavailable
from pimedia.webapp.album_votes.playback import VoteAlbumPlayback
from pimedia.webapp.library.catalog import song_row

class VoteAlbumPlaybackTest(unittest.TestCase):
    def make(self):
        songs=[dict(id='first',title='Premier',artist='Artiste',plays=999),
               dict(id='hit',title='Été !',artist='Artiste',plays=2)]
        library=Mock();library.album.return_value=dict(name='Album',artist='Artiste',songs=songs,coverId='cover')
        deezer=Mock()
        deezer.album_tracks.return_value=(DeezerTrack('Ete','ARTISTE',rank=90),DeezerTrack('Premier','Artiste',rank=10))
        return VoteAlbumPlayback(library,deezer,random.Random(3)),library,deezer

    def test_deezer_rank_overrides_subsonic_without_one_call_per_track(self):
        playback,_,deezer=self.make()
        result=playback.select(None,'album').to_api()
        self.assertEqual((result['song']['id'],result['selection']),('hit','deezer'))
        self.assertEqual(result['song']['coverId'],'cover')
        deezer.album_tracks.assert_called_once_with('Artiste','Album')
        deezer.track.assert_not_called()

    def test_missing_or_unavailable_deezer_uses_subsonic_counts(self):
        for unavailable in (False,True):
            playback,_,deezer=self.make()
            deezer.album_tracks.return_value=()
            if unavailable:deezer.album_tracks.side_effect=ProviderUnavailable('deezer.unavailable')
            result=playback.select(None,'album').to_api()
            self.assertEqual((result['song']['id'],result['selection']),('first','subsonic'))

    def test_wrong_artist_and_zero_ranks_do_not_match(self):
        playback,_,deezer=self.make()
        deezer.album_tracks.return_value=(DeezerTrack('Été','Homonyme',rank=999),DeezerTrack('Premier','Artiste',rank=0))
        self.assertEqual(playback.select(None,'album').selection,'subsonic')

    def test_no_positive_count_still_represents_the_album(self):
        playback,library,deezer=self.make();deezer.album_tracks.return_value=()
        for song in library.album.return_value['songs']:song['plays']=0
        result=playback.select(None,'album')
        self.assertEqual(result.selection,'random')
        self.assertIn(result.song['id'],('first','hit'))

    def test_song_projection_preserves_subsonic_counts(self):
        self.assertEqual(song_row({'id':'s','playCount':'17'})['plays'],17)
        self.assertEqual(song_row({'id':'s'})['plays'],0)
