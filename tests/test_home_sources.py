"""Sources de goûts sans visite dans Mix et sans accès direct aux fichiers audio."""
import unittest
from types import SimpleNamespace

from pimedia.webapp.personal_home.catalog import HomeCatalog
from pimedia.webapp.personal_home.entities import ListeningSignal, Seed
from pimedia.webapp.personal_home.sources import HomeSources
from pimedia.webapp.upload_entities import UploadOrigin
from pimedia.webapp.subsonic import SubsonicUnreachable


class HomeSourcesTest(unittest.TestCase):
    def setUp(self):
        self.user = SimpleNamespace(id=2)
        self.seed = Seed('song', 'Song', 'artist', 'Artist', 'album', 'Album', 'Hip Hop', '')
        self.history_rows = ()
        self.pages = [SimpleNamespace(songs=[], albums=[], artists=[], has_more=False)]
        self.upload_rows = ()
        self.calls = []
        history = SimpleNamespace(signals=lambda user: self.history_rows)
        self.catalog = SimpleNamespace(song=lambda user, identity: self.seed,
                                       current=lambda user: None, artist_seeds=lambda *args: (), album_seed=HomeCatalog.album_seed)
        self.library = SimpleNamespace(search=self.search)
        self.favorites = SimpleNamespace(page=lambda user, page: self.pages[page], folders=None)
        self.uploads = SimpleNamespace(library_key='library', history=SimpleNamespace(user_origins=self.origins))
        self.attribution = SimpleNamespace(matches=lambda user, identity, path: identity == 'right')
        self.sources = HomeSources(history, self.catalog, self.favorites, self.uploads, self.attribution, self.library)

    def origins(self, user_id, library_key, limit, offset=0):
        self.calls.append((user_id, library_key, offset))
        return self.upload_rows

    def search(self, user, title):
        return dict(albums=[dict(id='wrong', name='Album', artist='Wrong', genre='Rock'),
                            dict(id='right', name='Album', artist='Artist', genre='Hip Hop')])

    def test_confirmed_history_keeps_play_counts_and_does_not_consult_the_queue(self):
        self.history_rows = (ListeningSignal('song', 4),)
        self.catalog.current = lambda user: self.fail('history must precede the queue')
        result = self.sources.signals(self.user)
        self.assertEqual((result[0].basis, result[0].plays, result[0].seed), ('history', 4, self.seed))

    def test_all_favorite_pages_supply_styles_not_just_the_first_six_tracks(self):
        self.pages = [SimpleNamespace(songs=[dict(id='s1', genre='Hip Hop')], albums=[], artists=[], has_more=True),
                      SimpleNamespace(songs=[dict(id='s2', genre='Jazz')], albums=[], artists=[], has_more=False)]
        result = self.sources.signals(self.user)
        self.assertEqual([signal.seed.genre for signal in result], ['Hip Hop', 'Jazz'])
        self.assertTrue(all(signal.basis == 'favorites' for signal in result))

    def test_uploads_are_scoped_to_user_and_library_and_verified_by_subsonic_path(self):
        self.upload_rows = (UploadOrigin('Artist/Album', 'roberto', 100),)
        result = self.sources.signals(self.user)
        self.assertEqual([(signal.basis, signal.seed.album_id) for signal in result], [('uploads', 'right')])
        self.assertEqual(self.calls, [(2, 'library', 0)])

    def test_unavailable_favorites_do_not_hide_uploaded_albums(self):
        def down(*args):
            raise SubsonicUnreachable()
        self.favorites.page = down
        self.upload_rows = (UploadOrigin('Artist/Album', 'roberto', 100),)
        self.assertEqual(self.sources.signals(self.user)[0].basis, 'uploads')
