"""Le dossier d'un album garde son identité ID3 : elle n'est pas relue à chaque ouverture des favoris."""
import unittest
from types import SimpleNamespace

from pimedia.webapp.library.folders import FOLDER_IDENTITY_SECONDS, Folders


class FolderIdentitiesTest(unittest.TestCase):
    def setUp(self):
        self.now, self.reads = 0, []
        self.user = SimpleNamespace(username="bob", subsonic_salt="salt", subsonic_token="token")

        def call(credentials, endpoint, params=()):
            self.reads.append(dict(params)["id"])
            return {"directory": {"child": [{"id": "s1", "isDir": False, "albumId": "al1", "artistId": "ar1"}]}}
        self.folders = Folders(SimpleNamespace(call=call), None, None)
        self.folders.identities.clock = lambda: self.now

    def test_album_identity_is_kept_far_longer_than_folder_listings(self):
        self.assertEqual(self.folders.album_id_for_folder(self.user, "10"), "al1")
        self.now = 3600
        self.assertEqual(self.folders.album_id_for_folder(self.user, "10"), "al1")
        self.assertEqual(self.folders.artist_id_for_folder(self.user, "10"), "ar1")
        self.assertEqual(self.reads, ["10"])
        self.now = FOLDER_IDENTITY_SECONDS
        self.folders.album_id_for_folder(self.user, "10")
        self.assertEqual(self.reads, ["10", "10"])

    def test_identities_are_separate_per_account(self):
        self.folders.album_id_for_folder(self.user, "10")
        self.folders.album_id_for_folder(SimpleNamespace(username="alice", subsonic_salt="", subsonic_token=""), "10")
        self.assertEqual(self.reads, ["10", "10"])


if __name__ == "__main__":
    unittest.main()
