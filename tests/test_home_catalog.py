"""Adaptateur de l’accueil : favoris de tous types, morceau courant et suggestions du même style."""
import unittest
from types import SimpleNamespace

from pimedia.webapp.personal_home.catalog import HomeCatalog
from pimedia.webapp.personal_home.entities import PAGE_SIZE, SUGGESTION_PAGES
from pimedia.webapp.subsonic import SubsonicUnreachable


class HomeCatalogTest(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.starred = {}
        self.album = dict(id="a", name="Disque", artistId="ar", artist="Groupe", genre="Électro", coverArt="c")
        self.queue = dict(songs=[dict(id="s1", artist="A"), dict(id="s2", artist="B")], index=1, currentId="s2")
        self.library = SimpleNamespace(subsonic=SimpleNamespace(call=self.call), albums=self.albums)
        self.catalog = HomeCatalog(self.library, SimpleNamespace(play_queue=lambda user: self.queue))
        self.user = SimpleNamespace(id=1, username="alice", subsonic_salt="s", subsonic_token="t")

    def call(self, credentials, endpoint, params=()):
        self.calls.append((credentials.username, endpoint, params))
        return {"starred2": self.starred} if endpoint == "getStarred2" else {"artist": {"album": self.album}}

    def albums(self, user, kind, value, page):
        self.calls.append((kind, value, page))
        return dict(albums=[dict(id="a", name="Déjà écouté"), dict(id="other", name="Suggestion")], hasMore=False)

    def test_song_seeds_are_kept_long_enough_to_reread_the_history_at_each_visit(self):
        from pimedia.webapp.personal_home.entities import SONG_SECONDS
        now, reads = [0], []
        self.library.song = lambda user, identity: reads.append(identity) or dict(id=identity, genre="Rock")
        self.catalog.songs.clock = lambda: now[0]
        self.catalog.song(self.user, "s1")
        now[0] = 3600
        self.assertEqual(self.catalog.song(self.user, "s1").genre, "Rock")
        self.assertEqual(reads, ["s1"])
        now[0] = SONG_SECONDS
        self.catalog.song(self.user, "s1")
        self.assertEqual(reads, ["s1", "s1"])

    def test_only_the_current_song_is_taken_from_the_queue(self):
        self.assertEqual(self.catalog.current(self.user).id, "s2")
        self.queue = dict(songs=[], index=0, currentId="")
        self.assertIsNone(self.catalog.current(self.user))

    def test_favorite_artist_is_expanded_through_existing_subsonic_client(self):
        folders = SimpleNamespace(artist=lambda user, identity: dict(id3Id="ar"))
        seed = self.catalog.artist_seeds(self.user, [dict(id="far", name="Groupe")], folders)[0]
        self.assertEqual((seed.artist, seed.genre), ("Groupe", "Électro"))
        self.assertEqual([call[1] for call in self.calls], ["getArtist"])
        self.assertTrue(all(call[0] == "alice" for call in self.calls))

    def test_album_favorites_supply_the_exact_genre_and_exclude_the_seed_album(self):
        from pimedia.webapp.library.catalog import album_card
        seed = self.catalog.album_seed(album_card(self.album))
        result = self.catalog.suggestions(self.user, seed).albums
        self.assertEqual([album.id for album in result], ["other"])
        self.assertEqual(self.calls[-1], ("genre", "Électro", 0))

    def test_unavailable_queue_and_missing_genre_are_empty(self):
        def unavailable(user):
            raise SubsonicUnreachable()
        self.catalog.listening.play_queue = unavailable
        self.assertIsNone(self.catalog.current(self.user))
        self.assertEqual(self.catalog.suggestions(self.user, SimpleNamespace(genre="")).albums, ())

    def test_suggestions_deduplicate_ids_and_album_names_across_pages(self):
        first = dict(id="first", name="Début", artist="Björk", coverId="original")
        pages = [dict(albums=[first] * PAGE_SIZE + [dict(id="another-copy", name="DEBUT", artist="Bjork")], hasMore=True),
                 dict(albums=[dict(id="third-copy", name="Début!", artist="BJÖRK"),
                              dict(id="different-artist", name="Début", artist="Autre groupe"),
                              dict(id="deluxe", name="Début (Deluxe)", artist="Björk")], hasMore=False)]
        self.library.albums = lambda user, kind, genre, page: self.calls.append(page) or pages[page]
        seed = SimpleNamespace(genre="Rock", album_id="seed", album="Autre album", artist="Artiste")
        albums = self.catalog.suggestions(self.user, seed).albums
        self.assertEqual([album.id for album in albums], ["first", "different-artist"])
        self.assertEqual((albums[0].name, albums[0].artist, albums[0].cover_id), ("Début", "Björk", "original"))
        self.assertEqual(self.calls, [0, 1])

    def test_suggestions_exclude_the_seed_by_identity_or_normalized_artist_and_title(self):
        seed = SimpleNamespace(genre="Rock", album_id="seed", album="L’Apocalypse", artist="Cœur de Pirate")
        self.library.albums = lambda *args: dict(albums=[
            dict(id="seed", name="Autre libellé", artist="Autre artiste"),
            dict(id="seed-copy", name="L Apocalypse", artist="COEUR DE PIRATE"),
            dict(id="other", name="L’Apocalypse", artist="Autre artiste")], hasMore=False)
        self.assertEqual([album.id for album in self.catalog.suggestions(self.user, seed).albums], ["other"])

    def test_suggestions_keep_unknown_artists_and_deduplicate_known_artists_without_titles(self):
        seed = SimpleNamespace(genre="Rock", album_id="seed", album="", artist="")
        self.library.albums = lambda *args: dict(albums=[
            dict(id="a", name="Untitled"), dict(id="b", name="Untitled"),
            dict(id="c", name="", artist="Groupe"), dict(id="d", name="", artist="Groupe")], hasMore=False)
        self.assertEqual([album.id for album in self.catalog.suggestions(self.user, seed).albums], ["a", "b", "c"])

    def test_suggestions_show_one_album_per_artist_by_id_or_normalized_name(self):
        seed = SimpleNamespace(genre="Metal", album_id="seed", album="Exercises", artist="Mgła")
        self.library.albums = lambda *args: dict(albums=[
            dict(id="first", name="The Maniacal Vale (CD1)", artist="Esoteric", artistId="esoteric"),
            dict(id="disc-two", name="The Maniacal Vale (CD2)", artist="ESOTÉRIC", artistId="another-id"),
            dict(id="older", name="Older album", artist="Other spelling", artistId="esoteric"),
            dict(id="unknown-name", name="Untitled", artistId="esoteric"),
            dict(id="other", name="The Maniacal Vale", artist="Other band", artistId="other")], hasMore=False)
        result = self.catalog.suggestions(self.user, seed).albums
        self.assertEqual([album.id for album in result], ["first", "other"])
        self.assertEqual((result[0].name, result[0].artist), ("The Maniacal Vale (CD1)", "Esoteric"))

    def test_suggestions_fill_the_selection_beyond_two_pages_of_repeated_artists(self):
        repeated = [dict(id="disc-%s" % i, name="Album %s" % i, artist="Esoteric") for i in range(PAGE_SIZE)]
        diverse = [dict(id="other-%s" % i, name="Album", artist="Band %s" % i) for i in range(PAGE_SIZE)]
        pages = [dict(albums=repeated, hasMore=True), dict(albums=repeated, hasMore=True),
                 dict(albums=diverse, hasMore=True)]
        self.library.albums = lambda user, kind, genre, page: self.calls.append(page) or pages[page]
        seed = SimpleNamespace(genre="Metal", album_id="seed", album="Exercises", artist="Mgła")
        result = self.catalog.suggestions(self.user, seed).albums
        self.assertEqual(len(result), PAGE_SIZE)
        self.assertEqual(len({album.artist for album in result}), PAGE_SIZE)
        self.assertEqual(self.calls, [0, 1, 2])

    def test_suggestion_search_remains_bounded_when_all_pages_have_the_same_artist(self):
        def page(user, kind, genre, index):
            self.calls.append(index)
            return dict(albums=[dict(id=str(index), name="Album %s" % index, artist="Esoteric")], hasMore=True)
        self.library.albums = page
        seed = SimpleNamespace(genre="Metal", album_id="seed", album="Exercises", artist="Mgła")
        self.assertEqual(len(self.catalog.suggestions(self.user, seed).albums), 1)
        self.assertEqual(self.calls, list(range(SUGGESTION_PAGES)))

    def test_suggestions_keep_results_when_a_later_page_is_unavailable(self):
        def page(user, kind, genre, index):
            if index:
                raise SubsonicUnreachable()
            return dict(albums=[dict(id="first", name="Album", artist="Esoteric")], hasMore=True)
        self.library.albums = page
        seed = SimpleNamespace(genre="Metal", album_id="seed", album="Exercises", artist="Mgła")
        self.assertEqual([album.id for album in self.catalog.suggestions(self.user, seed).albums], ["first"])
