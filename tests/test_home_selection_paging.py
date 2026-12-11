"""Les sélections continuent après le premier lot, avec des exclusions communes."""
import unittest
from types import SimpleNamespace

from pimedia.webapp.personal_home.catalog import HomeCatalog
from pimedia.webapp.personal_home.entities import Album, PAGE_SIZE
from pimedia.webapp.personal_home.entities import Seed, TasteSignal, ROTATION_SECONDS
from pimedia.webapp.personal_home.pagination import selection_request
from pimedia.webapp.personal_home.selection import album_keys, artist_keys
from pimedia.webapp.personal_home.selections import HomeSelections
from pimedia.webapp.subsonic import SubsonicError, SubsonicUnreachable
from pimedia.webapp.artist_similarities.entities import RelatedLibraryArtist, SimilarArtistsPage


class HomeSelectionPagingTest(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.user = SimpleNamespace(id=1, username='alice', subsonic_salt='s', subsonic_token='t')
        self.items = [dict(id=str(i), name='Album %s' % i, artist='Band %s' % i, artistId='ar-%s' % i)
                      for i in range(95)]
        self.library = SimpleNamespace(genres=lambda user: [dict(name='Metal', albums=len(self.items))],
                                       albums=self.albums, similar_artists=lambda *args: SimilarArtistsPage())
        self.catalog = HomeCatalog(self.library, None)

    def albums(self, user, kind, genre, page):
        self.calls.append(page)
        items = self.items[page * 40:(page + 1) * 40]
        return dict(albums=items, hasMore=len(items) == 40)

    def read_all(self, rotation=''):
        page = self.catalog.family_albums(self.user, 'metal', rotation=rotation)
        found, seen, artists = [], set(), set()
        while True:
            found.extend(page.albums)
            for album in page.albums:
                seen.update(album_keys(album))
                artists.update(artist_keys(album))
            if page.next is None:
                break
            page = self.catalog.selection_page(self.user, page.next, seen_albums=seen, seen_artists=artists)
        return found

    def test_all_albums_are_reachable_after_the_first_twelve_without_duplicates(self):
        found = self.read_all()
        self.assertEqual([album.id for album in found], [str(i) for i in range(len(self.items))])
        self.assertEqual(self.calls, [0, 1, 2])

    def test_seen_artists_remain_excluded_on_later_pages_even_with_other_ids(self):
        self.items[20] = dict(id='duplicate', name='Other album', artist='BÁND 0', artistId='another-id')
        found = self.read_all()
        self.assertNotIn('duplicate', [album.id for album in found])
        self.assertEqual(len(found), len(self.items) - 1)

    def test_other_rows_exclude_albums_but_do_not_exclude_all_other_albums_by_their_artists(self):
        excluded = Album('0', 'Album 0', 'Band 0', 'ar-0')
        self.items[1] = dict(id='other-band-zero', name='Another album', artist='Band 0', artistId='ar-0')
        page = self.catalog.family_albums(self.user, 'metal', excluded=(excluded,))
        self.assertNotIn('0', [album.id for album in page.albums])
        self.assertIn('other-band-zero', [album.id for album in page.albums])

    def test_rotation_is_stable_for_one_generation_and_reaches_the_entire_catalog(self):
        first = self.read_all(rotation='day-1')
        second = self.read_all(rotation='day-1')
        third = self.read_all(rotation='day-2')
        self.assertEqual([a.id for a in first], [a.id for a in second])
        self.assertNotEqual([a.id for a in first[:PAGE_SIZE]], [a.id for a in third[:PAGE_SIZE]])
        self.assertEqual({a.id for a in first}, {str(i) for i in range(len(self.items))})

    def test_replayed_page_can_be_retried_without_advancing_hidden_server_state(self):
        first = self.catalog.family_albums(self.user, 'metal')
        seen = set().union(*(album_keys(album) for album in first.albums))
        artists = set().union(*(artist_keys(album) for album in first.albums))
        a = self.catalog.selection_page(self.user, first.next, seen_albums=seen, seen_artists=artists)
        b = self.catalog.selection_page(self.user, first.next, seen_albums=seen, seen_artists=artists)
        self.assertEqual(a.to_api(), b.to_api())

    def test_cursor_validation_rejects_invalid_positions_and_comparison_keys(self):
        first = self.catalog.family_albums(self.user, 'metal')
        request = dict(after=first.next.to_api(), excluded=[], artists=[])
        self.assertIsNotNone(selection_request(request).cursor)
        request['artists'] = ['not-a-comparison-key']
        with self.assertRaises(ValueError):
            selection_request(request)
        request['artists'] = []
        request['after']['sources'][0]['offset'] = -1
        with self.assertRaises(ValueError):
            selection_request(request)

    def test_invalid_refresh_family_is_rejected_as_an_input_error(self):
        for family in ([], {}, None, 3):
            with self.subTest(family=family), self.assertRaises(ValueError):
                selection_request(dict(family=family, refresh='a' * 32))

    def test_daily_choice_is_stable_then_renews_and_manual_refresh_avoids_displayed_albums(self):
        source = Seed('song', 'Song', '', 'Source', 'seed', 'Starting album', 'Metal', '')
        signals = SimpleNamespace(signals=lambda user: (TasteSignal(source, 'history'),))
        now = [0]
        selections = HomeSelections(self.catalog, signals, clock=lambda: now[0])
        first = selections.build(self.user)
        same = selections.build(self.user)
        self.assertEqual(first, same)
        now[0] = ROTATION_SECONDS
        following = selections.build(self.user)
        self.assertNotEqual(first.rows[-1].albums, following.rows[-1].albums)
        refresh = selections.page(self.user, dict(family='metal', refresh='a' * 32,
                                                  excluded=list(first.exclusions), artists=[]))
        old_ids = {album.id for row in first.rows for album in row.albums}
        self.assertEqual(len(refresh.albums), PAGE_SIZE)
        self.assertTrue(all(album.id not in old_ids for album in refresh.albums))

    def test_failure_preserves_partial_page_and_can_resume_at_the_failed_position(self):
        read = self.library.albums
        failing = [True]
        def albums(user, kind, genre, page):
            if page and failing[0]:
                raise SubsonicUnreachable()
            return read(user, kind, genre, page)
        self.library.albums = albums
        page = self.catalog.family_albums(self.user, 'metal')
        seen, artists = set(), set()
        for index in range(4):
            if index:
                page = self.catalog.selection_page(self.user, page.next, seen_albums=seen, seen_artists=artists)
            for album in page.albums:
                seen.update(album_keys(album))
                artists.update(artist_keys(album))
        self.assertEqual(len(page.albums), 4)
        self.assertIsNotNone(page.next)
        with self.assertRaises(SubsonicUnreachable):
            self.catalog.selection_page(self.user, page.next, seen_albums=seen, seen_artists=artists)
        failing[0] = False
        resumed = self.catalog.selection_page(self.user, page.next, seen_albums=seen, seen_artists=artists)
        self.assertEqual([album.id for album in resumed.albums], [str(i) for i in range(40, 52)])

    def test_removed_similar_artist_does_not_hide_the_remaining_candidates(self):
        self.library.similar_artists = lambda *args: SimilarArtistsPage(tuple(
            RelatedLibraryArtist(i, i) for i in ('removed', 'valid')))
        def albums(user, identity):
            if identity == 'removed':
                raise SubsonicError(70)
            return (Album('valid-album', 'Album', 'Valid band'),)
        self.catalog._artist_albums = albums
        source = Seed('song', 'Song', 'seed-artist', 'Source', 'seed', 'Starting album', '', '')
        self.assertEqual([album.id for album in self.catalog.related(self.user, source).albums], ['valid-album'])
