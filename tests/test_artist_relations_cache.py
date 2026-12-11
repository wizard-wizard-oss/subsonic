"""Une seule conservation atomique : identités, union, réciprocité et états indépendants des fournisseurs."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from pimedia.storage.database import Database
from pimedia.webapp.artist_similarities.cache import ArtistRelationsCache
from pimedia.webapp.artist_similarities.entities import ArtistSuggestion, ProviderCheck
from pimedia.webapp.schema import MIGRATIONS
from pimedia.webapp.storage.exploration import ExplorationRepository
from pimedia.shared.providers.cache import CachedMetadata


class ArtistRelationsCacheTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "cache.db"
        self.db = Database(str(self.path), MIGRATIONS)
        self.addCleanup(self.db.close)
        self.store = ExplorationRepository(self.db)
        self.cache = ArtistRelationsCache(self.store, clock=lambda: 100)

    def test_reverse_and_checks_survive_restart_without_marking_the_neighbour_complete(self):
        checks = tuple(ProviderCheck(source, 100, 100, 200) for source in ("deezer", "musicbrainz"))
        self.cache.add("A", (ArtistSuggestion("B", sources=("deezer",)),), checks)
        self.db.close()
        restarted = Database(str(self.path), ())
        self.addCleanup(restarted.close)
        cache = ArtistRelationsCache(ExplorationRepository(restarted))
        self.assertTrue(cache.get("A").complete)
        self.assertEqual([a.name for a in cache.get("B").artists], ["A"])
        self.assertFalse(cache.get("B").complete)
        self.assertEqual(cache.get("B").checks, ())

    def test_forward_and_reverse_are_committed_together(self):
        original, calls = self.store.save, []
        def interrupted(entry):
            calls.append(entry.key)
            if len(calls) == 2:
                raise OSError("interrupted")
            original(entry)
        with patch.object(self.store, "save", side_effect=interrupted), self.assertRaises(OSError):
            self.cache.add("A", (ArtistSuggestion("B", sources=("deezer",)),))
        self.assertIsNone(self.cache.get("A"))
        self.assertIsNone(self.cache.get("B"))

    def test_concurrent_overlapping_relations_keep_both_directions(self):
        def add(pair):
            self.cache.add(pair[0], (ArtistSuggestion(pair[1], sources=("deezer",)),))
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(add, [("A", "B"), ("B", "C"), ("A", "D"), ("C", "D")]))
        for left, right in (("A", "B"), ("B", "C"), ("A", "D"), ("C", "D")):
            self.assertIn(right, [a.name for a in self.cache.get(left).artists])
            self.assertIn(left, [a.name for a in self.cache.get(right).artists])

    def test_existing_unidirectional_cache_can_be_completed_without_replacing_it(self):
        self.store.save(CachedMetadata(self.cache.key("A"), {
            "name": "A", "artists": [{"name": "B", "mbid": "", "sources": ["lastfm"]}]}, 1))
        self.cache.add("A")
        self.assertEqual([a.name for a in self.cache.get("B").artists], ["A"])
        self.assertFalse(self.cache.get("A").complete)


if __name__ == "__main__":
    unittest.main()
