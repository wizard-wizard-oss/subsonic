"""Le cache importé reste utilisable sans clé, après expiration et après de nouveaux imports."""
import tempfile
import unittest
from pathlib import Path

from pimedia.shared.providers.metadata import Pacer
from pimedia.storage.database import Database
from pimedia.webapp.providers.lastfm import LastFm
from pimedia.webapp.schema import MIGRATIONS
from pimedia.webapp.storage.exploration import ExplorationRepository


def response(name, neighbours):
    import xml.etree.ElementTree as ET
    root = ET.Element("lfm", status="ok")
    artists = ET.SubElement(root, "similarartists", artist=name)
    for neighbour in neighbours:
        artist = ET.SubElement(artists, "artist")
        ET.SubElement(artist, "name").text = neighbour
        ET.SubElement(artist, "match").text = "0.8"
        ET.SubElement(artist, "mbid").text = ""
    return ET.tostring(root, encoding="utf-8")


class PreservedLastFmTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "web.db"
        self.db = Database(self.path, MIGRATIONS)
        self.addCleanup(self.db.close)
        self.store = ExplorationRepository(self.db)
        self.fm = LastFm(self.store, "", self, clock=lambda: 10**10, pacer=Pacer(0))

    def get_json(self, *args, **kwargs):
        self.fail("Une donnée préservée ne doit déclencher aucun appel Last.fm")

    def test_expired_import_is_readable_without_api_key_and_after_restart(self):
        self.fm.preserve_subsonic_xml(response("Björk", ["Apparat"]), 100)
        self.fm.seal_preserved_cache()
        db = Database(self.path, MIGRATIONS)
        self.addCleanup(db.close)
        provider = LastFm(ExplorationRepository(db), "", self, clock=lambda: 10**10)
        self.assertEqual([a.name for a in provider.similar_artists("BJORK", 15)], ["Apparat"])
        self.assertTrue(provider.similar_enabled)
        self.assertFalse(provider.enabled)

    def test_successive_imports_add_relations_instead_of_replacing_them(self):
        self.fm.preserve_subsonic_xml(response("Negazione", ["Raw Power", "Poison Idea"]), 200)
        self.fm.preserve_subsonic_xml(response("Negazione", ["RAW POWER", "Declino"]), 100)
        self.fm.seal_preserved_cache()
        self.assertEqual([a.name for a in self.fm.similar_artists("Negazione", 100)],
                         ["Raw Power", "Poison Idea", "Declino"])
        self.assertEqual(len(self.fm.similar_artists("Negazione", 1)), 1)

    def test_normal_metadata_expiration_does_not_remove_preserved_data(self):
        self.fm.preserve_subsonic_xml(response("Negazione", ["Raw Power"]), 100)
        self.store.expire("lastfm:", 10**12)
        self.fm.seal_preserved_cache()
        self.assertEqual([a.name for a in self.fm.similar_artists("Negazione", 100)], ["Raw Power"])

    def test_null_is_an_artist_name_and_not_a_fallback_for_a_missing_name(self):
        self.fm.preserve_subsonic_xml(response("Null", ["Merzbow"]), 100)
        self.fm.seal_preserved_cache()
        self.assertEqual(self.fm.similar_artists("Negazione", 15), ())
        self.assertEqual([a.name for a in self.fm.similar_artists("Null", 15)], ["Merzbow"])
        with self.assertRaises(ValueError):
            self.fm.similar_artists(None, 15)

    def test_sealing_import_stops_live_metadata_calls_even_with_an_existing_key(self):
        self.fm.seal_preserved_cache()
        provider = LastFm(self.store, "existing-key", self)
        self.assertFalse(provider.enabled)
        self.assertEqual(provider.similar_artists("Missing", 15), ())

    def test_unrelated_or_failed_xml_is_not_imported_as_similar_artists(self):
        for raw in (b'<lfm status="failed"><error code="33">Pro required</error></lfm>',
                    b'<lfm status="ok"><artist><name>Negazione</name></artist></lfm>', b'invalid'):
            result = self.fm.preserve_subsonic_xml(raw, 100)
            self.assertFalse(result.accepted)


if __name__ == "__main__":
    unittest.main()
