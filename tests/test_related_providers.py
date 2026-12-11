"""Compléments bornés, typés et partagés entre les consommateurs du site."""
import unittest
from urllib.parse import parse_qs, urlsplit

from pimedia.shared.providers.cache import MemoryStore
from pimedia.shared.providers.deezer import Deezer
from pimedia.shared.providers.metadata import ProviderUnavailable
from pimedia.shared.providers.musicbrainz import MusicBrainz

SEED = "b81dbd86-7240-4d8c-84c2-cc56dfaba22b"
OTHER = "11111111-2222-4333-8444-555555555555"


class JsonHttp:
    def __init__(self, respond):
        self.respond, self.calls = respond, []

    def get_json(self, url, headers=None):
        self.calls.append(url)
        return self.respond(urlsplit(url).path, parse_qs(urlsplit(url).query))


class RelatedProvidersTest(unittest.TestCase):
    def deezer(self, http):
        provider = Deezer(http, MemoryStore())
        provider.pacer.wait = lambda: None
        return provider

    def test_deezer_uses_exact_artist_and_caches_search_and_related(self):
        def respond(path, params):
            if path == "/search/artist":
                self.assertEqual(params["q"], ["Negazione"])
                return {"data": [{"id": 9, "name": "Negazioni"}, {"id": 1, "name": "Negazione"}]}
            self.assertEqual(path, "/artist/1/related")
            return {"data": [{"id": 2, "name": "Spermbirds"}, {"id": 1, "name": "Negazione"}]}
        http = JsonHttp(respond)
        client = self.deezer(http)
        self.assertEqual([a.name for a in client.related_artists("Negazione")], ["Spermbirds"])
        self.assertEqual([a.name for a in client.related_artists("Negazione")], ["Spermbirds"])
        self.assertEqual(len(http.calls), 2)

    def test_deezer_rejects_ambiguous_names_and_caches_empty_search(self):
        for rows in ([], [{"id": 1, "name": "Negazione"}, {"id": 2, "name": "Negazione"}]):
            http = JsonHttp(lambda path, params: {"data": rows})
            provider = self.deezer(http)
            self.assertEqual(provider.related_artists("Negazione"), ())
            self.assertEqual(provider.related_artists("Negazione"), ())
            self.assertEqual(len(http.calls), 1)

    def test_deezer_json_quota_error_stops_subsequent_requests(self):
        http = JsonHttp(lambda path, params: {"error": {"code": 4, "type": "Exception"}})
        client = Deezer(http, MemoryStore())
        with self.assertRaisesRegex(ProviderUnavailable, "discovery.rate_limited"):
            client.related_artists("Negazione")
        with self.assertRaisesRegex(ProviderUnavailable, "discovery.rate_limited"):
            client.related_artists("ABBA")
        self.assertEqual(len(http.calls), 1)

    def test_musicbrainz_uses_shared_genres_without_geographic_tags_or_external_similarity_score(self):
        def respond(path, params):
            if path == "/ws/2/artist/" + SEED:
                self.assertEqual(params["inc"], ["genres"])
                return {"id": SEED, "name": "Negazione", "tags": [{"name": "italian", "count": 100}], "genres": [
                    {"name": "hardcore punk", "count": 5}, {"name": "punk", "count": 2}]}
            if "tag:" in params.get("query", [""])[0]:
                self.assertIn('tag:"hardcore punk"', params["query"][0])
                self.assertIn('tag:"punk"', params["query"][0])
                self.assertEqual(params["limit"], ["100"])
                return {"artists": [{"id": SEED, "name": "Negazione"}, {"id": OTHER, "name": "Raw Power",
                                     "tags": [{"name": "hardcore punk", "count": 2}, {"name": "punk", "count": 1}]},
                                    {"id": "22222222-2222-4333-8444-555555555555", "name": "Unrelated",
                                     "tags": [{"name": "punk rock", "count": 1}]}]}
            return {"artists": [{"id": SEED, "name": "Negazione"}]}
        http = JsonHttp(respond)
        provider = MusicBrainz(MemoryStore(), http)
        provider.pacer.wait = lambda: None
        self.assertEqual([(a.name, a.id) for a in provider.related_artists("Negazione")], [("Raw Power", OTHER)])
        self.assertEqual(len(http.calls), 3)
        provider.related_artists("Negazione")
        self.assertEqual(len(http.calls), 3)

    def test_musicbrainz_ambiguous_identity_does_not_pick_an_arbitrary_homonym(self):
        http = JsonHttp(lambda path, params: {"artists": [
            {"id": SEED, "name": "Negazione"}, {"id": OTHER, "name": "Negazione"}]})
        provider = MusicBrainz(MemoryStore(), http)
        provider.pacer.wait = lambda: None
        self.assertEqual(provider.related_artists("Negazione"), ())
        self.assertEqual(len(http.calls), 1)

    def test_a_single_broad_genre_is_not_enough_to_construct_musicbrainz_neighbours(self):
        def respond(path, params):
            if path.endswith(SEED):
                return {"id": SEED, "name": "Negazione", "genres": [{"name": "punk", "count": 1}]}
            return {"artists": [{"id": SEED, "name": "Negazione"}]}
        http = JsonHttp(respond)
        provider = MusicBrainz(MemoryStore(), http)
        provider.pacer.wait = lambda: None
        self.assertEqual(provider.related_artists("Negazione"), ())
        self.assertEqual(len(http.calls), 2)


if __name__ == "__main__":
    unittest.main()
