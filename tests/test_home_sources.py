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


class CachedHomeSourcesTest(unittest.TestCase):
    """Les signaux sont gardés par compte : l'accueil et les compilations ne relisent pas tout Subsonic."""

    def setUp(self):
        from pimedia.webapp.library.cache import RefreshingCache
        self.reads = 0
        empty = SimpleNamespace(songs=[], albums=[], artists=[], has_more=False)

        def page(user, index):
            self.reads += 1
            return empty
        self.history_rows = ()
        history = SimpleNamespace(signals=lambda user: self.history_rows)
        catalog = SimpleNamespace(current=lambda user: None, song=lambda user, identity: Seed(
            identity, 'Song', 'artist', 'Artist', 'album-' + identity, 'Album', 'Rock', ''))
        favorites = SimpleNamespace(page=page, folders=None)
        uploads = SimpleNamespace(library_key='library', history=SimpleNamespace(user_origins=lambda *args: ()))
        self.sources = HomeSources(history, catalog, favorites, uploads, None, None,
                                   cache=RefreshingCache(600, 86400, background=lambda task: None))

    def test_signals_are_reused_per_account_until_forgotten(self):
        user, other = SimpleNamespace(id=2), SimpleNamespace(id=3)
        self.sources.signals(user)
        self.sources.signals(user)
        self.assertEqual(self.reads, 1)
        self.sources.signals(other)
        self.assertEqual(self.reads, 2)
        self.sources.forget(user)
        self.sources.signals(user)
        self.assertEqual(self.reads, 3)

    def test_history_favorites_and_uploads_are_read_at_the_same_time(self):
        import threading
        meeting = threading.Barrier(3, timeout=2)

        def met(value):
            meeting.wait()                 # échoue si une source attend la fin d'une autre
            return value
        empty = SimpleNamespace(songs=[], albums=[], artists=[], has_more=False)
        self.sources.history = SimpleNamespace(signals=lambda user: met(()))
        self.sources.favorites.page = lambda user, index: met(empty)
        self.sources.uploads.history.user_origins = lambda *args, **kwargs: met(())
        self.assertEqual(self.sources.signals(SimpleNamespace(id=4)), ())

    def test_a_new_listen_is_used_at_once_while_favorites_stay_kept(self):
        user = SimpleNamespace(id=2)
        self.assertEqual(self.sources.signals(user), ())
        self.history_rows = (ListeningSignal('new', 1),)
        self.assertEqual([signal.seed.id for signal in self.sources.signals(user)], ['new'])
        self.assertEqual(self.reads, 1)
