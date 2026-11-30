"""Vote annuel : recherche d'albums de la bibliothèque par filtres (source Subsonic, filtres locaux, tri, cache)."""
import hashlib
import unittest
from types import SimpleNamespace

from pimedia.webapp.album_votes.finder import AlbumFinder, Filters
from pimedia.webapp.errors import AlbumVoteError
from pimedia.webapp.library.catalog import Library
from pimedia.webapp.subsonic import SubsonicServer
from tests.fake_subsonic import USERS, FakeSubsonicFull


def album(ident, name, artist, year, genre):
    return {"id": ident, "name": name, "artist": artist, "year": year, "genre": genre, "coverArt": "cover-" + ident,
            "songCount": 10}


# Albums de 2025 et 2026, de styles variés, propres à ces tests (le faux Subsonic commun garde ses trois albums).
CATALOG = [album("c1", "Aurore", "Zélie", 2026, "Rock"), album("c2", "Nuit blanche", "Alpha", 2026, "Rock"),
           album("c3", "Aube", "alpha", 2025, "Rock"), album("c4", "Écho", "Beta", 2026, "Jazz"),
           album("c5", "Nuit d'été", "Émile", 2026, "Jazz"), album("c6", "Ancien", "Alpha", 1999, "Rock")]


class CatalogSubsonic(FakeSubsonicFull):
    """Faux Subsonic dont la bibliothèque est CATALOG : listes par année et par style, search3 paginé
    (albumCount/albumOffset) ; `requests` garde le type de liste ou la recherche de chaque appel."""

    def __init__(self):
        super().__init__()
        self.requests = []

    def api_getAlbumList2(self, h, p):
        kind = p.get("type")
        self.requests.append((kind, p.get("genre") or (p.get("fromYear"), p.get("toYear"))))
        if kind == "byYear":
            albums = sorted((a for a in CATALOG if int(p["fromYear"]) <= a["year"] <= int(p["toYear"])),
                            key=lambda a: a["year"])
        elif kind == "byGenre":
            albums = [a for a in CATALOG if a["genre"] == p.get("genre")]
        else:
            albums = []
        offset, size = int(p.get("offset", "0")), int(p.get("size", "10"))
        h.reply_json({"albumList2": {"album": albums[offset:offset + size]}})

    def api_search3(self, h, p):
        query = (p.get("query") or "").lower()
        self.requests.append(("search", query))
        albums = [a for a in CATALOG if query in a["name"].lower() or query in a["artist"].lower()]
        offset, size = int(p.get("albumOffset", "0")), int(p.get("albumCount", "20"))
        h.reply_json({"searchResult3": {"artist": [], "album": albums[offset:offset + size], "song": []}})


def user(name="alice"):
    salt = "salt-" + name
    return SimpleNamespace(id=1, username=name, subsonic_salt=salt,
                           subsonic_token=hashlib.md5((USERS[name] + salt).encode()).hexdigest())


class AlbumFinderTest(unittest.TestCase):
    def setUp(self):
        self.fake = CatalogSubsonic().start()
        self.addCleanup(self.fake.stop)
        self.now = 1000.0
        self.library = Library(SubsonicServer(self.fake.url), None, None)
        self.user = user()

    def finder(self, **options):
        return AlbumFinder(self.library, clock=lambda: self.now, **options)

    def ids(self, found):
        return [found_album.subsonic_id for found_album in found.albums]

    def test_requires_at_least_one_filter(self):
        for body in ({}, {"q": "   ", "genre": "", "yearFrom": None, "yearTo": ""}):
            with self.subTest(body=body), self.assertRaises(AlbumVoteError) as refused:
                Filters.from_body(body)
            self.assertEqual("votes.filter_required", refused.exception.code)
        self.assertEqual(Filters("nuit", 2026, 2026, ""), Filters.from_body({"q": " nuit ", "yearFrom": "2026"}))
        self.assertEqual(hash(Filters("a", None, None, "")), hash(Filters.from_body({"q": "a"})))

    def test_genre_source_then_local_year_and_text_filters(self):
        found = self.finder().find(self.user, Filters.from_body({"genre": "Rock", "yearFrom": 2026, "q": "NUIT"}))
        self.assertEqual(["c2"], self.ids(found))
        self.assertFalse(found.truncated)
        self.assertEqual({"byGenre"}, {kind for kind, _ in self.fake.requests})
        only_genre = self.finder().find(self.user, Filters.from_body({"genre": "Rock", "yearFrom": 2025,
                                                                       "yearTo": 2026}))
        self.assertEqual(["c3", "c2", "c1"], self.ids(only_genre))
        first = only_genre.albums[0]
        self.assertEqual(("c3", "Aube", "alpha", 2025, "Rock", "cover-c3"),
                         (first.subsonic_id, first.title, first.artist, first.year, first.genre, first.cover_ref))

    def test_year_range_source(self):
        found = self.finder().find(self.user, Filters.from_body({"yearFrom": 2025, "yearTo": 2026, "q": "alpha"}))
        self.assertEqual(["c3", "c2"], self.ids(found))
        self.assertEqual({("byYear", ("2025", "2026"))}, set(self.fake.requests))

    def test_text_only_uses_search(self):
        found = self.finder(page=2).find(self.user, Filters.from_body({"q": "nuit"}))
        self.assertEqual(["c2", "c5"], self.ids(found))
        self.assertEqual({("search", "nuit")}, set(self.fake.requests))
        self.assertEqual(2, self.fake.calls["search3"])     # une page pleine, puis la fin de la liste

    def test_results_sorted_by_artist_year_title(self):
        found = self.finder(page=4).find(self.user, Filters.from_body({"yearFrom": 1990, "yearTo": 2026}))
        self.assertEqual(["c6", "c3", "c2", "c4", "c5", "c1"], self.ids(found))   # Alpha 1999, alpha 2025, Alpha 2026…

    def test_equal_albums_keep_a_stable_order_across_searches(self):
        """Même artiste, année et titre : l'identifiant départage, quel que soit l'ordre rendu par Subsonic."""
        twins = [album("t1", "Twin", "Same", 2026, "Pop"), album("t2", "Twin", "Same", 2026, "Pop")]

        def flipping(h, p):
            first_page = int(p.get("offset", "0")) == 0
            if first_page:
                twins.reverse()                      # ordre inverse à chaque nouvelle recherche
            h.reply_json({"albumList2": {"album": twins if first_page else []}})
        self.fake.api_getAlbumList2 = flipping
        finder, filters = self.finder(ttl=300), Filters.from_body({"yearFrom": 2026})
        first = self.ids(finder.find(self.user, filters))
        self.now += 301
        self.assertEqual((["t1", "t2"], ["t1", "t2"]), (first, self.ids(finder.find(self.user, filters))))

    def test_cap_sets_truncated(self):
        years = Filters.from_body({"yearFrom": 2025, "yearTo": 2026})
        capped = self.finder(cap=3, page=2).find(self.user, years)
        self.assertEqual(3, len(capped.albums))
        self.assertTrue(capped.truncated)
        exact = self.finder(cap=5, page=2).find(self.user, years)
        self.assertEqual((5, False), (len(exact.albums), exact.truncated))

    def test_results_cached_for_pagination(self):
        finder, filters = self.finder(ttl=300), Filters.from_body({"genre": "Jazz"})
        first = finder.find(self.user, filters)
        calls = sum(self.fake.calls.values())
        self.assertEqual(first, finder.find(self.user, Filters.from_body({"genre": "Jazz"})))
        self.assertEqual(calls, sum(self.fake.calls.values()))
        finder.find(user("bob"), filters)                    # la clé du cache comprend le compte
        self.assertGreater(sum(self.fake.calls.values()), calls)
        calls = sum(self.fake.calls.values())
        self.now += 301
        finder.find(self.user, filters)
        self.assertGreater(sum(self.fake.calls.values()), calls)


if __name__ == "__main__":
    unittest.main()
