import unittest
from unittest.mock import Mock
from pimedia.webapp.acoustic.service import AcousticAnalysis
from pimedia.webapp.subsonic import SubsonicError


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

    def test_disappeared_title_does_not_hide_other_pairs(self):
        repo = Mock()
        repo.sample_vectors.return_value = [(key, b"\xff\x00", key, "rock") for key in ("a", "b", "c")]
        library = Mock()
        def song(user, key):
            if key == "c":
                raise SubsonicError(70)
            return {"id": key}
        library.song.side_effect = song
        pairs = AcousticAnalysis(repo, library, Mock()).pairs(None).pairs
        self.assertEqual({song["id"] for song in pairs[0].songs}, {"a", "b"})
