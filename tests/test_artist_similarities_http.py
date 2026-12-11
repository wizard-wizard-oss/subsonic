"""La fiche artiste et les radios utilisent la même source conservée et les mêmes droits Subsonic."""
from types import SimpleNamespace

from tests.webapp_support import WebAppTestCase
from tests.test_preserved_lastfm import response


class ArtistSimilaritiesHttpTest(WebAppTestCase):
    def setUp(self):
        super().setUp()
        self.app.lastfm.preserve_subsonic_xml(response("ABBA", ["Björk"]), 1)
        self.app.lastfm.seal_preserved_cache()
        self.app.deezer.related_artists = lambda name: (SimpleNamespace(name="Björk"),)
        self.app.musicbrainz.related_artists = lambda name: ()

    def test_imported_lastfm_and_deezer_share_one_library_artist_with_provenance(self):
        client = self.client()
        client.login()
        reply = client.get("/api/artist/similar?id=ar1")
        self.assertEqual(reply.status, 200)
        artists = reply.json()["artists"]
        self.assertEqual([a["id"] for a in artists], ["ar3"])
        self.assertEqual(artists[0]["sources"], ["lastfm", "deezer"])
        self.assertEqual(artists[0]["sourceKeys"], ["artist.similar_source_lastfm", "artist.similar_source_deezer"])
        self.assertTrue(reply.json()["complete"])
        self.assertEqual({check["source"] for check in reply.json()["checks"]}, {"deezer", "musicbrainz"})

    def test_inverse_is_visible_on_the_other_artist_with_its_own_provider_checks(self):
        client = self.client()
        client.login()
        client.get("/api/artist/similar?id=ar1")
        self.assertFalse(self.app.artist_similarities.cache.get("Björk").complete)
        inverse = client.get("/api/artist/similar?id=ar3").json()
        self.assertEqual([a["id"] for a in inverse["artists"]], ["ar1"])
        self.assertEqual(inverse["artists"][0]["sourceKeys"], [
            "artist.similar_source_lastfm_inverse", "artist.similar_source_deezer_inverse"])
        self.assertTrue(inverse["complete"])

    def test_album_and_artist_pages_find_the_same_suggestions(self):
        client = self.client()
        client.login()
        album = client.get("/api/album?id=fdir-al1").json()
        artist = client.get("/api/artist?id=" + album["artistId"]).json()
        album_suggestions = client.get("/api/artist/similar?id=" + album["id3ArtistId"]).json()
        artist_suggestions = client.get("/api/artist/similar?id=" + artist["id3Id"]).json()
        self.assertEqual([a["id"] for a in album_suggestions["artists"]], ["ar3"])
        self.assertEqual(album_suggestions, artist_suggestions)

    def test_preserved_relations_feed_mix_and_radio_without_native_lastfm_lookup(self):
        self.assertIs(self.app.mixes.similarities, self.app.artist_similarities)
        user = self.app.users.by_name("alice")
        if user is None:
            client = self.client()
            client.login()
            user = self.app.users.by_name("alice")
        original = self.app.subsonic.call
        def call(credentials, endpoint, params=()):
            self.assertNotIn(endpoint, ("getArtistInfo2", "getSimilarSongs2"))
            return original(credentials, endpoint, params)
        self.app.subsonic.call = call
        self.assertEqual(self.app.mixes.similar_artists(user, "ar1"), [("ar3", "Björk", 1)])
        self.assertTrue(self.app.mixes.artist_radio(user, "ar1", "ABBA"))

    def test_similar_artists_still_require_a_logged_in_account(self):
        self.assertEqual(self.client().get("/api/artist/similar?id=ar1").status, 401)
