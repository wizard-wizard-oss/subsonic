"""Albums proches Last.fm/Subsonic et familles plus larges que le genre exact."""
import unittest
from types import SimpleNamespace

from pimedia.webapp.personal_home.catalog import HomeCatalog
from pimedia.webapp.personal_home.entities import Album, PAGE_SIZE, Seed, SUGGESTION_PAGES
from pimedia.webapp.artist_similarities.entities import RelatedLibraryArtist, SimilarArtistsPage


class HomeCatalogSelectionsTest(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.user = SimpleNamespace(id=1, username='alice', subsonic_salt='s', subsonic_token='t')
        self.seed = Seed('song', 'Song', 'source', 'Source', 'start', 'Starting album', 'Black Metal', '')
        self.library = SimpleNamespace(subsonic=SimpleNamespace(call=self.call), similar_artists=lambda *args: SimilarArtistsPage(),
                                       genres=lambda user: [], albums=self.albums)
        self.catalog = HomeCatalog(self.library, None)

    def call(self, credentials, endpoint, params=()):
        self.calls.append((credentials.username, endpoint, params))
        identity = dict(params)['id']
        return dict(artist=dict(album=[dict(id=identity + '-one', name='First', artist=identity),
                                       dict(id=identity + '-two', name='Second', artist=identity)]))

    def albums(self, user, kind, genre, page):
        self.calls.append((genre, page))
        return dict(albums=[], hasMore=False)

    def test_pages_say_when_subsonic_failed_and_not_when_there_is_simply_nothing(self):
        from pimedia.webapp.subsonic import SubsonicUnreachable

        def down(*args):
            raise SubsonicUnreachable("busy")
        self.assertTrue(self.catalog.related(self.user, self.seed).complete, "rien de proche n'est pas un échec")
        self.assertTrue(self.catalog.family_albums(self.user, 'metal').complete)
        self.library.similar_artists = down
        self.assertFalse(self.catalog.related(self.user, self.seed).complete)
        self.library.similar_artists = lambda *args: SimilarArtistsPage()
        self.library.albums = down
        self.catalog.cache.clear()                  # la page du style lue plus haut est gardée 60 s
        self.assertFalse(self.catalog.related(self.user, self.seed).complete)
        self.library.genres = down
        self.assertFalse(self.catalog.family_albums(self.user, 'metal').complete)

    def test_a_short_related_row_is_completed_by_other_styles_of_the_same_family(self):
        sizes = {'Soul and R&B': 3, 'Neo Soul': PAGE_SIZE, 'Hip-Hop': PAGE_SIZE}
        self.library.genres = lambda user: [dict(name=name, albums=size) for name, size in sizes.items()]
        self.library.albums = lambda user, kind, genre, page: dict(albums=[
            dict(id='%s-%d' % (genre, i), name='Album', artist='%s band %d' % (genre, i)) for i in range(sizes[genre])],
            hasMore=False)
        seed = Seed('song', 'Song', '', 'Meg Myles', 'comp', 'Northern Girls', 'Soul and R&B', '')
        result = self.catalog.related(self.user, seed).albums
        self.assertEqual([album.id for album in result[:3]], ['Soul and R&B-%d' % i for i in range(3)])
        self.assertGreaterEqual(len(result), PAGE_SIZE)
        self.assertTrue(all(album.id.startswith(('Soul and R&B', 'Neo Soul')) for album in result))
        self.assertEqual(len({album.artist for album in result}), len(result))

    def test_a_full_related_row_does_not_read_the_family(self):
        self.library.genres = lambda user: [dict(name='Black Metal', albums=40), dict(name='Doom Metal', albums=40)]
        def albums(user, kind, genre, page):
            self.calls.append((genre, page))
            return dict(albums=[dict(id=genre + str(i), name='Album', artist=genre + str(i)) for i in range(40)],
                        hasMore=False)
        self.library.albums = albums
        self.catalog.related(self.user, self.seed)
        self.assertEqual([call for call in self.calls if len(call) == 2], [('Black Metal', 0)])

    def test_related_artists_use_existing_library_lastfm_access_and_one_album_per_artist(self):
        self.library.similar_artists = lambda user, identity: SimilarArtistsPage(tuple(
            RelatedLibraryArtist(i, i) for i in ('-1', 'source', 'near', 'other')))
        result = self.catalog.related(self.user, self.seed, (Album('near-one', 'First', 'near'),)).albums
        self.assertEqual([album.id for album in result], ['near-two', 'other-one'])
        self.assertEqual([call[1] for call in self.calls if len(call) == 3], ['getArtist', 'getArtist'])

    def test_family_selection_alternates_subgenres_and_keeps_exact_names_for_subsonic(self):
        self.library.genres = lambda user: [dict(name='Black Metal'), dict(name='Doom Metal'), dict(name='Hip-Hop')]
        def albums(user, kind, genre, page):
            self.calls.append((genre, page))
            return dict(albums=[dict(id=genre + str(i), name='Album', artist=genre + str(i))
                                for i in range(PAGE_SIZE)], hasMore=False)
        self.library.albums = albums
        result = self.catalog.family_albums(self.user, 'metal').albums
        self.assertEqual([album.id for album in result[:4]], ['Black Metal0', 'Doom Metal0', 'Black Metal1', 'Doom Metal1'])
        self.assertEqual(self.calls, [('Black Metal', 0), ('Doom Metal', 0)])
        self.assertEqual(len(result), PAGE_SIZE)

    def played_rap(self, plays):
        self.library.genres = lambda user: [dict(name='Rap')]
        self.library.albums = lambda *args: dict(albums=[dict(id=name, name='Album ' + name, artist='Band ' + name,
                                                              plays=count) for name, count in plays], hasMore=False)

    def test_style_rows_start_with_albums_nobody_has_played_then_the_least_played(self):
        self.played_rap([('a', 5), ('b', 0), ('c', 2), ('d', 0), ('e', 9)])
        self.assertEqual([album.id for album in self.catalog.family_albums(self.user, 'hiphop').albums],
                         ['b', 'd', 'c', 'a', 'e'])

    def test_daily_rotation_still_puts_unplayed_albums_first(self):
        self.played_rap([(str(i), i % 3) for i in range(12)])
        result = self.catalog.family_albums(self.user, 'hiphop', rotation='20000:').albums
        self.assertEqual([album.plays for album in result], sorted(album.plays for album in result))
        self.assertEqual({album.id for album in result[:4]}, {'0', '3', '6', '9'})

    def test_rows_around_an_album_keep_the_library_order(self):
        self.played_rap([('a', 5), ('b', 0), ('c', 2)])
        seed = Seed('song', 'Song', '', 'Source', 'start', 'Starting album', 'Rap', '')
        self.assertEqual([album.id for album in self.catalog.related(self.user, seed).albums], ['a', 'b', 'c'])

    def test_finished_genre_pages_stop_and_preceding_albums_are_excluded(self):
        self.library.genres = lambda user: [dict(name='Rap')]
        self.library.albums = lambda *args: dict(albums=[dict(id='a', name='Album', artist='Band')], hasMore=False)
        self.assertEqual(self.catalog.family_albums(self.user, 'hiphop', (Album('a', 'Album', 'Band'),)).albums, ())

    def test_family_search_is_bounded_and_caches_are_private_to_the_user(self):
        self.library.genres = lambda user: [dict(name='Metal')]
        self.library.albums = lambda user, kind, genre, page: self.calls.append((user.id, page)) or dict(
            albums=[dict(id=str(page), name='Album', artist='Same')], hasMore=True)
        self.assertEqual(len(self.catalog.family_albums(self.user, 'metal').albums), 1)
        self.assertEqual(len(self.calls), SUGGESTION_PAGES)
        self.user.id = 2
        self.catalog.family_albums(self.user, 'metal').albums
        self.assertEqual(len(self.calls), 2 * SUGGESTION_PAGES)
