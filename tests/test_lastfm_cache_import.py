"""Import atomique, relançable et durable de l'archive Subsonic dans l'application."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from deploy.pc.lastfm_cache.archive import create_archive, verify_archive
from deploy.pc.lastfm_cache.importer import import_archive
from pimedia.storage.database import Database
from pimedia.webapp.providers.lastfm import LastFm
from pimedia.webapp.schema import MIGRATIONS
from pimedia.webapp.storage.exploration import ExplorationRepository
from pimedia.shared.providers.cache import CachedMetadata
from tests.test_preserved_lastfm import response


class CacheImportTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "subsonic" / "lastfmcache2"
        self.source.mkdir(parents=True)
        self.archive = self.root / "cache.tar.gz"
        self.database = self.root / "webapp.db"
        Database(str(self.database), MIGRATIONS).close()

    def archive_response(self, neighbours):
        (self.source / ("a" * 32 + ".xml")).write_bytes(response("Negazione", neighbours))
        (self.source / ("a" * 32 + ".meta")).write_bytes(b"expirationDate=1\n")
        create_archive(self.source.parent, self.archive)

    def test_import_preserves_raw_archive_and_existing_relations_in_one_persistent_application_cache(self):
        db = Database(str(self.database), ())
        fm = LastFm(ExplorationRepository(db), "")
        fm.preserve_subsonic_xml(response("Negazione", ["Raw Power"]), 1)
        db.close()
        self.archive_response(["Raw Power", "Poison Idea"])
        imported = import_archive(self.archive, self.database)
        self.assertEqual(imported.artists, 1)
        self.assertEqual(imported.added_relations, 1)
        self.assertEqual(verify_archive(imported.archive), verify_archive(self.archive))
        self.assertEqual(import_archive(self.archive, self.database).added_relations, 0)
        db = Database(str(self.database), ())
        self.addCleanup(db.close)
        fm = LastFm(ExplorationRepository(db), "configured-key")
        self.assertFalse(fm.enabled, "l'import coupe les appels Last.fm payants, pas le scrobbling Subsonic")
        self.assertEqual([a.name for a in fm.similar_artists("Negazione", 10)], ["Raw Power", "Poison Idea"])

    def test_corrupt_archive_never_seals_or_partially_imports(self):
        self.archive_response(["Raw Power"])
        self.archive.write_bytes(self.archive.read_bytes()[:-4])
        with self.assertRaises((ValueError, EOFError, OSError)):
            import_archive(self.archive, self.database)
        db = Database(str(self.database), ())
        self.addCleanup(db.close)
        self.assertFalse(LastFm(ExplorationRepository(db), "").has_preserved_cache)

    def test_no_database_is_created_for_a_mistyped_path(self):
        self.archive_response(["Raw Power"])
        missing = self.root / "wrong.db"
        with self.assertRaises(ValueError):
            import_archive(self.archive, missing)
        self.assertFalse(missing.exists())

    def test_failure_after_an_insert_rolls_back_the_whole_projection(self):
        (self.source / ("a" * 32 + ".xml")).write_bytes(response("Negazione", ["Raw Power"]))
        (self.source / ("b" * 32 + ".xml")).write_bytes(response("ABBA", ["Björk"]))
        create_archive(self.source.parent, self.archive)
        original, calls = LastFm.preserve_subsonic_xml, []
        def interrupted(provider, payload, fetched_at):
            calls.append(payload)
            if len(calls) == 2:
                raise ValueError("lastfm_cache.verification_failed")
            return original(provider, payload, fetched_at)
        with patch.object(LastFm, "preserve_subsonic_xml", interrupted), self.assertRaises(ValueError):
            import_archive(self.archive, self.database)
        db = Database(str(self.database), ())
        self.addCleanup(db.close)
        fm = LastFm(ExplorationRepository(db), "")
        self.assertFalse(fm.has_preserved_cache)
        self.assertEqual(fm.similar_artists("Negazione", 10), ())

    def test_parsing_the_archive_does_not_lock_the_active_application_database(self):
        self.archive_response(["Raw Power"])
        from deploy.pc.lastfm_cache.importer import _import_responses
        def while_parsing(path, provider):
            live = Database(str(self.database), ())
            try:
                live.connection().execute("PRAGMA busy_timeout=1")
                ExplorationRepository(live).save(CachedMetadata("other-provider:existing", {"kept": True}, 1))
            finally:
                live.close()
            return _import_responses(path, provider)
        with patch("deploy.pc.lastfm_cache.importer._import_responses", side_effect=while_parsing):
            import_archive(self.archive, self.database)
        live = Database(str(self.database), ())
        self.addCleanup(live.close)
        self.assertEqual(ExplorationRepository(live).get("other-provider:existing").data, {"kept": True})


if __name__ == "__main__":
    unittest.main()
