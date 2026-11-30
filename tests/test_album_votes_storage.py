"""Votes annuels d'albums : tables des campagnes, contraintes et conservation des données."""
import os
import sqlite3
import tempfile
import unittest

from pimedia.storage.database import Database
from pimedia.webapp.album_votes import entities
from pimedia.webapp.schema import MIGRATIONS


def seed_vote(db):
    """Un compte, une campagne de deux albums et le bulletin du compte qui en classe un."""
    db.execute("INSERT INTO users (username, subsonic_salt, subsonic_token, created_at, last_seen_at) "
               "VALUES ('alice', 's', 't', 0, 0), ('bob', 's', 't', 0, 0)")
    db.execute("INSERT INTO vote_campaigns (id, title, year, top_size, opens_on, closes_on, results_visibility, "
               "state, created_at) VALUES (1, 'Top 2026', 2026, 5, '2026-12-01', '2026-12-31', 'on_close', 'open', 0)")
    db.execute("INSERT INTO vote_campaign_albums (id, campaign_id, subsonic_id, title, artist, year) "
               "VALUES (1, 1, 'a1', 'Un', 'Artiste', 2026), (2, 1, 'a2', 'Deux', 'Artiste', 2026)")
    db.execute("INSERT INTO vote_ballots (id, campaign_id, user_id, updated_at) VALUES (1, 1, 1, 0)")
    db.execute("INSERT INTO vote_ballot_picks (ballot_id, rank, album_id) VALUES (1, 1, 1)")


class AlbumVotesMigrationTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = os.path.join(directory.name, "webapp.db")
        self.db = Database(self.path, MIGRATIONS)
        self.addCleanup(self.db.close)
        seed_vote(self.db)

    def count(self, table):
        return self.db.query("SELECT COUNT(*) FROM " + table)[0][0]

    def test_migration_34_keeps_existing_data(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "old.db")
            old = Database(path, MIGRATIONS[:33])
            old.execute("INSERT INTO users (username, subsonic_salt, subsonic_token, created_at, last_seen_at) "
                        "VALUES ('alice', 's', 't', 0, 0), ('bob', 's', 't', 0, 0)")
            old.execute("INSERT INTO listening_targets (kind, source, library_key, source_id, title) "
                        "VALUES ('album', 'discogs', '', '1', 'Disque')")
            old.execute("INSERT INTO listen_later (user_id, target_id, created_at) VALUES (1, 1, 5)")
            old.execute("INSERT INTO recommendations (sender_id, recipient_id, target_id, created_at) "
                        "VALUES (1, 2, 1, 7)")
            tables = ("users", "listening_targets", "listen_later", "recommendations")
            before = {table: [dict(row) for row in old.query("SELECT * FROM " + table + " ORDER BY id")]
                      for table in tables}
            old.close()

            migrated = Database(path, MIGRATIONS)
            self.addCleanup(migrated.close)
            for table in tables:
                self.assertEqual([dict(row) for row in migrated.query(
                    "SELECT * FROM " + table + " ORDER BY id")], before[table])
            self.assertEqual(migrated.query("PRAGMA foreign_key_check"), [])
            self.assertEqual(migrated.query("SELECT COUNT(*) FROM vote_campaigns")[0][0], 0)

    def test_one_ballot_per_user_per_campaign(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO vote_ballots (campaign_id, user_id, updated_at) VALUES (1, 1, 1)")

    def test_an_album_or_a_rank_is_picked_once_per_ballot(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO vote_ballot_picks (ballot_id, rank, album_id) VALUES (1, 2, 1)")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO vote_ballot_picks (ballot_id, rank, album_id) VALUES (1, 1, 2)")

    def test_deleting_a_user_deletes_the_ballot_and_picks(self):
        self.db.execute("DELETE FROM users WHERE id = 1")
        self.assertEqual((self.count("vote_ballots"), self.count("vote_ballot_picks")), (0, 0))
        self.assertEqual((self.count("vote_campaigns"), self.count("vote_campaign_albums")), (1, 2))

    def test_deleting_a_campaign_deletes_albums_ballots_picks(self):
        self.db.execute("DELETE FROM vote_campaigns WHERE id = 1")
        for table in ("vote_campaign_albums", "vote_ballots", "vote_ballot_picks"):
            self.assertEqual(self.count(table), 0, table)

    def test_a_picked_album_cannot_be_deleted(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM vote_campaign_albums WHERE id = 1")
        self.db.execute("DELETE FROM vote_campaign_albums WHERE id = 2")
        self.assertEqual(self.count("vote_campaign_albums"), 1)


class AlbumVotesEntitiesTest(unittest.TestCase):
    def test_limits_are_sent_to_the_front(self):
        self.assertEqual(entities.limits_api(), dict(
            topSizes=[3, 5, 10], defaultTopSize=5, titleMax=120))

    def test_ballot_from_row_and_api(self):
        ballot = entities.Ballot(1, 2, (4, 3), 9)
        self.assertEqual(ballot.to_api(), dict(campaignId=1, albumIds=[4, 3], updatedAt=9))
        self.assertEqual(entities.Ballot.from_row(dict(campaign_id=1, user_id=2, album_ids="4,3", updated_at=9)),
                         ballot)


if __name__ == "__main__":
    unittest.main()
