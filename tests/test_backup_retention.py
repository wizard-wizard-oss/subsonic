"""La rotation ne supprime que les instantanés anciens après validation des quatre conservés."""
import gzip
import importlib.util
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "deploy/pc/prune_backups.py"


class BackupRetentionTest(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("prune_backups", SCRIPT)
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def backup(self, name, compressed=False):
        directory = self.root / name
        directory.mkdir()
        database = directory / "webapp.db"
        with closing(sqlite3.connect(database)) as connection, connection:
            connection.execute("CREATE TABLE sentinel (value TEXT)")
            connection.execute("INSERT INTO sentinel VALUES ('preserved')")
        if compressed:
            (directory / "webapp.db.gz").write_bytes(gzip.compress(database.read_bytes()))
            database.unlink()
        return directory

    def test_defaults_to_four_and_orders_by_date_instead_of_version(self):
        oldest = self.backup("pre-1.99-20261101T000000Z")
        for day in range(2, 5):
            self.backup(f"pre-1.9-{20261100 + day}T000000Z")
        newest = self.backup("manual-webapp-20261105T000000123456Z", compressed=True)
        kept, removed = self.module.plan(self.root)
        self.assertEqual(len(kept), 4)
        self.assertEqual(kept[0], newest)
        self.assertEqual(removed, [oldest])
        self.assertTrue(oldest.exists(), "Planning is read-only")

    def test_apply_preserves_database_contents_and_unknown_directories(self):
        oldest = self.backup("pre-1.9-20261101T000000Z")
        for day in range(2, 6):
            self.backup(f"pre-1.9-{20261100 + day}T000000Z")
        unknown = self.root / "other-important-data"
        unknown.mkdir()
        (unknown / "keep.txt").write_text("keep")
        result = self.module.prune(self.root, apply=True)
        self.assertEqual(result["removed"], [oldest.name])
        self.assertFalse(oldest.exists())
        self.assertTrue((unknown / "keep.txt").exists())
        for name in result["kept"]:
            with closing(sqlite3.connect(self.root / name / "webapp.db")) as connection:
                self.assertEqual(connection.execute("SELECT value FROM sentinel").fetchone()[0], "preserved")

    def test_incomplete_or_corrupt_newest_backup_prevents_all_deletions(self):
        oldest = self.backup("pre-1.9-20261101T000000Z")
        for day in range(2, 5):
            self.backup(f"pre-1.9-{20261100 + day}T000000Z")
        partial = self.root / "pre-1.10-20261105T000000Z"
        partial.mkdir()
        for payload in (None, b"not a SQLite database"):
            if payload:
                (partial / "webapp.db").write_bytes(payload)
            with self.assertRaises((ValueError, sqlite3.DatabaseError)):
                self.module.prune(self.root, apply=True)
            self.assertTrue(oldest.exists())

    def test_symlinks_are_never_followed_or_deleted(self):
        outside = self.root / "unrelated"
        outside.mkdir()
        link = self.root / "pre-1.99-20261105T000000Z"
        link.symlink_to(outside, target_is_directory=True)
        self.assertEqual(self.module.plan(self.root), ([], []))
        with self.assertRaises(ValueError):
            self.module.plan(link)
        self.assertTrue(outside.exists())

    def test_dry_run_does_not_remove_anything(self):
        for day in range(1, 7):
            self.backup(f"pre-1.9-{20261100 + day}T000000Z")
        result = self.module.prune(self.root)
        self.assertEqual(len(result["would_remove"]), 2)
        self.assertEqual(result["removed"], [])
        self.assertEqual(len(list(self.root.glob("pre-*"))), 6)

    def test_corrupt_compression_and_truncated_database_prevent_pruning(self):
        oldest = self.backup("pre-1.9-20261101T000000Z")
        for day in range(2, 5):
            self.backup(f"pre-1.9-{20261100 + day}T000000Z")
        newest = self.backup("manual-webapp-20261105T000000123456Z", compressed=True)
        packed = newest / "webapp.db.gz"
        original = gzip.decompress(packed.read_bytes())
        for payload in (packed.read_bytes()[:-5], gzip.compress(original[:-1]), gzip.compress(original[:-4096])):
            packed.write_bytes(payload)
            with self.assertRaises((ValueError, EOFError)):
                self.module.prune(self.root, apply=True)
            self.assertTrue(oldest.exists())

    def test_missing_root_is_ignored(self):
        self.assertEqual(self.module.prune(self.root / "not-installed", apply=True),
                         {"kept": [], "removed": [], "would_remove": []})


if __name__ == "__main__":
    unittest.main()
