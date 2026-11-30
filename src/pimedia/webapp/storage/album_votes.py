"""SQLite persistence for the annual album vote: campaigns, their albums and the members' ballots."""
import sqlite3

from ..album_votes.entities import Ballot, Campaign, CampaignAlbum

CAMPAIGN_COLUMNS = "id, title, year, top_size, opens_on, closes_on, results_visibility, state, created_at"
ALBUM_COLUMNS = "id, campaign_id, subsonic_id, title, artist, year, (cover IS NOT NULL) AS has_cover"
EDITABLE = ("title", "year", "top_size", "opens_on", "closes_on", "results_visibility", "state")


class AlbumVotesRepository:
    def __init__(self, db):
        self.db = db

    def create_campaign(self, fields, now):
        cursor = self.db.execute(
            "INSERT INTO vote_campaigns (title, year, top_size, opens_on, closes_on, results_visibility, state, "
            "created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", tuple(fields[key] for key in EDITABLE) + (now,))
        return self.campaign(cursor.lastrowid)

    def update_campaign(self, identity, fields):
        self.db.execute("UPDATE vote_campaigns SET title = ?, year = ?, top_size = ?, opens_on = ?, closes_on = ?, "
                        "results_visibility = ?, state = ? WHERE id = ?",
                        tuple(fields[key] for key in EDITABLE) + (identity,))
        return self.campaign(identity)

    def set_state(self, identity, state):
        self.db.execute("UPDATE vote_campaigns SET state = ? WHERE id = ?", (state, identity))
        return self.campaign(identity)

    def campaign(self, identity):
        row = self.db.one("SELECT " + CAMPAIGN_COLUMNS + " FROM vote_campaigns WHERE id = ?", (identity,))
        return Campaign.from_row(row) if row else None

    def campaigns(self, before_id, limit):
        rows = self.db.query("SELECT " + CAMPAIGN_COLUMNS + " FROM vote_campaigns WHERE (? IS NULL OR id < ?) "
                             "ORDER BY id DESC LIMIT ?", (before_id, before_id, limit))
        return [Campaign.from_row(row) for row in rows]

    def open_campaigns(self):
        rows = self.db.query("SELECT " + CAMPAIGN_COLUMNS + " FROM vote_campaigns WHERE state = 'open' "
                             "ORDER BY id DESC")
        return [Campaign.from_row(row) for row in rows]

    def add_album(self, campaign_id, subsonic_id, title, artist, year, cover):
        with self.db.transaction() as connection:
            row = connection.execute("SELECT " + ALBUM_COLUMNS + " FROM vote_campaign_albums "
                                     "WHERE campaign_id = ? AND subsonic_id = ?", (campaign_id, subsonic_id)).fetchone()
            if row is None:
                cursor = connection.execute(
                    "INSERT INTO vote_campaign_albums (campaign_id, subsonic_id, title, artist, year, cover) "
                    "VALUES (?, ?, ?, ?, ?, ?)", (campaign_id, subsonic_id, title, artist, year, cover))
                row = connection.execute("SELECT " + ALBUM_COLUMNS + " FROM vote_campaign_albums WHERE id = ?",
                                         (cursor.lastrowid,)).fetchone()
        return CampaignAlbum.from_row(row)

    def remove_album(self, campaign_id, album_id):
        """False when nothing was removed: unknown album, or already picked in a ballot."""
        try:
            return bool(self.db.execute("DELETE FROM vote_campaign_albums WHERE campaign_id = ? AND id = ?",
                                        (campaign_id, album_id)).rowcount)
        except sqlite3.IntegrityError:
            return False

    def albums(self, campaign_id):
        rows = self.db.query("SELECT " + ALBUM_COLUMNS + " FROM vote_campaign_albums WHERE campaign_id = ? "
                             "ORDER BY id", (campaign_id,))
        return [CampaignAlbum.from_row(row) for row in rows]

    def cover(self, campaign_id, album_id):
        row = self.db.one("SELECT cover FROM vote_campaign_albums WHERE campaign_id = ? AND id = ?",
                          (campaign_id, album_id))
        return row[0] if row else None

    def ballot_count(self, campaign_id):
        return self.db.one("SELECT COUNT(*) FROM vote_ballots WHERE campaign_id = ?", (campaign_id,))[0]

    def ballot(self, campaign_id, user_id):
        return self._ballot(self.db, campaign_id, user_id)

    def save_ballot(self, campaign_id, user_id, album_ids, now):
        """Replaces the member's ballot as a whole; an album outside the campaign cancels everything."""
        with self.db.transaction() as connection:
            connection.execute(
                "INSERT INTO vote_ballots (campaign_id, user_id, updated_at) VALUES (?, ?, ?) "
                "ON CONFLICT (campaign_id, user_id) DO UPDATE SET updated_at = excluded.updated_at",
                (campaign_id, user_id, now))
            ballot_id = connection.execute("SELECT id FROM vote_ballots WHERE campaign_id = ? AND user_id = ?",
                                           (campaign_id, user_id)).fetchone()[0]
            connection.execute("DELETE FROM vote_ballot_picks WHERE ballot_id = ?", (ballot_id,))
            for rank, album_id in enumerate(album_ids, start=1):
                inserted = connection.execute(
                    "INSERT INTO vote_ballot_picks (ballot_id, rank, album_id) "
                    "SELECT ?, ?, id FROM vote_campaign_albums WHERE id = ? AND campaign_id = ?",
                    (ballot_id, rank, album_id, campaign_id)).rowcount
                if not inserted:
                    raise ValueError("album %s is not in campaign %s" % (album_id, campaign_id))
        return self.ballot(campaign_id, user_id)

    def all_picks(self, campaign_id):
        rows = self.db.query("SELECT p.ballot_id, p.rank, p.album_id FROM vote_ballot_picks p "
                             "JOIN vote_ballots b ON b.id = p.ballot_id WHERE b.campaign_id = ? "
                             "ORDER BY p.ballot_id, p.rank", (campaign_id,))
        return [(row[0], row[1], row[2]) for row in rows]

    @staticmethod
    def _ballot(db, campaign_id, user_id):
        row = db.one("SELECT campaign_id, user_id, updated_at, (SELECT GROUP_CONCAT(album_id) FROM "
                     "(SELECT album_id FROM vote_ballot_picks WHERE ballot_id = b.id ORDER BY rank)) AS album_ids "
                     "FROM vote_ballots b WHERE campaign_id = ? AND user_id = ?", (campaign_id, user_id))
        return Ballot.from_row(row) if row else None
