"""Préserver les réponses Last.fm de Subsonic, y compris les réponses expirées."""
import gzip
import io
import json
from pathlib import Path
import stat
import tarfile
import tempfile
import unittest

from deploy.pc.lastfm_cache.archive import create_archive, verify_archive


class LastFmCacheArchiveTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "subsonic"
        self.source.mkdir()
        self.target = self.root / "lastfm.tar.gz"

    def response(self, directory="lastfmcache2", identity="a" * 32):
        folder = self.source / directory
        folder.mkdir(exist_ok=True)
        xml = folder / (identity + ".xml")
        xml.write_bytes(b'<lfm status="ok"><similarartists artist="Negazione"/></lfm>')
        meta = xml.with_suffix(".meta")
        meta.write_bytes(b"expirationDate=1\n")
        return xml, meta

    def test_round_trip_keeps_expired_entries_and_both_cache_generations(self):
        paths = (*self.response(), *self.response("lastfmcache"))
        before = {str(p.relative_to(self.source)): p.read_bytes() for p in paths}
        (self.source / "subsonic.properties").write_text("private configuration")
        manifest = create_archive(self.source, self.target)
        self.assertEqual(len(manifest["files"]), 4)
        self.assertEqual(verify_archive(self.target), manifest)
        with tarfile.open(self.target, "r:gz") as archive:
            for name, contents in before.items():
                self.assertEqual(archive.extractfile(name).read(), contents)
            self.assertNotIn("subsonic.properties", archive.getnames())
        self.assertEqual({name: (self.source / name).read_bytes() for name in before}, before)
        self.assertEqual(stat.S_IMODE(self.target.stat().st_mode), 0o600)

    def test_existing_archive_is_never_overwritten(self):
        self.response()
        self.target.write_bytes(b"existing backup")
        with self.assertRaises(FileExistsError):
            create_archive(self.source, self.target)
        self.assertEqual(self.target.read_bytes(), b"existing backup")

    def test_symlink_sources_are_refused(self):
        xml, _ = self.response()
        outside = self.root / "outside.xml"
        outside.write_bytes(xml.read_bytes())
        xml.unlink()
        xml.symlink_to(outside)
        with self.assertRaises(ValueError):
            create_archive(self.source, self.target)
        self.assertFalse(self.target.exists())
        self.assertEqual(outside.read_bytes(), b'<lfm status="ok"><similarartists artist="Negazione"/></lfm>')

    def test_empty_source_is_not_reported_as_a_successful_backup(self):
        with self.assertRaises(ValueError):
            create_archive(self.source, self.target)
        self.assertFalse(self.target.exists())

    def repack(self, transform):
        with tarfile.open(self.target, "r:gz") as archive:
            members = [(member.name, archive.extractfile(member).read()) for member in archive]
        with tarfile.open(self.target, "w:gz") as archive:
            for name, data in transform(members):
                member = tarfile.TarInfo(name)
                member.size = len(data)
                archive.addfile(member, io.BytesIO(data))

    def test_changed_payload_is_detected_by_its_checksum(self):
        self.response()
        create_archive(self.source, self.target)
        self.repack(lambda members: [(name, b"corrupt" if name.endswith(".xml") else data)
                                     for name, data in members])
        with self.assertRaises(ValueError):
            verify_archive(self.target)

    def test_missing_and_duplicate_entries_are_refused(self):
        self.response()
        create_archive(self.source, self.target)
        original = self.target.read_bytes()
        for transform in (lambda members: members[1:], lambda members: members + members[:1]):
            self.target.write_bytes(original)
            self.repack(transform)
            with self.assertRaises(ValueError):
                verify_archive(self.target)

    def test_gzip_footer_is_verified(self):
        self.response()
        create_archive(self.source, self.target)
        self.target.write_bytes(self.target.read_bytes()[:-4])
        with self.assertRaises((ValueError, EOFError, gzip.BadGzipFile, tarfile.TarError)):
            verify_archive(self.target)


if __name__ == "__main__":
    unittest.main()
