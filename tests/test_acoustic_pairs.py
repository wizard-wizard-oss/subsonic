import unittest
from unittest.mock import Mock
from pimedia.webapp.acoustic.service import AcousticAnalysis


class PairsTest(unittest.TestCase):
    def test_different_artists_and_genres_first(self):
        repo = Mock()
        repo.sample_vectors.return_value = [
            ("a", bytes([255,0]), "can", "rock"), ("b", bytes([255,0]), "can", "rock"),
            ("c", bytes([255,0]), "other", "rock"), ("d", bytes([240,40]), "fela", "afrobeat")]
        library = Mock()
        library.song.side_effect = lambda user, key: {"id":key}
        pairs = AcousticAnalysis(repo,library,Mock()).pairs(None).to_api()["pairs"]
        self.assertIn("d", {s["id"] for s in pairs[0]["songs"]})
        self.assertTrue(pairs[0]["differentGenre"])
        self.assertGreater(pairs[0]["similarity"], 90)
        self.assertTrue(all({s["id"] for s in p["songs"]} != {"a","b"} for p in pairs))
