"""Votes annuels d'albums : tables des campagnes, contraintes et conservation des données."""
import os
import sqlite3
import tempfile
import time
import unittest

from pimedia.storage.database import Database
from pimedia.webapp.album_votes import entities
from pimedia.webapp.album_votes.entities import AlbumDraftRow
from pimedia.webapp.schema import MIGRATIONS
from pimedia.webapp.storage.album_votes import AlbumVotesRepository


SEEDED = 1   # la migration 34 pose le brouillon « Meilleurs albums 2026 » (identifiant 1)


def seed_vote(db):
    """Un compte, une campagne de deux albums (identifiant 2, après le brouillon de la migration) et le bulletin du
    compte qui en classe un."""
    db.execute("INSERT INTO users (username, subsonic_salt, subsonic_token, created_at, last_seen_at) "
               "VALUES ('alice', 's', 't', 0, 0), ('bob', 's', 't', 0, 0)")
    db.execute("INSERT INTO vote_campaigns (id, title, year, top_size, opens_on, closes_on, results_visibility, "
               "state, created_at) VALUES (2, 'Top 2026', 2026, 5, '2026-12-01', '2026-12-31', 'on_close', 'open', 0)")
    db.execute("INSERT INTO vote_campaign_albums (id, campaign_id, subsonic_id, title, artist, year) "
               "VALUES (1, 2, 'a1', 'Un', 'Artiste', 2026), (2, 2, 'a2', 'Deux', 'Artiste', 2026)")
    db.execute("INSERT INTO vote_ballots (id, campaign_id, user_id, updated_at) VALUES (1, 2, 1, 0)")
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

            started = int(time.time())
            migrated = Database(path, MIGRATIONS)
            self.addCleanup(migrated.close)
            for table in tables:
                self.assertEqual([dict(row) for row in migrated.query(
                    "SELECT * FROM " + table + " ORDER BY id")], before[table])
            self.assertEqual(migrated.query("PRAGMA foreign_key_check"), [])
            # La migration prépare le vote 2026 : un brouillon, sans album ni bulletin.
            campaigns = [dict(row) for row in migrated.query("SELECT * FROM vote_campaigns")]
            self.assertEqual(len(campaigns), 1)
            created_at = campaigns[0].pop("created_at")
            self.assertEqual(campaigns[0], dict(id=1, title="Meilleurs albums 2026", year=2026, top_size=5,
                                                opens_on="2026-12-01", closes_on="2026-12-31",
                                                results_visibility="on_close", state="draft"))
            self.assertTrue(started - 1 <= created_at <= time.time() + 1, created_at)   # secondes, comme create_campaign
            for table in ("vote_campaign_albums", "vote_ballots", "vote_ballot_picks"):
                self.assertEqual(migrated.query("SELECT COUNT(*) FROM " + table)[0][0], 0, table)

    def test_migration_35_preserves_votes_from_both_versions_of_schema_34(self):
        for already_has_columns in (False, True):
            with self.subTest(already_has_columns=already_has_columns), tempfile.TemporaryDirectory() as directory:
                path = os.path.join(directory, "old.db")
                old = Database(path, MIGRATIONS[:34])
                columns = {row[1] for row in old.query("PRAGMA table_info(vote_campaign_albums)")}
                if already_has_columns and "cover_ref" not in columns:
                    for column in ("cover_ref", "sort_key", "search_key"):
                        old.execute("ALTER TABLE vote_campaign_albums ADD COLUMN " + column + " TEXT NOT NULL DEFAULT ''")
                elif not already_has_columns and "cover_ref" in columns:
                    old.execute("DROP INDEX vote_campaign_albums_campaign")
                    for column in ("cover_ref", "sort_key", "search_key"):
                        old.execute("ALTER TABLE vote_campaign_albums DROP COLUMN " + column)
                    old.execute("CREATE INDEX vote_campaign_albums_campaign ON vote_campaign_albums (campaign_id)")
                seed_vote(old)
                if already_has_columns:
                    old.execute("UPDATE vote_campaign_albums SET cover_ref='cover' WHERE id=1")
                old.close()
                migrated = Database(path, MIGRATIONS[:35])
                self.assertEqual(tuple(migrated.one("SELECT title, artist, sort_key, search_key, cover_ref "
                                                   "FROM vote_campaign_albums WHERE id=1")),
                                 ("Un", "Artiste", "artiste un", "un artiste", "cover" if already_has_columns else ""))
                self.assertEqual(migrated.one("SELECT COUNT(*) FROM vote_campaign_albums")[0], 2)
                self.assertEqual(tuple(migrated.one("SELECT ballot_id, rank, album_id FROM vote_ballot_picks")), (1, 1, 1))
                self.assertEqual(migrated.query("PRAGMA foreign_key_check"), [])
                migrated.close()

    def test_one_ballot_per_user_per_campaign(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO vote_ballots (campaign_id, user_id, updated_at) VALUES (2, 1, 1)")

    def test_an_album_or_a_rank_is_picked_once_per_ballot(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO vote_ballot_picks (ballot_id, rank, album_id) VALUES (1, 2, 1)")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO vote_ballot_picks (ballot_id, rank, album_id) VALUES (1, 1, 2)")

    def test_deleting_a_user_deletes_the_ballot_and_picks(self):
        self.db.execute("DELETE FROM users WHERE id = 1")
        self.assertEqual((self.count("vote_ballots"), self.count("vote_ballot_picks")), (0, 0))
        self.assertEqual((self.count("vote_campaigns"), self.count("vote_campaign_albums")), (SEEDED + 1, 2))

    def test_deleting_a_campaign_deletes_albums_ballots_picks(self):
        self.db.execute("DELETE FROM vote_campaigns WHERE id = 2")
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
            playbackParallel=entities.PARALLEL,
            topSizes=[3, 5, 10], defaultTopSize=5, titleMax=120, visibilities=["on_close", "live"],
            defaultVisibility="on_close", maxAlbums=1000, albumsPage=48, findPage=50, findTextMax=100, resultsPage=20,
            homeCandidates=30))

    def test_ballot_from_row_and_api(self):
        ballot = entities.Ballot(1, 2, (4, 3), 9)
        self.assertEqual(ballot.to_api(), dict(campaignId=1, albumIds=[4, 3], updatedAt=9))
        self.assertEqual(entities.Ballot.from_row(dict(campaign_id=1, user_id=2, album_ids="4,3", updated_at=9)),
                         ballot)

    def test_ballot_from_row_without_picks(self):
        row = dict(campaign_id=1, user_id=2, album_ids=None, updated_at=9)
        self.assertEqual(entities.Ballot.from_row(row), entities.Ballot(1, 2, (), 9))

    def test_campaign_to_api(self):
        campaign = entities.Campaign(1, "Top", 2026, 5, "2026-12-01", "2026-12-31", "on_close", "open", 0)
        self.assertEqual(campaign.to_api(), dict(id=1, title="Top", year=2026, topSize=5, opensOn="2026-12-01",
                                                 closesOn="2026-12-31", resultsVisibility="on_close", state="open"))

    def test_campaign_album_to_api(self):
        album = entities.CampaignAlbum(3, 1, "a1", "Un", "Artiste", None, True, "cv1")
        self.assertEqual(album.to_api(), dict(id=3, subsonicId="a1", title="Un", artist="Artiste", year=None,
                                              hasCover=True))
        self.assertNotIn("cover_ref", str(album.to_api()))


FIELDS = dict(title="Top 2026", year=2026, top_size=5, opens_on="2026-12-01", closes_on="2026-12-31",
              results_visibility="on_close", state="draft")


class AlbumVotesRepositoryTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.db = Database(os.path.join(directory.name, "webapp.db"), MIGRATIONS)
        self.addCleanup(self.db.close)
        self.db.execute("INSERT INTO users (username, subsonic_salt, subsonic_token, created_at, last_seen_at) "
                        "VALUES ('alice', 's', 't', 0, 0), ('bob', 's', 't', 0, 0)")
        self.repo = AlbumVotesRepository(self.db)

    def campaign_with_albums(self, count=3, **fields):
        campaign = self.repo.create_campaign(dict(FIELDS, **fields), 10)
        albums = [self.repo.add_album(campaign.id, "a%d" % number, "Album %d" % number, "Artiste", 2026, None)
                  for number in range(count)]
        return campaign, albums

    def test_create_and_read_back(self):
        campaign = self.repo.create_campaign(FIELDS, 10)
        self.assertEqual(campaign, entities.Campaign(campaign.id, "Top 2026", 2026, 5, "2026-12-01", "2026-12-31",
                                                     "on_close", "draft", 10))
        self.assertEqual(self.repo.campaign(campaign.id), campaign)
        self.assertIsNone(self.repo.campaign(999))

    def test_update_and_set_state(self):
        campaign = self.repo.create_campaign(FIELDS, 10)
        updated = self.repo.update_campaign(campaign.id, dict(FIELDS, title="Autre", top_size=3))
        self.assertEqual((updated.title, updated.top_size, updated.created_at), ("Autre", 3, 10))
        self.assertEqual(self.repo.set_state(campaign.id, "open").state, "open")
        self.assertEqual(self.repo.campaign(campaign.id).title, "Autre")

    def test_open_campaigns_are_the_stored_open_ones(self):
        draft = self.repo.create_campaign(FIELDS, 1)
        opened = self.repo.set_state(self.repo.create_campaign(FIELDS, 2).id, "open")
        self.repo.set_state(self.repo.create_campaign(FIELDS, 3).id, "closed")
        self.assertEqual(self.repo.open_campaigns(), [opened])
        self.assertNotIn(draft, self.repo.open_campaigns())

    def test_campaigns_are_paginated_by_descending_id(self):
        seeded = self.repo.campaign(SEEDED)
        first, second, third = (self.repo.create_campaign(FIELDS, n) for n in range(3))
        page = self.repo.campaigns(None, 2)
        self.assertEqual(page, [third, second])
        self.assertEqual(self.repo.campaigns(page[-1].id, 2), [first, seeded])

    def test_add_album_ignores_a_duplicate_subsonic_id(self):
        campaign = self.repo.create_campaign(FIELDS, 10)
        one = self.repo.add_album(campaign.id, "a1", "Un", "Artiste", 2026, b"img")
        again = self.repo.add_album(campaign.id, "a1", "Un bis", "Artiste", 2026, None)
        self.assertEqual(again, one)
        other = self.repo.create_campaign(FIELDS, 11)
        self.repo.add_album(other.id, "a1", "Un", "Artiste", 2026, None)
        self.assertEqual(len(self.repo.albums(campaign.id)), 1)

    def test_albums_report_covers_without_reading_them(self):
        campaign = self.repo.create_campaign(FIELDS, 10)
        with_cover = self.repo.add_album(campaign.id, "a1", "Un", "Artiste", None, b"img")
        without = self.repo.add_album(campaign.id, "a2", "Deux", "Artiste", 2026, None)
        self.assertEqual(self.repo.albums(campaign.id), [with_cover, without])
        self.assertEqual((with_cover.has_cover, without.has_cover), (True, False))
        self.assertEqual(self.repo.cover(campaign.id, with_cover.id), b"img")
        self.assertIsNone(self.repo.cover(campaign.id, without.id))
        self.assertIsNone(self.repo.cover(campaign.id + 1, with_cover.id))

    def test_remove_album(self):
        campaign, (first, second, _) = self.campaign_with_albums()
        self.repo.save_ballot(campaign.id, 1, (first.id,), 5)
        self.assertFalse(self.repo.remove_album(campaign.id, first.id))
        self.assertEqual(len(self.repo.albums(campaign.id)), 3)
        self.assertTrue(self.repo.remove_album(campaign.id, second.id))
        self.assertFalse(self.repo.remove_album(campaign.id, second.id))
        self.assertEqual(len(self.repo.albums(campaign.id)), 2)

    def test_save_ballot_replaces_picks_in_rank_order(self):
        campaign, (first, second, third) = self.campaign_with_albums()
        self.assertIsNone(self.repo.ballot(campaign.id, 1))
        self.assertEqual(self.repo.save_ballot(campaign.id, 1, (third.id, first.id), 5),
                         entities.Ballot(campaign.id, 1, (third.id, first.id), 5))
        saved = self.repo.save_ballot(campaign.id, 1, (second.id, third.id, first.id), 6)
        self.assertEqual(saved, entities.Ballot(campaign.id, 1, (second.id, third.id, first.id), 6))
        self.assertEqual(self.repo.ballot(campaign.id, 1), saved)
        self.assertEqual(self.repo.ballot_count(campaign.id), 1)
        self.repo.save_ballot(campaign.id, 2, (first.id,), 7)
        self.assertEqual(self.repo.ballot_count(campaign.id), 2)

    def test_a_ballot_without_picks_is_readable(self):
        campaign, _ = self.campaign_with_albums()
        self.assertEqual(self.repo.save_ballot(campaign.id, 1, (), 5), entities.Ballot(campaign.id, 1, (), 5))
        self.assertEqual(self.repo.ballot(campaign.id, 1), entities.Ballot(campaign.id, 1, (), 5))

    def test_a_failed_save_keeps_the_previous_ballot(self):
        campaign, (first, second, _) = self.campaign_with_albums()
        foreign_campaign, (foreign,) = self.campaign_with_albums(1)
        before = self.repo.save_ballot(campaign.id, 1, (first.id, second.id), 5)
        with self.assertRaises(Exception):
            self.repo.save_ballot(campaign.id, 1, (second.id, foreign.id), 6)
        self.assertEqual(self.repo.ballot(campaign.id, 1), before)

    def test_all_picks_in_one_query(self):
        campaign, (first, second, third) = self.campaign_with_albums()
        self.repo.save_ballot(campaign.id, 1, (second.id, first.id), 5)
        self.repo.save_ballot(campaign.id, 2, (third.id,), 6)
        ballot_ids = {row[0]: row[1] for row in self.db.query("SELECT id, user_id FROM vote_ballots")}
        picks = self.repo.all_picks(campaign.id)
        self.assertEqual(sorted((ballot_ids[ballot], rank, album) for ballot, rank, album in picks),
                         [(1, 1, second.id), (1, 2, first.id), (2, 1, third.id)])

    def draft(self, subsonic_id, title="Titre", sort_key="", search_key="", cover_ref=""):
        return AlbumDraftRow(subsonic_id, title, "Artiste", 2026, cover_ref, sort_key, search_key)

    def test_bulk_add_skips_existing_subsonic_ids_and_counts(self):
        campaign = self.repo.create_campaign(FIELDS, 10)
        self.repo.add_album(campaign.id, "a1", "Un", "Artiste", 2026, None)
        added = self.repo.add_albums_bulk(campaign.id, [self.draft("a1"), self.draft("a2"), self.draft("a3")])
        self.assertEqual(added, 2)
        self.assertEqual(self.repo.add_albums_bulk(campaign.id, [self.draft("a2")]), 0)
        self.assertEqual(self.repo.album_count(campaign.id), 3)
        self.assertEqual(self.repo.known_subsonic_ids(campaign.id), {"a1", "a2", "a3"})
        self.assertEqual(self.repo.known_subsonic_ids(campaign.id + 1), set())

    def test_bulk_add_is_one_transaction(self):
        campaign = self.repo.create_campaign(FIELDS, 10)
        with self.assertRaises(sqlite3.IntegrityError):
            self.repo.add_albums_bulk(campaign.id, [self.draft("a1"), self.draft("a2", title=None)])
        self.assertEqual(self.repo.album_count(campaign.id), 0)

    def test_bulk_add_ignores_duplicates_inside_the_batch(self):
        campaign = self.repo.create_campaign(FIELDS, 10)
        self.assertEqual(self.repo.add_albums_bulk(campaign.id, [self.draft("a2"), self.draft("a2")]), 1)
        self.assertEqual(self.repo.album_count(campaign.id), 1)

    def test_albums_page_rejects_negative_bounds_and_empty_size(self):
        campaign, _ = self.campaign_with_albums()
        for offset, size in ((-1, 10), (0, -1), (0, -5)):
            with self.assertRaises(ValueError):
                self.repo.albums_page(campaign.id, offset, size)
        self.assertEqual(self.repo.albums_page(campaign.id, 0, 0), [])

    def test_albums_page_is_sorted_by_sort_key_then_id_and_paged(self):
        campaign = self.repo.create_campaign(FIELDS, 10)
        self.repo.add_albums_bulk(campaign.id, [self.draft("a1", sort_key="b"), self.draft("a2", sort_key="a"),
                                                self.draft("a3", sort_key="b"), self.draft("a4", sort_key="c")])
        ids = lambda offset, size: [album.subsonic_id for album in self.repo.albums_page(campaign.id, offset, size)]
        self.assertEqual(ids(0, 10), ["a2", "a1", "a3", "a4"])
        self.assertEqual(ids(1, 2), ["a1", "a3"])
        self.assertEqual(ids(4, 2), [])

    def test_albums_page_query_matches_search_key_and_escapes_like_characters(self):
        campaign = self.repo.create_campaign(FIELDS, 10)
        self.repo.add_albums_bulk(campaign.id, [
            self.draft("a1", sort_key="1", search_key="100% rock"), self.draft("a2", sort_key="2", search_key="a_b"),
            self.draft("a3", sort_key="3", search_key="axb"), self.draft("a4", sort_key="4", search_key="c\\d"),
            self.draft("a5", sort_key="5", search_key="cd")])
        found = lambda query: [album.subsonic_id for album in self.repo.albums_page(campaign.id, 0, 10, query)]
        self.assertEqual(found("rock"), ["a1"])
        self.assertEqual(found("%"), ["a1"])
        self.assertEqual(found("_"), ["a2"])
        self.assertEqual(found("\\"), ["a4"])
        self.assertEqual(found(""), ["a1", "a2", "a3", "a4", "a5"])
        self.assertEqual([self.repo.albums_matching_count(campaign.id, key) for key in ("%", "_", "x", "", "zz")],
                         [1, 1, 1, 5, 0])

    def test_albums_by_ids_only_returns_that_campaign(self):
        campaign, (first, second, _) = self.campaign_with_albums()
        other = self.repo.create_campaign(FIELDS, 11)
        foreign = self.repo.add_album(other.id, "z1", "Autre", "Artiste", 2026, None)
        self.assertEqual(self.repo.albums_by_ids(campaign.id, [second.id, foreign.id, first.id]), [first, second])
        self.assertEqual(self.repo.albums_by_ids(campaign.id, []), [])

    def test_has_cover_true_with_only_a_cover_ref(self):
        campaign = self.repo.create_campaign(FIELDS, 10)
        self.repo.add_albums_bulk(campaign.id, [self.draft("a1", cover_ref="cv1"), self.draft("a2")])
        first, second = self.repo.albums(campaign.id)
        self.assertEqual((first.has_cover, first.cover_ref, second.has_cover), (True, "cv1", False))
        self.assertIsNone(self.repo.cover(campaign.id, first.id))
        self.assertEqual(self.repo.cover_ref(campaign.id, first.id), "cv1")
        self.assertIsNone(self.repo.cover_ref(campaign.id, 999))

    def test_save_cover_then_cover_returns_bytes(self):
        campaign = self.repo.create_campaign(FIELDS, 10)
        self.repo.add_albums_bulk(campaign.id, [self.draft("a1", cover_ref="cv1")])
        album = self.repo.albums(campaign.id)[0]
        self.repo.save_cover(campaign.id, album.id, b"img")
        self.assertEqual(self.repo.cover(campaign.id, album.id), b"img")
        self.repo.save_cover(campaign.id + 1, album.id, b"autre")   # mauvaise campagne : rien n'est écrit
        self.assertEqual(self.repo.cover(campaign.id, album.id), b"img")
        self.assertTrue(self.repo.albums(campaign.id)[0].has_cover)


if __name__ == "__main__":
    unittest.main()
