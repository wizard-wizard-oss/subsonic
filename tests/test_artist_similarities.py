"""Le nom réel de l'artiste guide les recherches ; jamais les suggestions du cache « Null »."""
import unittest
from types import SimpleNamespace

from pimedia.shared.providers.cache import MemoryStore
from pimedia.webapp.artist_similarities.service import ArtistSimilarities
from pimedia.webapp.providers.lastfm import LastFm
from tests.test_preserved_lastfm import response


class ArtistSimilaritiesTest(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.user = SimpleNamespace(id=1, username="test", subsonic_salt="s", subsonic_token="t")
        self.fm = LastFm(MemoryStore(), "")
        self.deezer = SimpleNamespace(related_artists=self.related)
        self.deezer_calls = []
        self.mb_calls = []
        self.mb = SimpleNamespace(related_artists=self.mb_related)
        self.source = SimpleNamespace(call=self.call)
        self.now = [1000]
        self.service = ArtistSimilarities(self.source, self.fm, self.deezer, self.mb, clock=lambda: self.now[0])

    def call(self, credentials, endpoint, params=()):
        self.calls.append(endpoint)
        if endpoint == "getArtist":
            return {"artist": {"id": "seed", "name": "Negazione"}}
        if endpoint == "getArtistInfo2":
            return {"artistInfo2": {"similarArtist": [{"id": "wrong", "name": "Merzbow"}]}}
        if endpoint == "search3":
            name = dict(params)["query"]
            return {"searchResult3": {"artist": [{"id": name, "name": name, "albumCount": 1}]}}
        raise AssertionError(endpoint)

    def related(self, name):
        self.deezer_calls.append(name)
        return (SimpleNamespace(name="Spermbirds"),)

    def mb_related(self, name, identity=None):
        self.mb_calls.append(name)
        return (SimpleNamespace(name="Raw Power", id="11111111-2222-4333-8444-555555555555"),)

    def test_imported_relations_are_used_without_the_broken_subsonic_info_lookup(self):
        self.fm.preserve_subsonic_xml(response("Negazione", ["Raw Power"]), 100)
        self.fm.seal_preserved_cache()
        page = self.service.for_user(self.user, "seed", 15)
        self.assertEqual([a.name for a in page.artists], ["Raw Power", "Spermbirds"])
        self.assertEqual(page.artists[0].sources, ("lastfm", "musicbrainz"))
        self.assertNotIn("getArtistInfo2", self.calls)
        self.assertEqual(self.deezer_calls, ["Negazione"])

    def test_missing_preserved_artist_uses_its_real_name_with_deezer(self):
        self.fm.preserve_subsonic_xml(response("Null", ["Merzbow"]), 100)
        self.fm.seal_preserved_cache()
        page = self.service.for_user(self.user, "seed", 15)
        self.assertEqual([a.name for a in page.artists], ["Spermbirds", "Raw Power"])
        self.assertEqual(self.deezer_calls, ["Negazione"])
        self.assertNotIn("getArtistInfo2", self.calls)

    def test_unverified_native_similarities_are_not_accepted(self):
        self.assertNotIn("Merzbow", [a.name for a in self.service.for_user(self.user, "seed", 15).artists])

    def test_supplements_are_incremental_and_survive_provider_outages_and_restart(self):
        first = self.service.similar_artists("Negazione", 15)
        self.assertEqual([a.name for a in first], ["Spermbirds", "Raw Power"])
        self.now[0] += 8 * 86400
        def down(*args):
            raise OSError("offline")
        other = ArtistSimilarities(self.source, self.fm, SimpleNamespace(related_artists=down),
                                  SimpleNamespace(related_artists=down), clock=lambda: self.now[0])
        self.assertEqual(other.similar_artists("Negazione", 15), first)
        self.assertEqual(self.deezer_calls, ["Negazione"])

    def test_fresh_complements_are_shared_between_users_but_library_permissions_are_not(self):
        self.fm.seal_preserved_cache()
        page = self.service.for_user(self.user, "seed", 15)
        self.assertTrue(page.artists)
        other = SimpleNamespace(id=2, username="other", subsonic_salt="s", subsonic_token="t")
        original = self.source.call
        def call(credentials, endpoint, params=()):
            if credentials.username == "other" and endpoint == "search3":
                return {"searchResult3": {"artist": []}}
            return original(credentials, endpoint, params)
        self.source.call = call
        self.assertEqual(self.service.for_user(other, "seed", 15).artists, ())
        self.assertEqual(self.deezer_calls, ["Negazione"])
        self.assertEqual(self.mb_calls, ["Negazione"])

    def test_existing_lastfm_list_is_completed_by_each_unchecked_provider_once(self):
        names = ["Artist %d" % index for index in range(15)]
        self.fm.preserve_subsonic_xml(response("Negazione", names), 1)
        self.fm.seal_preserved_cache()
        self.assertEqual([a.name for a in self.service.similar_artists("Negazione", 15)], names)
        self.assertEqual(self.deezer_calls, ["Negazione"])
        self.assertEqual(self.mb_calls, ["Negazione"])
        state = self.service.cache.get("Negazione")
        self.assertTrue(state.complete)
        self.assertEqual({c.source for c in state.checks}, {"deezer", "musicbrainz"})
        self.service.similar_artists("Negazione", 15)
        self.assertEqual(self.deezer_calls, ["Negazione"])
        self.assertEqual(self.mb_calls, ["Negazione"])

    def test_failed_complement_has_a_cooldown_without_losing_successful_sources(self):
        def down(name):
            self.deezer_calls.append(name)
            raise OSError("offline")
        self.deezer.related_artists = down
        self.service.similar_artists("Negazione", 15)
        self.service.similar_artists("Negazione", 15)
        self.assertEqual(self.deezer_calls, ["Negazione"])
        self.now[0] += 61
        self.service.similar_artists("Negazione", 15)
        self.assertEqual(self.deezer_calls, ["Negazione", "Negazione"])

    def test_home_and_artist_reads_reuse_the_same_built_cache(self):
        self.fm.seal_preserved_cache()
        first = self.service.for_user(self.user, "seed", 15)
        calls = list(self.calls)
        self.assertEqual(self.service.for_user(self.user, "seed", 15), first)
        self.assertEqual(self.calls, calls)
        self.assertEqual(self.deezer_calls, ["Negazione"])
        self.assertEqual(self.mb_calls, ["Negazione"])

    def test_graph_branches_use_saved_relations_without_waiting_for_external_enrichment(self):
        self.fm.preserve_subsonic_xml(response("Negazione", ["Raw Power"]), 100)
        self.fm.seal_preserved_cache()
        page = self.service.for_user(self.user, "seed", 10, enrich=False)
        self.assertEqual([a.name for a in page.artists], ["Raw Power"])
        self.assertEqual(self.deezer_calls, [])
        self.assertEqual(self.mb_calls, [])
        self.assertEqual([a.name for a in self.service.for_user(self.user, "seed", 10).artists],
                         ["Raw Power", "Spermbirds"])

    def test_graph_prefers_indexed_local_names_and_stops_after_enough_subsonic_matches(self):
        missing = ["Absent %d" % index for index in range(50)]
        neighbours = ["Raw Power", "Poison Idea", "Declino", "Nerorgasmo"]
        self.fm.preserve_subsonic_xml(response("Negazione", missing + neighbours), 100)
        self.fm.seal_preserved_cache()
        names = {name.lower().replace(" ", "") for name in neighbours}
        original = self.source.call
        def call(credentials, endpoint, params=()):
            if endpoint == "search3":
                self.assertIn(dict(params)["query"], neighbours)
            return original(credentials, endpoint, params)
        self.source.call = call
        service = ArtistSimilarities(self.source, self.fm, self.deezer, self.mb, local_names=lambda user: names)
        page = service.for_user(self.user, "seed", 2, enrich=False)
        self.assertEqual([a.name for a in page.artists], neighbours[:2])
        self.assertLess(self.calls.count("search3"), len(missing))

    def test_multiple_public_identities_never_duplicate_a_library_artist(self):
        self.fm.seal_preserved_cache()
        self.mb.related_artists = lambda name: (
            SimpleNamespace(name="Spermbirds", id="11111111-2222-4333-8444-555555555555"),
            SimpleNamespace(name="Spermbirds", id="22222222-2222-4333-8444-555555555555"))
        page = self.service.for_user(self.user, "seed", 15)
        self.assertEqual([a.name for a in page.artists], ["Spermbirds"])
        self.assertEqual(page.artists[0].sources, ("deezer", "musicbrainz"))

    def test_external_complements_are_usable_when_a_full_lastfm_page_is_absent_from_the_library(self):
        self.fm.preserve_subsonic_xml(response("Negazione", ["Absent %d" % i for i in range(100)]), 1)
        self.fm.seal_preserved_cache()
        original = self.source.call
        def call(credentials, endpoint, params=()):
            if endpoint == "search3" and dict(params)["query"].startswith("Absent"):
                return {"searchResult3": {"artist": []}}
            return original(credentials, endpoint, params)
        self.source.call = call
        page = self.service.for_user(self.user, "seed", 15)
        self.assertEqual([a.name for a in page.artists], ["Spermbirds", "Raw Power"])

    def test_a_relation_populates_the_inverse_without_marking_the_neighbour_as_checked(self):
        self.service.similar_artists("Negazione", 15)
        reverse = self.service.cache.get("Spermbirds")
        self.assertEqual([a.name for a in reverse.artists], ["Negazione"])
        self.assertEqual(reverse.artists[0].reverse_sources, ("deezer",))
        self.assertFalse(reverse.complete)
        self.assertEqual(reverse.checks, ())
        self.service.similar_artists("Spermbirds", 15)
        self.assertEqual(self.deezer_calls, ["Negazione", "Spermbirds"])
        self.assertEqual(self.mb_calls, ["Negazione", "Spermbirds"])
        self.assertTrue(self.service.cache.get("Spermbirds").complete)

    def test_a_successful_empty_answer_is_checked_and_a_failed_provider_can_be_retried(self):
        self.deezer.related_artists = lambda name: ()
        def down(name):
            self.mb_calls.append(name)
            raise OSError("offline")
        self.mb.related_artists = down
        self.service.similar_artists("Negazione", 15)
        state = self.service.cache.get("Negazione")
        checks = {c.source: c for c in state.checks}
        self.assertFalse(state.complete)
        self.assertEqual(checks["deezer"].succeeded_at, self.now[0])
        self.assertEqual(checks["musicbrainz"].succeeded_at, 0)
        self.service.similar_artists("Negazione", 15)
        self.assertEqual(self.mb_calls, ["Negazione"])
        self.now[0] += 61
        self.mb.related_artists = lambda name: ()
        self.service.similar_artists("Negazione", 15)
        self.assertTrue(self.service.cache.get("Negazione").complete)

    def test_a_direct_confirmation_promotes_an_inferred_relation(self):
        self.deezer.related_artists = lambda name: (SimpleNamespace(name="B" if name == "A" else "A"),)
        self.mb.related_artists = lambda name: ()
        self.service.similar_artists("A", 15)
        self.assertEqual(self.service.cache.get("B").artists[0].reverse_sources, ("deezer",))
        self.service.similar_artists("B", 15)
        self.assertEqual(self.service.cache.get("B").artists[0].reverse_sources, ())
        self.assertTrue(self.service.cache.get("A").complete)


if __name__ == "__main__":
    unittest.main()
