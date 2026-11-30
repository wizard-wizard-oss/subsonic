"""Votes annuels d'albums : règles du service (droits, cycle de vie, vote, résultats, accueil)."""
import hashlib
import os
import tempfile
import threading
import unittest
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from pimedia.storage.database import Database
from pimedia.shared.text import normalize
from pimedia.webapp.album_votes.entities import (ALBUMS_PAGE, COVER_MAX_BYTES, FIND_TEXT_MAX,
                                                 HOME_CANDIDATES, MAX_ALBUMS, RECENT_CLOSED_DAYS,
                                                 RESULTS_PAGE, TITLE_MAX, AlbumDraftRow)
from pimedia.webapp.album_votes.service import AlbumVotes
from pimedia.webapp.controllers.replies import error_reply
from pimedia.webapp.errors import AlbumVoteError, Forbidden
from pimedia.webapp.library.catalog import Library
from pimedia.webapp.schema import MIGRATIONS
from pimedia.webapp.storage.album_votes import AlbumVotesRepository
from pimedia.webapp.storage.users import UserRepository
from pimedia.webapp.subsonic import SubsonicServer
from tests.fake_subsonic import PNG, USERS, FakeSubsonicFull

FIELDS = dict(title="Top 2026", year=2026, topSize=3, opensOn="2026-12-01", closesOn="2026-12-31",
              resultsVisibility="on_close")


def noon_in_paris(day):
    return datetime.fromisoformat(day).replace(hour=12, tzinfo=ZoneInfo("Europe/Paris")).timestamp()


class AlbumVotesServiceTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.db = Database(os.path.join(directory.name, "webapp.db"), MIGRATIONS)
        self.addCleanup(self.db.close)
        self.fake = FakeSubsonicFull().start()
        self.addCleanup(self.fake.stop)
        self.repository = AlbumVotesRepository(self.db)
        self.now = noon_in_paris("2026-12-01")
        library = Library(SubsonicServer(self.fake.url), None, None)
        self.votes = AlbumVotes(self.repository, library, SubsonicServer(self.fake.url), clock=lambda: self.now)
        self.alice, self.bob = self.account("alice", ("admin",)), self.account("bob", ())
        self.seeded = self.repository.campaigns(None, 10)   # brouillon 2026 posé par la migration 34

    def account(self, name, roles):
        salt = "salt-" + name
        token = hashlib.md5((USERS[name] + salt).encode()).hexdigest()
        return UserRepository(self.db).save_login(name, salt, token, roles)

    def day(self, value):
        self.now = noon_in_paris(value)

    def open_campaign(self, **fields):
        """Campagne ouverte de trois albums (al1 Arrival, al2 Waterloo, al3 Post), au jour d'ouverture."""
        campaign = self.votes.create(self.alice, dict(FIELDS, **fields))
        albums = [self.votes.add_album(self.alice, campaign.id, ident) for ident in ("al1", "al2", "al3")]
        self.day(campaign.opens_on)
        return self.votes.open(self.alice, campaign.id), [album.id for album in albums]

    def ballot_ids(self, campaign_id, user):
        return self.votes.campaign(user, campaign_id).ballot.album_ids

    def test_the_migration_prepares_a_2026_draft(self):
        """Brouillon « Meilleurs albums 2026 » posé par la migration 34 : invisible hors admins, ouvrable avec 5 albums."""
        editions = self.votes.editions(self.alice, None).to_api()["campaigns"]
        self.assertEqual([("Meilleurs albums 2026", 2026, 5, "2026-12-01", "2026-12-31", "on_close", "draft")],
                         [(c["title"], c["year"], c["topSize"], c["opensOn"], c["closesOn"], c["resultsVisibility"],
                           c["status"]) for c in editions])
        draft = editions[0]["id"]
        view = self.votes.campaign(self.alice, draft).to_api()
        self.assertEqual(("draft", 0, 0), (view["status"], view["albumCount"], view["voters"]))
        self.assertIsNone(self.votes.campaign(self.bob).to_api()["campaign"])
        self.assertEqual([], self.votes.editions(self.bob, None).to_api()["campaigns"])
        with self.assertRaises(AlbumVoteError):
            self.votes.campaign(self.bob, draft)
        self.assertEqual("none", self.votes.home(self.bob).kind)
        for count in range(5):
            with self.assertRaises(AlbumVoteError) as refused:
                self.votes.open(self.alice, draft)
            self.assertEqual(("votes.not_enough_albums", {"count": 5}), (refused.exception.code, refused.exception.params))
            self.repository.add_album(draft, "al%d" % count, "Album %d" % count, "Artiste", 2026, None)
        self.assertEqual("open", self.votes.open(self.alice, draft).state)
        self.assertEqual("vote", self.votes.home(self.bob).kind)

    def test_non_admin_cannot_create(self):
        campaign, (a, b, c) = self.open_campaign()
        operations = (lambda: self.votes.create(self.bob, FIELDS),
                      lambda: self.votes.update(self.bob, campaign.id, dict(title="Pirate")),
                      lambda: self.votes.add_album(self.bob, campaign.id, "al1"),
                      lambda: self.votes.remove_album(self.bob, campaign.id, a),
                      lambda: self.votes.open(self.bob, campaign.id),
                      lambda: self.votes.close(self.bob, campaign.id),
                      lambda: self.votes.reopen(self.bob, campaign.id, "2027-01-15"))
        for operation in operations:
            with self.assertRaises(Forbidden):
                operation()
        self.assertEqual([campaign.id] + [c.id for c in self.seeded],
                         [c.id for c in self.repository.campaigns(None, 10)])
        self.assertEqual("Top 2026", self.repository.campaign(campaign.id).title)
        self.assertEqual("open", self.repository.campaign(campaign.id).state)

    def test_create_rejects_bad_top_size_and_dates(self):
        bad = (dict(topSize=4), dict(topSize="dix"), dict(opensOn="2027-01-01"), dict(closesOn="2026-13-01"),
               dict(opensOn="20261201"), dict(opensOn=None), dict(title="  "), dict(title="x" * (TITLE_MAX + 1)),
               dict(resultsVisibility="never"), dict(year="deux mille"))
        for fields in bad:
            with self.subTest(fields=fields), self.assertRaises(AlbumVoteError):
                self.votes.create(self.alice, dict(FIELDS, **fields))
        self.assertEqual(self.seeded, self.repository.campaigns(None, 10))
        created = self.votes.create(self.alice, dict(title=" Top 2026 ", year=2026, opensOn="2026-12-01",
                                                     closesOn="2026-12-01"))
        self.assertEqual(("Top 2026", 5, "on_close", "draft"),
                         (created.title, created.top_size, created.results_visibility, created.state))

    def test_add_album_copies_fields_and_cover(self):
        campaign = self.votes.create(self.alice, FIELDS)
        album = self.votes.add_album(self.alice, campaign.id, "al1")
        self.assertEqual(("al1", "Arrival", "ABBA", 1976, True),
                         (album.subsonic_id, album.title, album.artist, album.year, album.has_cover))
        self.assertEqual(PNG, self.votes.cover(self.alice, campaign.id, album.id))
        self.assertEqual(album, self.votes.add_album(self.alice, campaign.id, "al1"))
        with self.assertRaises(AlbumVoteError):
            self.votes.add_album(self.alice, campaign.id, "inconnu")
        with self.assertRaises(AlbumVoteError):
            self.votes.add_album(self.alice, 999, "al2")
        self.assertEqual([album], self.repository.albums(campaign.id))

    def test_add_album_without_cover_when_subsonic_cover_fails(self):
        self.fake.api_getCoverArt = lambda h, p: h.reply(500, b"panne", "text/plain")
        campaign = self.votes.create(self.alice, FIELDS)
        album = self.votes.add_album(self.alice, campaign.id, "al3")
        # pas de vignette copiée, mais l'identifiant de pochette Subsonic est gardé (lue à la première demande)
        self.assertEqual(("Post", "Björk", True, "al3"), (album.title, album.artist, album.has_cover, album.cover_ref))
        self.assertIsNone(self.repository.cover(campaign.id, album.id))

    def test_add_album_sets_cover_ref_sort_and_search_keys(self):
        campaign = self.votes.create(self.alice, FIELDS)
        for ident in ("al3", "al2", "al1"):
            self.votes.add_album(self.alice, campaign.id, ident)
        page = self.repository.albums_page(campaign.id, 0, 10)
        self.assertEqual(["Arrival", "Waterloo", "Post"], [album.title for album in page])   # ABBA, puis Björk
        self.assertEqual(["al1", "al2", "al3"], [album.cover_ref for album in page])
        searched = self.repository.albums_page(campaign.id, 0, 10, normalize("Björk"))
        self.assertEqual(["Post"], [album.title for album in searched])
        self.assertEqual(["Waterloo"], [a.title for a in self.repository.albums_page(campaign.id, 0, 10, "waterl")])

    def test_add_album_respects_the_album_cap(self):
        campaign = self.votes.create(self.alice, FIELDS)
        self.fill(campaign.id, MAX_ALBUMS - 1)
        self.votes.add_album(self.alice, campaign.id, "al1")
        self.assertEqual("al1", self.votes.add_album(self.alice, campaign.id, "al1").subsonic_id)   # déjà là : permis
        with self.assertRaises(AlbumVoteError) as refused:
            self.votes.add_album(self.alice, campaign.id, "al2")
        self.assertEqual(("votes.too_many_albums", {"free": 0}), (refused.exception.code, refused.exception.params))
        self.assertEqual(MAX_ALBUMS, self.repository.album_count(campaign.id))

    def test_open_needs_enough_albums(self):
        campaign = self.votes.create(self.alice, FIELDS)
        for ident in ("al1", "al2"):
            self.votes.add_album(self.alice, campaign.id, ident)
        with self.assertRaises(AlbumVoteError) as refused:
            self.votes.open(self.alice, campaign.id)
        self.assertEqual("votes.not_enough_albums", refused.exception.code)
        self.assertEqual("draft", self.repository.campaign(campaign.id).state)
        self.votes.add_album(self.alice, campaign.id, "al3")
        self.assertEqual("open", self.votes.open(self.alice, campaign.id).state)

    def test_second_campaign_cannot_open(self):
        first, _ = self.open_campaign()
        second = self.votes.create(self.alice, dict(FIELDS, title="Top bis"))
        for ident in ("al1", "al2", "al3"):
            self.votes.add_album(self.alice, second.id, ident)
        with self.assertRaises(AlbumVoteError) as refused:
            self.votes.open(self.alice, second.id)
        self.assertEqual(("votes.already_open", {"campaign": "Top 2026"}),
                         (refused.exception.code, refused.exception.params))
        self.assertEqual("draft", self.repository.campaign(second.id).state)
        self.votes.close(self.alice, first.id)
        self.assertEqual("open", self.votes.open(self.alice, second.id).state)

    def test_two_concurrent_opens_leave_one_campaign_open(self):
        drafts = []
        for title in ("Top A", "Top B"):
            campaign = self.votes.create(self.alice, dict(FIELDS, title=title))
            for ident in ("al1", "al2", "al3"):
                self.votes.add_album(self.alice, campaign.id, ident)
            drafts.append(campaign.id)
        self.day(FIELDS["opensOn"])
        both_checked, read_open = threading.Barrier(2), self.repository.open_campaigns

        def open_campaigns():
            """Sans verrou, chaque ouverture lit « aucune autre ouverte » avant que l'autre n'écrive."""
            found = read_open()
            try:
                both_checked.wait(timeout=0.5)
            except threading.BrokenBarrierError:
                pass
            return found

        self.repository.open_campaigns = open_campaigns
        outcomes = []

        def open_draft(campaign_id):
            try:
                outcomes.append(self.votes.open(self.alice, campaign_id).state)
            except AlbumVoteError as error:
                outcomes.append(error.code)

        threads = [threading.Thread(target=open_draft, args=(campaign_id,)) for campaign_id in drafts]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)
        self.assertEqual(["open", "votes.already_open"], sorted(outcomes))
        self.assertEqual(1, len(read_open()))

    def test_update_cannot_revive_a_campaign_beside_the_open_one(self):
        first, _ = self.open_campaign(closesOn="2026-12-10")
        self.day("2026-12-11")                                # close d'elle-même, état stocké toujours « open »
        second, _ = self.open_campaign(title="Top bis", opensOn="2026-12-11")
        with self.assertRaises(AlbumVoteError) as refused:
            self.votes.update(self.alice, first.id, dict(closesOn="2026-12-31"))
        self.assertEqual(("votes.already_open", {"campaign": "Top bis"}),
                         (refused.exception.code, refused.exception.params))
        self.assertEqual("2026-12-10", self.repository.campaign(first.id).closes_on)
        self.assertEqual("Premier", self.votes.update(self.alice, first.id, dict(title="Premier")).title)

    def test_vote_exact_count_and_distinct(self):
        campaign, (a, b, c) = self.open_campaign()
        other = self.votes.create(self.alice, dict(FIELDS, title="Autre"))
        foreign = self.votes.add_album(self.alice, other.id, "al1").id
        self.votes.vote(self.bob, campaign.id, [a, b, c])
        for album_ids in ([a, b], [a, a, b], [a, b, c, foreign], [a, b, foreign], [a, b, "3"], [a, b, True],
                          "abc", None):
            with self.subTest(album_ids=album_ids), self.assertRaises(AlbumVoteError):
                self.votes.vote(self.bob, campaign.id, album_ids)
        self.assertEqual((a, b, c), self.ballot_ids(campaign.id, self.bob))

    def test_vote_on_last_day_ok_next_day_refused(self):
        campaign, (a, b, c) = self.open_campaign()
        self.day("2026-12-31")
        self.assertEqual((a, b, c), self.votes.vote(self.bob, campaign.id, [a, b, c]).album_ids)
        self.day("2027-01-01")
        with self.assertRaises(AlbumVoteError) as refused:
            self.votes.vote(self.bob, campaign.id, [c, b, a])
        self.assertEqual("votes.not_open", refused.exception.code)
        self.assertEqual((a, b, c), self.ballot_ids(campaign.id, self.bob))

    def test_vote_refused_on_draft_and_before_opening(self):
        draft = self.votes.create(self.alice, FIELDS)
        ids = [self.votes.add_album(self.alice, draft.id, ident).id for ident in ("al1", "al2", "al3")]
        with self.assertRaises(AlbumVoteError):
            self.votes.vote(self.alice, draft.id, ids)
        self.day("2026-11-30")
        self.votes.open(self.alice, draft.id)
        with self.assertRaises(AlbumVoteError):
            self.votes.vote(self.alice, draft.id, ids)
        self.assertEqual(0, self.repository.ballot_count(draft.id))

    def test_vote_replaces_previous(self):
        campaign, (a, b, c) = self.open_campaign()
        self.votes.vote(self.bob, campaign.id, [a, b, c])
        self.assertEqual((c, b, a), self.votes.vote(self.bob, campaign.id, [c, b, a]).album_ids)
        self.assertEqual(1, self.repository.ballot_count(campaign.id))

    def test_top_size_locked_after_first_vote(self):
        campaign, (a, b, c) = self.open_campaign()
        with self.assertRaises(AlbumVoteError):          # ouverte : pas plus grand que les albums en lice
            self.votes.update(self.alice, campaign.id, dict(topSize=5))
        self.votes.vote(self.bob, campaign.id, [a, b, c])
        for ident in ("x1", "x2"):
            self.repository.add_album(campaign.id, ident, "Titre " + ident, "Artiste", 2026, None)
        with self.assertRaises(AlbumVoteError) as refused:
            self.votes.update(self.alice, campaign.id, dict(topSize=5))
        self.assertEqual("votes.top_size_locked", refused.exception.code)
        updated = self.votes.update(self.alice, campaign.id, dict(title="Top 2026 !", topSize=3,
                                                                  resultsVisibility="live"))
        self.assertEqual(("Top 2026 !", 3, "live", "open"),
                         (updated.title, updated.top_size, updated.results_visibility, updated.state))

    def test_remove_album_refused_after_first_vote(self):
        campaign, (a, b, c) = self.open_campaign()
        extra = self.votes.add_album(self.alice, campaign.id, "al1")   # doublon : même album
        self.assertEqual(a, extra.id)
        spare = self.repository.add_album(campaign.id, "x1", "Libre", "Artiste", 2026, None)
        self.assertTrue(self.votes.remove_album(self.alice, campaign.id, spare.id))
        spare = self.repository.add_album(campaign.id, "x1", "Libre", "Artiste", 2026, None)
        self.votes.vote(self.bob, campaign.id, [a, b, c])
        with self.assertRaises(AlbumVoteError) as refused:
            self.votes.remove_album(self.alice, campaign.id, spare.id)
        self.assertEqual("votes.albums_locked", refused.exception.code)
        self.assertEqual(4, len(self.repository.albums(campaign.id)))
        self.votes.add_album(self.alice, campaign.id, "al2")
        self.assertEqual(4, len(self.repository.albums(campaign.id)))

    def test_remove_album_keeps_enough_albums_in_an_open_campaign(self):
        campaign, (a, b, c) = self.open_campaign()
        with self.assertRaises(AlbumVoteError) as refused:
            self.votes.remove_album(self.alice, campaign.id, a)
        self.assertEqual(("votes.not_enough_albums", {"count": 3}), (refused.exception.code, refused.exception.params))
        self.assertEqual(3, len(self.repository.albums(campaign.id)))
        spare = self.repository.add_album(campaign.id, "x1", "Libre", "Artiste", 2026, None)
        self.assertTrue(self.votes.remove_album(self.alice, campaign.id, a))
        self.assertEqual([b, c, spare.id], [album.id for album in self.repository.albums(campaign.id)])

    def test_update_cannot_revive_a_campaign_without_enough_albums(self):
        campaign, (a, b, c) = self.open_campaign(closesOn="2026-12-10")
        self.day("2026-12-11")                                # close d'elle-même, sans vote
        self.assertTrue(self.votes.remove_album(self.alice, campaign.id, a))
        with self.assertRaises(AlbumVoteError) as refused:
            self.votes.update(self.alice, campaign.id, dict(closesOn="2026-12-31"))
        self.assertEqual("votes.not_enough_albums", refused.exception.code)
        self.assertEqual("2026-12-10", self.repository.campaign(campaign.id).closes_on)

    def test_unknown_campaign_is_refused(self):
        for operation in (lambda: self.votes.update(self.alice, 404, dict(title="x")),
                          lambda: self.votes.open(self.alice, 404), lambda: self.votes.close(self.alice, 404),
                          lambda: self.votes.reopen(self.alice, 404, "2027-01-15"),
                          lambda: self.votes.vote(self.bob, 404, [1, 2, 3]),
                          lambda: self.votes.results(self.bob, 404), lambda: self.votes.campaign(self.bob, 404)):
            with self.assertRaises(AlbumVoteError) as refused:
                operation()
            self.assertEqual("votes.unknown_campaign", refused.exception.code)

    def test_drafts_are_seen_by_admins_only(self):
        draft = self.votes.create(self.alice, FIELDS)
        album = self.votes.add_album(self.alice, draft.id, "al1")
        with self.assertRaises(AlbumVoteError):
            self.votes.campaign(self.bob, draft.id)
        self.assertIsNone(self.votes.cover(self.bob, draft.id, album.id))
        self.assertEqual("draft", self.votes.campaign(self.alice, draft.id).status)
        self.assertEqual([], self.votes.editions(self.bob, None).to_api()["campaigns"])
        self.assertEqual([draft.id] + [c.id for c in self.seeded],
                         [c["id"] for c in self.votes.editions(self.alice, None).to_api()["campaigns"]])

    def test_reopen_needs_future_date(self):
        campaign, (a, b, c) = self.open_campaign()
        self.votes.vote(self.bob, campaign.id, [a, b, c])
        self.day("2027-01-05")
        for closes_on in ("2027-01-04", "2026-12-31", "demain"):
            with self.subTest(closes_on=closes_on), self.assertRaises(AlbumVoteError):
                self.votes.reopen(self.alice, campaign.id, closes_on)
        self.assertEqual("closed", self.votes.campaign(self.bob, campaign.id).status)
        reopened = self.votes.reopen(self.alice, campaign.id, "2027-01-10")
        self.assertEqual(("open", "2027-01-10"), (reopened.state, reopened.closes_on))
        self.assertEqual((a, b, c), self.ballot_ids(campaign.id, self.bob))
        self.votes.vote(self.bob, campaign.id, [b, a, c])
        with self.assertRaises(AlbumVoteError):             # déjà ouverte
            self.votes.reopen(self.alice, campaign.id, "2027-01-20")

    def test_results_hidden_before_close_for_voter_shown_for_admin(self):
        campaign, (a, b, c) = self.open_campaign()
        self.votes.vote(self.bob, campaign.id, [a, b, c])
        hidden = self.votes.results(self.bob, campaign.id).to_api()
        self.assertEqual((False, 1, []), (hidden["visible"], hidden["voters"], hidden["standings"]))
        self.assertTrue(self.votes.results(self.alice, campaign.id).visible)
        self.votes.update(self.alice, campaign.id, dict(resultsVisibility="live"))
        self.assertTrue(self.votes.results(self.bob, campaign.id).visible)
        self.votes.update(self.alice, campaign.id, dict(resultsVisibility="on_close"))
        self.assertFalse(self.votes.results(self.bob, campaign.id).visible)
        self.votes.close(self.alice, campaign.id)
        self.assertEqual(3, len(self.votes.results(self.bob, campaign.id).to_api()["standings"]))

    def test_results_points_and_rank_counts(self):
        campaign, (arrival, waterloo, post) = self.open_campaign()
        self.votes.vote(self.bob, campaign.id, [arrival, post, waterloo])
        self.votes.vote(self.alice, campaign.id, [post, waterloo, arrival])
        self.votes.close(self.alice, campaign.id)
        results = self.votes.results(self.bob, campaign.id).to_api()
        self.assertEqual((True, 2, "closed"), (results["visible"], results["voters"], results["status"]))
        self.assertEqual([("Post", 1, 5, [1, 1, 0], 2), ("Arrival", 2, 4, [1, 0, 1], 2), ("Waterloo", 3, 3, [0, 1, 1], 2)],
                         [(s["album"]["title"], s["rank"], s["points"], s["rankCounts"], s["voters"])
                          for s in results["standings"]])

    def test_campaign_view_current_and_ballot(self):
        self.assertIsNone(self.votes.campaign(self.bob).to_api()["campaign"])
        campaign, (a, b, c) = self.open_campaign()
        self.votes.vote(self.bob, campaign.id, [c, a, b])
        view = self.votes.campaign(self.bob).to_api()
        self.assertEqual((campaign.id, "open", [c, a, b], 1, [3, 5, 10]),
                         (view["campaign"]["id"], view["status"], view["ballot"]["albumIds"], view["voters"],
                          view["limits"]["topSizes"]))
        self.assertEqual(["Arrival", "Waterloo", "Post"],
                         [album.title for album in self.votes.albums(self.bob, campaign.id, 0, "", None).albums])
        self.assertIsNone(self.votes.campaign(self.alice).to_api()["ballot"])
        self.day("2027-01-01")
        self.votes.create(self.alice, dict(FIELDS, title="Brouillon suivant"))
        self.assertEqual((campaign.id, "closed"), (self.votes.campaign(self.bob).campaign.id,
                                                   self.votes.campaign(self.bob).status))

    def test_editions_are_paginated(self):
        created = [self.votes.create(self.alice, dict(FIELDS, title="Top %d" % n)) for n in range(25)]
        first = self.votes.editions(self.alice, None).to_api()
        self.assertEqual([c.id for c in reversed(created)][:20], [c["id"] for c in first["campaigns"]])
        self.assertEqual("draft", first["campaigns"][0]["status"])
        second = self.votes.editions(self.alice, first["nextBefore"]).to_api()
        self.assertEqual([c.id for c in reversed(created)][20:] + [c.id for c in self.seeded],
                         [c["id"] for c in second["campaigns"]])
        self.assertIsNone(second["nextBefore"])

    def test_home_states(self):
        self.assertEqual("none", self.votes.home(self.bob).kind)
        draft = self.votes.create(self.alice, FIELDS)
        self.assertEqual("none", self.votes.home(self.bob).to_api()["kind"])       # un brouillon : rien
        campaign, (a, b, c) = self.open_campaign()
        self.day("2026-12-30")
        invitation = self.votes.home(self.bob).to_api()
        self.assertEqual(("vote", campaign.id, 2, 0), (invitation["kind"], invitation["campaign"]["id"],
                                                     invitation["daysLeft"], invitation["voters"]))
        self.assertEqual({a, b, c}, {album["id"] for album in invitation["candidates"]})
        self.votes.vote(self.bob, campaign.id, [b, a, c])
        self.assertEqual("voted", self.votes.home(self.bob).kind)
        self.assertEqual(("vote", 1), (self.votes.home(self.alice).kind, self.votes.home(self.alice).voters))
        self.day("2027-01-01")
        closed = self.votes.home(self.bob).to_api()
        self.assertEqual(("closed", campaign.id, "Waterloo"), (closed["kind"], closed["campaign"]["id"],
                                                                closed["winner"]["title"]))
        last_day = date(2026, 12, 31) + timedelta(days=RECENT_CLOSED_DAYS)
        self.day(last_day.isoformat())
        self.assertEqual("closed", self.votes.home(self.bob).kind)
        self.day((last_day + timedelta(days=1)).isoformat())
        self.assertEqual("none", self.votes.home(self.bob).to_api()["kind"])
        self.assertEqual("draft", self.repository.campaign(draft.id).state)

    def test_home_shuffle_is_stable_within_a_day(self):
        campaign, _ = self.open_campaign(closesOn="2027-03-31")
        for n in range(9):
            self.repository.add_album(campaign.id, "x%d" % n, "Titre %d" % n, "Artiste", 2026, None)
        album_ids = [album.id for album in self.repository.albums(campaign.id)]

        def order(user):
            return [album["id"] for album in self.votes.home(user).to_api()["candidates"]]

        morning = order(self.bob)
        self.now += 6 * 3600
        self.assertEqual(morning, order(self.bob))
        self.assertEqual(sorted(album_ids), sorted(morning))
        orders = set()
        for offset in range(1, 8):
            self.day((date(2026, 12, 1) + timedelta(days=offset)).isoformat())
            orders.add(tuple(order(self.bob)))
        self.assertGreater(len(orders), 1)
        self.assertNotEqual(album_ids, morning)

    # --- classement paginé et accueil limité ---
    def ranked_campaign(self, extra):
        """Campagne close : Arrival a 1 vote n°1 ; `extra` albums sans vote la complètent."""
        campaign, (arrival, waterloo, post) = self.open_campaign()
        self.fill(campaign.id, extra)
        self.votes.vote(self.bob, campaign.id, [arrival, post, waterloo])
        self.votes.close(self.alice, campaign.id)
        return campaign, (arrival, waterloo, post)

    def test_results_are_paged_with_total(self):
        campaign, (arrival, waterloo, post) = self.ranked_campaign(37)
        first = self.votes.results(self.bob, campaign.id).to_api()
        self.assertEqual((40, 0, RESULTS_PAGE, RESULTS_PAGE), (first["total"], first["offset"], first["pageSize"],
                                                              len(first["standings"])))
        self.assertEqual([1, 2, 3], [s["rank"] for s in first["standings"][:3]])
        self.assertEqual([arrival, post, waterloo], [s["album"]["id"] for s in first["standings"][:3]])
        last = self.votes.results(self.bob, campaign.id, 20).to_api()
        self.assertEqual((20, 20, 21, 40), (len(last["standings"]), last["offset"], last["standings"][0]["rank"],
                                            last["standings"][-1]["rank"]))
        self.assertEqual([], self.votes.results(self.bob, campaign.id, 40).to_api()["standings"])
        for offset in (-1, 41, 10 ** 30, True, "0", None, 1.5):
            with self.subTest(offset=offset):
                self.assert_refused("votes.offset_invalid", lambda: self.votes.results(self.bob, campaign.id, offset))

    def test_results_albums_without_votes_come_last(self):
        campaign, (arrival, waterloo, post) = self.ranked_campaign(3)
        standings = self.votes.results(self.bob, campaign.id).to_api()["standings"]
        self.assertEqual([arrival, post, waterloo], [s["album"]["id"] for s in standings[:3]])
        self.assertEqual([0, 0, 0], [s["points"] for s in standings[3:]])
        self.assertEqual([0, 0, 0], [s["voters"] for s in standings[3:]])

    def test_results_offset_for_hidden_results_leaks_nothing(self):
        campaign, _ = self.ranked_campaign(37)
        self.votes.reopen(self.alice, campaign.id, "2027-12-31")
        for offset in (0, 20, 40, 10 ** 30):
            with self.subTest(offset=offset):
                hidden = self.votes.results(self.bob, campaign.id, offset).to_api()
                self.assertEqual((False, []), (hidden["visible"], hidden["standings"]))
                self.assertEqual(1, hidden["voters"])
        self.assertEqual(20, len(self.votes.results(self.alice, campaign.id, 20).to_api()["standings"]))

    def test_home_vote_state_limits_candidates_and_gives_album_count(self):
        campaign, _ = self.open_campaign()
        self.fill(campaign.id, 97)
        invitation = self.votes.home(self.bob).to_api()
        self.assertEqual((HOME_CANDIDATES, 100, "vote"), (len(invitation["candidates"]), invitation["albumCount"],
                                                          invitation["kind"]))
        self.assertEqual(HOME_CANDIDATES, len({album["id"] for album in invitation["candidates"]}))
        self.assertEqual({"id", "subsonicId", "title", "artist", "year", "hasCover"}, set(invitation["candidates"][0]))
        self.votes.vote(self.bob, campaign.id, [album.id for album in self.repository.albums(campaign.id)][:3])
        self.assertEqual(0, self.votes.home(self.bob).to_api()["albumCount"])      # déjà voté : pas de rangée
        self.day("2027-01-01")
        self.assertEqual(0, self.votes.home(self.bob).to_api()["albumCount"])

    def test_vote_reads_only_the_ballot_albums(self):
        campaign, (a, b, c) = self.open_campaign()
        self.fill(campaign.id, 50)
        self.repository.albums = None                       # lire tous les albums casserait ici
        self.votes.vote(self.bob, campaign.id, [a, b, c])
        self.assert_refused("votes.ballot_unknown_album", lambda: self.votes.vote(self.bob, campaign.id, [a, b, 99999]))
        self.assertEqual(53, self.repository.album_count(campaign.id))

    def test_album_counts_do_not_read_every_album(self):
        campaign = self.votes.create(self.alice, FIELDS)
        self.votes.add_album(self.alice, campaign.id, "al1")
        self.repository.albums = None
        self.assert_refused("votes.not_enough_albums", lambda: self.votes.open(self.alice, campaign.id))

    # --- recherche d'albums par filtres et import en bloc ---
    def fill(self, campaign_id, count):
        self.repository.add_albums_bulk(campaign_id, [AlbumDraftRow("x%d" % i, "Album %d" % i, "Artiste", 2026, "",
                                                                    "artiste %d" % i, "album%d artiste" % i)
                                                      for i in range(count)])

    def test_find_marks_albums_already_in_campaign(self):
        campaign = self.votes.create(self.alice, FIELDS)
        self.votes.add_album(self.alice, campaign.id, "al2")
        page = self.votes.find(self.alice, campaign.id, {"genre": "Pop"}, 0).to_api()
        self.assertEqual({"total": 2, "truncated": False, "offset": 0, "pageSize": 50},
                         {key: page[key] for key in ("total", "truncated", "offset", "pageSize")})
        self.assertEqual([{"subsonicId": "al2", "title": "Waterloo", "artist": "ABBA", "year": 1974, "genre": "Pop",
                           "coverId": "al2", "inCampaign": True},
                          {"subsonicId": "al1", "title": "Arrival", "artist": "ABBA", "year": 1976, "genre": "Pop",
                           "coverId": "al1", "inCampaign": False}], page["albums"])
        self.assertEqual([], self.votes.find(self.alice, campaign.id, {"genre": "Pop"}, 2).to_api()["albums"])
        self.assertEqual(["Electronic", "Pop"], sorted(self.votes.genres(self.alice).to_api()["genres"]))

    def test_non_admin_cannot_find_or_add(self):
        campaign = self.votes.create(self.alice, FIELDS)
        operations = (lambda: self.votes.find(self.bob, campaign.id, {"genre": "Pop"}, 0),
                      lambda: self.votes.add_found(self.bob, campaign.id, {"genre": "Pop", "all": True}),
                      lambda: self.votes.genres(self.bob))
        for operation in operations:
            with self.assertRaises(Forbidden):
                operation()
        self.assertEqual(0, self.repository.album_count(campaign.id))

    def test_add_found_by_ids_ignores_ids_not_in_results(self):
        campaign = self.votes.create(self.alice, FIELDS)
        body = {"yearFrom": 1970, "yearTo": 1979, "ids": ["al1", "al3", "forged", "al1"]}
        result = self.votes.add_found(self.alice, campaign.id, body)
        self.assertEqual({"added": 1, "already": 0, "totalAlbums": 1}, result.to_api())
        self.assertEqual(["al1"], [album.subsonic_id for album in self.repository.albums(campaign.id)])

    def test_add_found_all_minus_exclude(self):
        campaign = self.votes.create(self.alice, FIELDS)
        result = self.votes.add_found(self.alice, campaign.id, {"genre": "Pop", "all": True, "exclude": ["al2"]})
        self.assertEqual((1, 0, 1), (result.added, result.already, result.total_albums))
        [album] = self.repository.albums(campaign.id)
        self.assertEqual(("al1", "Arrival", "ABBA", 1976, "al1", True),
                         (album.subsonic_id, album.title, album.artist, album.year, album.cover_ref, album.has_cover))
        self.assertEqual([album], self.repository.albums_page(campaign.id, 0, 10, normalize("Arrival")))

    def test_add_found_twice_adds_only_missing(self):
        campaign = self.votes.create(self.alice, FIELDS)
        self.votes.add_found(self.alice, campaign.id, {"genre": "Pop", "ids": ["al1"]})
        result = self.votes.add_found(self.alice, campaign.id, {"genre": "Pop", "all": True})
        self.assertEqual({"added": 1, "already": 1, "totalAlbums": 2}, result.to_api())
        self.assertEqual(["al1", "al2"], sorted(self.repository.known_subsonic_ids(campaign.id)))

    def test_add_found_over_cap_adds_nothing(self):
        campaign = self.votes.create(self.alice, FIELDS)
        self.fill(campaign.id, MAX_ALBUMS - 1)
        with self.assertRaises(AlbumVoteError) as refused:
            self.votes.add_found(self.alice, campaign.id, {"genre": "Pop", "all": True})
        self.assertEqual(("votes.too_many_albums", {"free": 1}), (refused.exception.code, refused.exception.params))
        self.assertEqual(MAX_ALBUMS - 1, self.repository.album_count(campaign.id))
        result = self.votes.add_found(self.alice, campaign.id, {"genre": "Pop", "all": True, "exclude": ["al2"]})
        self.assertEqual((1, MAX_ALBUMS), (result.added, result.total_albums))

    def test_add_found_makes_no_cover_calls(self):
        campaign = self.votes.create(self.alice, FIELDS)
        covers = self.fake.calls["getCoverArt"]
        self.votes.add_found(self.alice, campaign.id, {"yearFrom": 1900, "yearTo": 2026, "all": True})
        self.assertEqual(3, self.repository.album_count(campaign.id))
        self.assertEqual(covers, self.fake.calls["getCoverArt"])

    def test_filters_validation_errors_are_albumvote_errors(self):
        campaign = self.votes.create(self.alice, FIELDS)
        bad_filters = (None, [], {}, {"q": "  "}, {"q": 3}, {"q": "x" * 101}, {"genre": ["Pop"]},
                       {"yearFrom": "deux mille"}, {"yearFrom": "²"}, {"yearFrom": True},
                       {"yearFrom": 2027, "yearTo": 2026}, {"yearFrom": 99999})
        for body in bad_filters:
            for operation in (lambda: self.votes.find(self.alice, campaign.id, body, 0),
                              lambda: self.votes.add_found(self.alice, campaign.id, dict(body or {}, all=True)
                                                           if isinstance(body, dict) else body)):
                with self.subTest(body=body), self.assertRaises(AlbumVoteError):
                    operation()
        for offset in (-1, 10 ** 9, "0", None, True, 1.5):
            with self.subTest(offset=offset), self.assertRaises(AlbumVoteError):
                self.votes.find(self.alice, campaign.id, {"genre": "Pop"}, offset)
        bad_selections = ({}, {"ids": "al1"}, {"ids": [1]}, {"all": "yes"}, {"all": True, "ids": ["al1"]},
                          {"all": True, "exclude": "al2"}, {"ids": ["al1"] * 1001})
        for index, selection in enumerate(bad_selections):
            with self.subTest(selection=index), self.assertRaises(AlbumVoteError):
                self.votes.add_found(self.alice, campaign.id, dict(selection, genre="Pop"))
        with self.assertRaises(AlbumVoteError):
            self.votes.find(self.alice, 999, {"genre": "Pop"}, 0)
        self.assertEqual(0, self.repository.album_count(campaign.id))

    # --- albums d'une campagne par pages, et pochettes copiées à la première demande ---
    def page(self, user, campaign_id, offset=0, query="", ids=None):
        return self.votes.albums(user, campaign_id, offset, query, ids).to_api()

    def assert_refused(self, code, operation):
        with self.assertRaises(AlbumVoteError) as refused:
            operation()
        self.assertEqual(code, refused.exception.code)

    def test_albums_page_paginates_and_searches_accent_insensitively(self):
        campaign, (arrival, waterloo, post) = self.open_campaign()
        first = self.page(self.bob, campaign.id)
        self.assertEqual(([arrival, waterloo, post], 3, 0, ALBUMS_PAGE),
                         ([a["id"] for a in first["albums"]], first["total"], first["offset"], first["pageSize"]))
        self.assertEqual({"id": post, "subsonicId": "al3", "title": "Post", "artist": "Björk", "year": 1995,
                          "hasCover": True}, first["albums"][2])
        for query in ("bjork", " BJÖRK ", "post"):
            with self.subTest(query=query):
                found = self.page(self.bob, campaign.id, query=query)
                self.assertEqual(([post], 1), ([a["id"] for a in found["albums"]], found["total"]))
        self.assertEqual(3, self.page(self.bob, campaign.id, query="   ")["total"])
        self.assertEqual([waterloo, post], [a["id"] for a in self.page(self.bob, campaign.id, offset=1)["albums"]])

    def test_bulk_imported_campaign_reads_in_pages_of_48(self):
        campaign = self.votes.create(self.alice, FIELDS)
        self.fill(campaign.id, 120)
        pages = [self.page(self.alice, campaign.id, offset) for offset in (0, 48, 96)]
        self.assertEqual([(48, 120), (48, 120), (24, 120)], [(len(p["albums"]), p["total"]) for p in pages])
        titles = [album["title"] for page in pages for album in page["albums"]]
        self.assertEqual(120, len(set(titles)))
        self.assertEqual(sorted(titles, key=lambda title: "artiste " + title.split()[1]), titles)   # sort_key
        self.assertEqual([], self.page(self.alice, campaign.id, 120)["albums"])
        self.assertEqual(31, self.page(self.alice, campaign.id, query="album 1")["total"])   # 1, 10…19, 100…119

    def test_albums_page_draft_hidden_from_non_admin(self):
        draft = self.votes.create(self.alice, FIELDS)
        album = self.votes.add_album(self.alice, draft.id, "al1")
        for operation in (lambda: self.page(self.bob, draft.id), lambda: self.page(self.bob, draft.id, ids=[album.id])):
            self.assert_refused("votes.unknown_campaign", operation)
        self.assertEqual([album.id], [a["id"] for a in self.page(self.alice, draft.id)["albums"]])
        self.assert_refused("votes.unknown_campaign", lambda: self.page(self.alice, 999))

    def test_albums_ids_limited_to_top_size(self):
        campaign, (a, b, c) = self.open_campaign()
        other = self.votes.create(self.alice, dict(FIELDS, title="Autre"))
        foreign = self.votes.add_album(self.alice, other.id, "al1").id
        chosen = self.page(self.bob, campaign.id, ids=[c, a, foreign])
        self.assertEqual(([a, c], 2, 0),
                         ([album["id"] for album in chosen["albums"]], chosen["total"], chosen["offset"]))
        self.assertEqual([], self.page(self.bob, campaign.id, ids=[])["albums"])
        for ids in ([a, b, c, a], "1,2", [str(a)], [True], [0], [-1], [2 ** 63], [1.5], (a,)):
            with self.subTest(ids=ids):
                self.assert_refused("votes.ids_invalid", lambda: self.page(self.bob, campaign.id, ids=ids))

    def test_albums_offset_out_of_range_and_negative(self):
        campaign, _ = self.open_campaign()
        self.assertEqual([], self.page(self.bob, campaign.id, 3)["albums"])           # juste après le dernier
        for offset in (-1, 4, 10 ** 30, True, "0", None, 1.5):
            with self.subTest(offset=offset):
                self.assert_refused("votes.offset_invalid", lambda: self.page(self.bob, campaign.id, offset))
        for query in ("%", "_", "%%", "Arr_val"):     # jamais des jokers SQL (seuls les signes restent dans la clé)
            with self.subTest(query=query):
                self.assertEqual(0, self.page(self.bob, campaign.id, query=query)["total"])
        for query in (3, ["post"], "x" * (FIND_TEXT_MAX + 1)):
            with self.subTest(query=query):
                self.assert_refused("votes.search_invalid", lambda: self.page(self.bob, campaign.id, query=query))
        self.assertEqual(3, self.page(self.bob, campaign.id, query=None)["total"])

    def test_campaign_view_has_no_album_list_but_count_and_ballot_albums(self):
        campaign, (a, b, c) = self.open_campaign()
        self.votes.vote(self.bob, campaign.id, [c, a, b])
        view = self.votes.campaign(self.bob, campaign.id).to_api()
        self.assertNotIn("albums", view)
        self.assertEqual((3, [c, a, b], ALBUMS_PAGE), (view["albumCount"], view["ballot"]["albumIds"],
                                                       view["limits"]["albumsPage"]))
        self.assertEqual([("Post", "Björk"), ("Arrival", "ABBA"), ("Waterloo", "ABBA")],
                         [(album["title"], album["artist"]) for album in view["ballot"]["albums"]])
        self.assertEqual({"campaignId", "albumIds", "updatedAt", "albums"}, set(view["ballot"]))
        self.assertIsNone(self.votes.campaign(self.alice, campaign.id).to_api()["ballot"])
        self.assertEqual(0, self.votes.campaign(self.alice, self.seeded[0].id).to_api()["albumCount"])

    def cover_requests(self, reply):
        """Remplace la réponse de getCoverArt ; renvoie la liste des (id, taille) demandés."""
        asked = []

        def answer(h, p):
            asked.append((p.get("id"), p.get("size")))
            reply(h)
        self.fake.api_getCoverArt = answer
        return asked

    def found_campaign(self):
        """Brouillon d'Arrival et Waterloo ajoutés en bloc : identifiant de pochette connu, aucune vignette en base."""
        campaign = self.votes.create(self.alice, FIELDS)
        self.votes.add_found(self.alice, campaign.id, {"genre": "Pop", "all": True})
        ids = {album.subsonic_id: album.id for album in self.repository.albums(campaign.id)}
        return campaign, [ids["al1"], ids["al2"]]

    def test_cover_fetched_on_demand_then_served_from_db(self):
        campaign, (arrival, waterloo) = self.found_campaign()
        self.assertIsNone(self.repository.cover(campaign.id, arrival))
        asked = self.cover_requests(lambda h: h.reply(200, PNG, "image/png; charset=binary"))
        self.assertEqual(PNG, self.votes.cover(self.alice, campaign.id, arrival))
        self.assertEqual(PNG, self.repository.cover(campaign.id, arrival))
        self.assertEqual(PNG, self.votes.cover(self.alice, campaign.id, arrival))
        self.assertEqual([("al1", "300")], asked)
        self.assertIsNone(self.repository.cover(campaign.id, waterloo))

    def test_cover_failure_or_non_image_returns_404_and_stores_nothing(self):
        campaign, (arrival, _) = self.found_campaign()
        failures = (lambda h: h.reply(500, b"panne", "text/plain"),
                    lambda h: h.reply(200, b"<html>pas une image</html>", "text/html"),
                    lambda h: h.reply(200, PNG, "application/octet-stream"),
                    lambda h: h.reply(200, b"", "image/png"),
                    lambda h: h.reply(200, b"x" * (COVER_MAX_BYTES + 1), "image/jpeg"))
        for index, failure in enumerate(failures):
            with self.subTest(failure=index):
                asked = self.cover_requests(failure)
                self.assertIsNone(self.votes.cover(self.alice, campaign.id, arrival))
                self.assertIsNone(self.repository.cover(campaign.id, arrival))
                self.assertEqual(1, len(asked))
        unreachable = AlbumVotes(self.repository, None, SubsonicServer("http://127.0.0.1:9"), clock=lambda: self.now)
        self.assertIsNone(unreachable.cover(self.alice, campaign.id, arrival))
        self.assertIsNone(self.repository.cover(campaign.id, arrival))
        biggest = b"y" * COVER_MAX_BYTES
        self.cover_requests(lambda h: h.reply(200, biggest, "image/jpeg"))      # nouvel essai à la visite suivante
        self.assertEqual(biggest, self.votes.cover(self.alice, campaign.id, arrival))
        self.fill(campaign.id, 1)                                                  # sans identifiant de pochette
        asked = self.cover_requests(lambda h: h.reply(200, PNG, "image/png"))
        [bare] = [album.id for album in self.repository.albums(campaign.id) if not album.cover_ref]
        self.assertIsNone(self.votes.cover(self.alice, campaign.id, bare))
        self.assertIsNone(self.votes.cover(self.bob, campaign.id, arrival))       # brouillon : admins seulement
        self.assertEqual([], asked)

    def test_add_album_keeps_no_thumbnail_that_is_not_an_image(self):
        self.cover_requests(lambda h: h.reply(200, b"<html></html>", "text/html"))
        campaign = self.votes.create(self.alice, FIELDS)
        album = self.votes.add_album(self.alice, campaign.id, "al1")
        self.assertIsNone(self.repository.cover(campaign.id, album.id))
        self.assertEqual("al1", album.cover_ref)

    def test_album_vote_error_is_a_400_with_its_code(self):
        reply = error_reply(AlbumVoteError("votes.already_open", campaign="Top 2025"))
        self.assertEqual(400, reply.status)
        self.assertIn(b'"votes.already_open"', reply.body)
        self.assertIn(b'"Top 2025"', reply.body)
        self.assertIn(b'"votes.not_open"', error_reply(AlbumVoteError("votes.not_open")).body)


if __name__ == "__main__":
    unittest.main()
