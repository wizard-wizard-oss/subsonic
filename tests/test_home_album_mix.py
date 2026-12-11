"""Le mix d'une rangée atteint 30 titres, même avec des albums courts ou retirés."""
import random
import unittest
from types import SimpleNamespace
from pimedia.webapp.personal_home.playback import HomeAlbumMix, HOME_MIX_SIZE


class HomeAlbumMixTest(unittest.TestCase):
    def service(self, counts):
        def album(user, identity):
            count = counts[identity]
            if count is None:
                raise LookupError(identity)
            return dict(coverId="cover-" + identity,
                        songs=[dict(id=f"{identity}-{i}", title="Titre", artist=identity) for i in range(count)])
        return HomeAlbumMix(SimpleNamespace(album=album), rng=random.Random(3))

    def test_reads_more_albums_until_thirty_distinct_tracks(self):
        service = self.service({str(i): 1 for i in range(45)})
        songs = service.build(None, {"albumIds": list(map(str, range(45)))}).to_api()["songs"]
        self.assertEqual(len(songs), HOME_MIX_SIZE)
        self.assertEqual(len({song["id"] for song in songs}), HOME_MIX_SIZE)
        self.assertTrue(all(song["coverId"] for song in songs))

    def test_single_album_can_supply_the_whole_mix(self):
        songs = self.service({"one": 50}).build(None, {"albumIds": ["one"]}).songs
        self.assertEqual(len(songs), HOME_MIX_SIZE)

    def test_small_selection_returns_every_available_track_without_repetition(self):
        songs = self.service({"one": 4, "two": 3, "gone": None}).build(
            None, {"albumIds": ["one", "one", "two", "gone"]}).songs
        self.assertEqual(len(songs), 7)
        self.assertEqual(len({song["id"] for song in songs}), 7)

    def test_alternates_artists_without_losing_tracks(self):
        songs = self.service({"A": 15, "B": 15}).build(None, {"albumIds": ["A", "B"]}).songs
        self.assertEqual(len(songs), HOME_MIX_SIZE)
        self.assertTrue(all(left["artist"] != right["artist"] for left, right in zip(songs, songs[1:])))

    def test_invalid_ids_are_rejected(self):
        service = self.service({})
        for ids in ("one", ["../escape"], [None], [True]):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                service.build(None, {"albumIds": ids})


from tests.webapp_support import WebAppTestCase


class HomeAlbumMixHttpTest(WebAppTestCase):
    def test_mix_requires_authentication_stream_right_and_csrf(self):
        path = "/api/home/mix"
        body = {"albumIds": ["al1"]}
        self.assertEqual(self.client().post_json(path, body).status, 401)
        alice = self.client("alice", "secret")
        self.assertEqual(alice.post_json(path, body, csrf=False).status, 403)
        self.subsonic.roles["bob"] = {"streamRole": False}
        bob = self.client("bob", "pw2")
        self.assertEqual(bob.post_json(path, body).status, 403)
        self.app.folders.album = lambda user, identity: dict(songs=[dict(id=str(i), title="Titre", artist="Artiste") for i in range(40)])
        answer = alice.post_json(path, body)
        self.assertEqual(answer.status, 200)
        self.assertEqual(len(answer.json()["songs"]), HOME_MIX_SIZE)
        self.assertEqual(alice.post_json(path, {"albumIds": ["bad/id"]}).status, 400)
