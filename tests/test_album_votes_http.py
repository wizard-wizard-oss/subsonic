"""Vote annuel d'albums : parcours HTTP réels (admin, votant, droits, protection CSRF)."""
from datetime import date, timedelta

from tests.fake_subsonic import PNG
from tests.webapp_support import WebAppTestCase

ADMIN_BODIES = (("/api/votes/admin/create", lambda c: {}),
                ("/api/votes/admin/update", lambda c: dict(id=c, title="Pirate")),
                ("/api/votes/admin/album/add", lambda c: dict(id=c, subsonicAlbumId="al1")),
                ("/api/votes/admin/album/remove", lambda c: dict(id=c, albumId=1)),
                ("/api/votes/admin/open", lambda c: dict(id=c)),
                ("/api/votes/admin/close", lambda c: dict(id=c)),
                ("/api/votes/admin/reopen", lambda c: dict(id=c, closesOn="2099-01-01")))


class AlbumVotesHttpTest(WebAppTestCase):
    def setUp(self):
        super().setUp()
        self.alice, self.bob = self.client("alice", "secret"), self.client("bob", "pw2")

    def create_open(self, visibility="on_close"):
        today = date.today()
        fields = dict(title="Top 2026", year=2026, topSize=3, opensOn=(today - timedelta(days=1)).isoformat(),
                      closesOn=(today + timedelta(days=30)).isoformat(), resultsVisibility=visibility)
        created = self.alice.post_json("/api/votes/admin/create", fields)
        self.assertEqual(created.status, 200, created.body)
        campaign = created.json()["id"]
        album_ids = []
        for subsonic_id in ("al1", "al2", "al3"):
            added = self.alice.post_json("/api/votes/admin/album/add", dict(id=campaign, subsonicAlbumId=subsonic_id))
            self.assertEqual(added.status, 200, added.body)
            album_ids.append(added.json()["id"])
        opened = self.alice.post_json("/api/votes/admin/open", dict(id=campaign))
        self.assertEqual((opened.status, opened.json()["state"]), (200, "open"))
        return campaign, album_ids

    def test_full_journey(self):
        campaign, albums = self.create_open()
        view = self.bob.get("/api/votes/campaign").json()
        self.assertEqual((view["campaign"]["id"], view["status"], len(view["albums"]), view["ballot"]),
                         (campaign, "open", 3, None))
        self.assertEqual(view["rankPoints"], [3, 2, 1])   # barème du serveur, jamais recalculé par la page
        self.assertEqual(self.bob.get("/api/votes/campaign?id=%d" % campaign).json()["campaign"]["id"], campaign)
        home = self.bob.get("/api/home/votes").json()
        self.assertEqual((home["kind"], len(home["candidates"])), ("vote", 3))
        first = self.bob.post_json("/api/votes/ballot", dict(campaignId=campaign, albumIds=albums))
        self.assertEqual(first.status, 200, first.body)
        self.assertEqual(first.json()["albumIds"], albums)
        again = self.bob.post_json("/api/votes/ballot", dict(campaignId=campaign, albumIds=albums[::-1]))
        self.assertEqual(again.json()["albumIds"], albums[::-1])
        self.assertEqual(self.bob.get("/api/home/votes").json()["kind"], "voted")
        cover = self.bob.get("/api/votes/cover?campaign=%d&album=%d" % (campaign, albums[0]))
        self.assertEqual((cover.status, cover.body, cover.headers["content-type"]), (200, PNG, "image/jpeg"))
        self.assertIn("max-age", cover.headers["cache-control"])
        self.assertEqual(self.bob.get("/api/votes/cover?campaign=%d&album=9999" % campaign).status, 404)
        closed = self.alice.post_json("/api/votes/admin/close", dict(id=campaign))
        self.assertEqual(closed.json()["state"], "closed")
        results = self.bob.get("/api/votes/results?id=%d" % campaign).json()
        self.assertEqual((results["visible"], results["voters"], results["standings"][0]["album"]["id"]),
                         (True, 1, albums[-1]))
        editions = self.bob.get("/api/votes/editions").json()
        self.assertEqual([c["id"] for c in editions["campaigns"]], [campaign])
        reopened = self.alice.post_json("/api/votes/admin/reopen",
                                        dict(id=campaign, closesOn=(date.today() + timedelta(days=5)).isoformat()))
        self.assertEqual(reopened.json()["state"], "open")
        self.assertEqual(self.alice.post_json("/api/votes/admin/album/remove", dict(id=campaign, albumId=albums[0])).status, 400)
        updated = self.alice.post_json("/api/votes/admin/update", dict(id=campaign, title="Top bis"))
        self.assertEqual(updated.json()["title"], "Top bis")

    def test_non_admin_cannot_call_admin_routes(self):
        campaign, albums = self.create_open()
        valid_create = dict(title="Pirate", year=2026, opensOn="2026-12-01", closesOn="2026-12-31")
        for path, body in ADMIN_BODIES:
            with self.subTest(path=path):
                sent = valid_create if path.endswith("/create") else body(campaign)
                self.assertEqual(self.bob.post_json(path, sent).status, 403)
        titles = [c["title"] for c in self.alice.get("/api/votes/editions").json()["campaigns"]]
        self.assertEqual(titles, ["Top 2026", "Meilleurs albums 2026"])   # + le brouillon de la migration 34

    def test_vote_without_csrf_header_refused(self):
        campaign, albums = self.create_open()
        refused = self.bob.post_json("/api/votes/ballot", dict(campaignId=campaign, albumIds=albums), csrf=False)
        self.assertEqual(refused.status, 403)
        self.assertIsNone(self.bob.get("/api/votes/campaign").json()["ballot"])

    def test_results_not_exposed_before_close(self):
        campaign, albums = self.create_open()
        self.bob.post_json("/api/votes/ballot", dict(campaignId=campaign, albumIds=albums))
        hidden = self.bob.get("/api/votes/results?id=%d" % campaign).json()
        self.assertEqual((hidden["visible"], hidden["voters"], hidden["standings"]), (False, 1, []))
        self.assertTrue(self.alice.get("/api/votes/results?id=%d" % campaign).json()["visible"])

    def test_invalid_ballot_is_a_400_with_a_code(self):
        campaign, albums = self.create_open()
        refused = self.bob.post_json("/api/votes/ballot", dict(campaignId=campaign, albumIds=albums[:2]))
        self.assertEqual(refused.status, 400)
        self.assertEqual(refused.json()["error"], "votes.ballot_incomplete")

    def test_no_campaign_gives_an_empty_view(self):
        view = self.bob.get("/api/votes/campaign").json()
        self.assertEqual((view["campaign"], view["rankPoints"]), (None, []))
        self.assertEqual(self.bob.get("/api/home/votes").json()["kind"], "none")

    def test_unauthenticated_gets_401(self):
        anonymous = self.client()
        for path in ("/api/votes/campaign", "/api/votes/editions", "/api/votes/results?id=1",
                     "/api/votes/cover?campaign=1&album=1", "/api/home/votes"):
            with self.subTest(path=path):
                self.assertEqual(anonymous.get(path).status, 401)
        for path in ["/api/votes/ballot"] + [path for path, _ in ADMIN_BODIES]:
            with self.subTest(path=path):
                self.assertEqual(anonymous.post_json(path, {}).status, 401)

    def test_out_of_range_and_loose_ids_are_a_4xx(self):
        campaign, albums = self.create_open()
        huge = 99999999999999999999   # au-delà des 64 bits de SQLite
        gets = ("/api/votes/campaign?id=%d" % huge, "/api/votes/results?id=%d" % huge, "/api/votes/results?id=abc",
                "/api/votes/editions?before=%d" % huge, "/api/votes/cover?campaign=%d&album=1" % huge,
                "/api/votes/cover?campaign=%d&album=%d" % (campaign, huge))
        for path in gets:
            with self.subTest(path=path):
                self.assertIn(self.bob.get(path).status, (400, 404))
        posts = ((self.bob, "/api/votes/ballot", dict(campaignId=huge, albumIds=[1])),
                 (self.bob, "/api/votes/ballot", dict(campaignId=campaign, albumIds=[huge] + albums[1:])),
                 (self.bob, "/api/votes/ballot", dict(campaignId=None, albumIds=albums)),
                 (self.bob, "/api/votes/ballot", dict(campaignId=campaign, albumIds="1,2,3")),
                 (self.bob, "/api/votes/ballot", dict(campaignId=str(campaign), albumIds=albums)),
                 (self.alice, "/api/votes/admin/open", dict(id=huge)),
                 (self.alice, "/api/votes/admin/update", dict(id=huge, title="Top")),
                 (self.alice, "/api/votes/admin/close", dict(id=None)))
        for client, path, body in posts:
            with self.subTest(path=path, body=body):
                status = client.post_json(path, body).status
                self.assertTrue(400 <= status < 500, status)
        draft = self.alice.post_json("/api/votes/admin/create", dict(title="Brouillon", year=2027, opensOn="2027-12-01",
                                                                     closesOn="2027-12-31")).json()["id"]
        self.alice.post_json("/api/votes/admin/album/add", dict(id=draft, subsonicAlbumId="al1"))
        removed = self.alice.post_json("/api/votes/admin/album/remove", dict(id=draft, albumId=huge))
        self.assertEqual((removed.status, removed.json()), (200, {"removed": False}))
        self.assertIsNone(self.bob.get("/api/votes/campaign").json()["ballot"])
