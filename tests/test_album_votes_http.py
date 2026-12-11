"""Vote annuel d'albums : parcours HTTP réels (admin, votant, droits, protection CSRF)."""
from datetime import date, timedelta
from unittest.mock import patch

from pimedia.shared.providers.metadata import ProviderUnavailable
from pimedia.shared.providers.deezer import DeezerTrack
from pimedia.webapp.album_votes.entities import AlbumDraftRow
from tests.fake_subsonic import PNG
from tests.webapp_support import WebAppTestCase

ADMIN_BODIES = (("/api/votes/admin/create", lambda c: {}),
                ("/api/votes/admin/update", lambda c: dict(id=c, title="Pirate")),
                ("/api/votes/admin/album/add", lambda c: dict(id=c, subsonicAlbumId="al1")),
                ("/api/votes/admin/album/remove", lambda c: dict(id=c, albumId=1)),
                ("/api/votes/admin/open", lambda c: dict(id=c)),
                ("/api/votes/admin/close", lambda c: dict(id=c)),
                ("/api/votes/admin/reopen", lambda c: dict(id=c, closesOn="2099-01-01")))


class VotesCase(WebAppTestCase):
    """alice (admin) et bob connectés ; `create_open` : campagne ouverte de trois albums."""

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


class AlbumVotesHttpTest(VotesCase):
    def test_full_journey(self):
        campaign, albums = self.create_open()
        view = self.bob.get("/api/votes/campaign").json()
        self.assertEqual((view["campaign"]["id"], view["status"], view["albumCount"], view["ballot"]),
                         (campaign, "open", 3, None))
        self.assertNotIn("albums", view)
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

    def test_album_playback_uses_deezer_then_subsonic_and_only_visible_candidates(self):
        campaign, albums = self.create_open()
        path = "/api/votes/album-song?campaign=%d&album=%d" % (campaign, albums[0])
        original = self.subsonic._song
        self.subsonic._song = lambda identity, album: dict(original(identity, album),
                                                          playCount=100 if identity == "s1" else 1)
        with patch.object(self.app.deezer, "album_tracks", return_value=(
                DeezerTrack("Knowing Me", "ABBA", rank=100), DeezerTrack("Dancing Queen", "ABBA", rank=1))) as lookup:
            response = self.bob.get(path)
            self.assertEqual(response.status, 200, response.body)
            self.assertEqual(response.json()["song"]["title"], "Knowing Me")
            self.assertEqual(response.json()["selection"], "deezer")
            lookup.assert_called_once_with("ABBA", "Arrival")
            lookup.side_effect = ProviderUnavailable("deezer.unavailable")
            fallback = self.bob.get(path).json()
            self.assertEqual((fallback["song"]["title"], fallback["selection"]), ("Dancing Queen", "subsonic"))
            self.assertEqual(self.bob.get("/api/votes/album-song?campaign=%d&album=99999" % campaign).status, 400)
            draft = self.app.album_votes.create(self.app.users.by_name("alice"), dict(
                title="Hidden", year=2026, topSize=3, opensOn="2099-01-01", closesOn="2099-12-31"))
            self.assertEqual(self.bob.get("/api/votes/album-song?campaign=%d&album=%d" % (draft.id, albums[0])).status, 400)
            self.app.users.save_roles(self.app.users.by_name("bob").id, ())
            self.assertEqual(self.bob.get(path).status, 403)
        self.assertIsNone(self.bob.get("/api/votes/campaign?id=%d" % campaign).json()["ballot"])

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


class AlbumVotesPagesHttpTest(VotesCase):
    """Albums par pages, pochettes à la demande et recherche d'albums de l'admin."""

    def setUp(self):
        super().setUp()
        self.campaign, self.albums = self.create_open()

    def bulk(self, count):
        rows = [AlbumDraftRow("x%d" % i, "Album %d" % i, "Artiste", 2026, "", "artiste %03d" % i, "album%d" % i)
                for i in range(count)]
        self.app.album_votes.repository.add_albums_bulk(self.campaign, rows)

    def test_bulk_campaign_of_120_albums_reads_in_3_pages_of_48(self):
        self.bulk(117)
        pages = [self.bob.get("/api/votes/albums?campaign=%d&offset=%d" % (self.campaign, offset)).json()
                 for offset in (0, 48, 96)]
        self.assertEqual([(48, 120, 48, offset) for offset in (0, 48)] + [(24, 120, 48, 96)],
                         [(len(p["albums"]), p["total"], p["pageSize"], p["offset"]) for p in pages])
        self.assertEqual(120, len({album["id"] for page in pages for album in page["albums"]}))
        self.assertEqual(pages[0], self.bob.get("/api/votes/albums?campaign=%d" % self.campaign).json())
        searched = self.bob.get("/api/votes/albums?campaign=%d&q=bj%%C3%%96rk" % self.campaign).json()
        self.assertEqual((["Post"], 1), ([a["title"] for a in searched["albums"]], searched["total"]))
        chosen = self.bob.get("/api/votes/albums?campaign=%d&ids=%d,%d" % (self.campaign, self.albums[2],
                                                                           self.albums[0])).json()
        self.assertEqual(sorted(self.albums[::2]), [album["id"] for album in chosen["albums"]])
        view = self.bob.get("/api/votes/campaign").json()
        self.assertEqual((120, 48), (view["albumCount"], view["limits"]["albumsPage"]))

    def test_cover_copied_on_first_request_404_on_failure(self):
        draft = self.alice.post_json("/api/votes/admin/create", dict(title="Brouillon", year=2027, opensOn="2027-12-01",
                                                                     closesOn="2027-12-31")).json()["id"]
        added = self.alice.post_json("/api/votes/admin/add-found", dict(id=draft, genre="Pop", ids=["al1"]))
        self.assertEqual((added.status, added.json()), (200, {"added": 1, "already": 0, "totalAlbums": 1}))
        album = self.alice.get("/api/votes/albums?campaign=%d" % draft).json()["albums"][0]
        self.assertTrue(album["hasCover"])
        cover = "/api/votes/cover?campaign=%d&album=%d" % (draft, album["id"])
        self.subsonic.api_getCoverArt = lambda h, p: h.reply(200, b"<html></html>", "text/html")
        self.assertEqual(self.alice.get(cover).status, 404)
        calls = self.subsonic.calls["getCoverArt"]
        del self.subsonic.api_getCoverArt                       # retour de la vraie pochette du faux Subsonic
        self.assertEqual((200, PNG), (self.alice.get(cover).status, self.alice.get(cover).body))
        self.assertEqual(calls + 1, self.subsonic.calls["getCoverArt"])
        self.assertEqual(self.bob.get(cover).status, 404)       # brouillon : admins seulement

    def test_admin_find_genres_and_add_found(self):
        genres = self.alice.get("/api/votes/admin/genres")
        self.assertEqual((genres.status, sorted(genres.json()["genres"])), (200, ["Electronic", "Pop"]))
        found = self.alice.get("/api/votes/admin/find?campaign=%d&genre=Pop&offset=0" % self.campaign).json()
        self.assertEqual((2, 0, 50, False), (found["total"], found["offset"], found["pageSize"], found["truncated"]))
        self.assertEqual([True, True], [album["inCampaign"] for album in found["albums"]])
        years = self.alice.get("/api/votes/admin/find?campaign=%d&yearFrom=1990&yearTo=1999&q=post"
                               % self.campaign).json()
        self.assertEqual(["al3"], [album["subsonicId"] for album in years["albums"]])
        added = self.alice.post_json("/api/votes/admin/add-found", dict(id=self.campaign, genre="Pop", all=True))
        self.assertEqual(added.json(), {"added": 0, "already": 2, "totalAlbums": 3})

    def test_new_routes_need_a_session_and_admin_routes_an_admin(self):
        anonymous = self.client()
        reads = ("/api/votes/albums?campaign=%d" % self.campaign, "/api/votes/admin/genres",
                 "/api/votes/admin/find?campaign=%d&genre=Pop" % self.campaign)
        for path in reads:
            with self.subTest(path=path):
                self.assertEqual(anonymous.get(path).status, 401)
        add = dict(id=self.campaign, genre="Pop", all=True)
        self.assertEqual(anonymous.post_json("/api/votes/admin/add-found", add).status, 401)
        for path in reads[1:]:
            with self.subTest(path=path):
                self.assertEqual(self.bob.get(path).status, 403)
        self.assertEqual(self.bob.post_json("/api/votes/admin/add-found", add).status, 403)
        self.assertEqual(self.bob.post_json("/api/votes/admin/add-found", add, csrf=False).status, 403)
        self.assertEqual(self.bob.get(reads[0]).status, 200)

    def test_empty_ids_parameter_means_an_empty_list_not_page_mode(self):
        base = "/api/votes/albums?campaign=%d" % self.campaign
        empty = self.bob.get(base + "&ids=").json()
        self.assertEqual(([], 0, 0), (empty["albums"], empty["total"], empty["offset"]))
        self.assertEqual(3, len(self.bob.get(base).json()["albums"]))

    def test_results_are_paged_and_offset_is_strict(self):
        self.bulk(37)
        self.alice.post_json("/api/votes/admin/close", dict(id=self.campaign))
        base = "/api/votes/results?id=%d" % self.campaign
        first, last = self.bob.get(base).json(), self.bob.get(base + "&offset=20").json()
        self.assertEqual((40, 0, 20, 20), (first["total"], first["offset"], first["pageSize"], len(first["standings"])))
        self.assertEqual((20, 20, 21), (len(last["standings"]), last["offset"], last["standings"][0]["rank"]))
        for path in (base + "&offset=abc", base + "&offset=-1", base + "&offset=41", base + "&offset=%C2%B2",
                     base + "&offset=1.5"):
            with self.subTest(path=path):
                self.assertEqual(400, self.bob.get(path).status)

    def test_hidden_results_show_no_standings_whatever_the_offset(self):
        self.bob.post_json("/api/votes/ballot", dict(campaignId=self.campaign, albumIds=self.albums))
        for offset in (0, 1, 10 ** 12):
            hidden = self.bob.get("/api/votes/results?id=%d&offset=%d" % (self.campaign, offset)).json()
            self.assertEqual((False, []), (hidden["visible"], hidden["standings"]))

    def test_home_vote_row_has_album_count(self):
        self.bulk(57)
        home = self.bob.get("/api/home/votes").json()
        self.assertEqual(("vote", 30, 60), (home["kind"], len(home["candidates"]), home["albumCount"]))

    def test_invalid_integers_are_a_400_never_a_500(self):
        base = "/api/votes/albums?campaign=%d" % self.campaign
        find = "/api/votes/admin/find?campaign=%d&genre=Pop" % self.campaign
        paths = ("/api/votes/albums?campaign=abc", "/api/votes/albums", base + "&offset=abc", base + "&offset=-1",
                 base + "&offset=4", base + "&offset=%C2%B2", base + "&offset=1.5", base + "&ids=1,x",
                 base + "&ids=,", base + "&ids=1,2,3,4", base + "&ids=99999999999999999999",
                 base + "&q=" + "x" * 101, find + "&offset=abc", find + "&offset=-1", find + "&offset=1001",
                 "/api/votes/admin/find?campaign=abc&genre=Pop", "/api/votes/admin/find?campaign=%d" % self.campaign,
                 find + "&yearFrom=%C2%B2", find + "&yearFrom=1990&yearTo=abc")
        for path in paths:
            with self.subTest(path=path):
                self.assertEqual(self.alice.get(path).status, 400)
        self.assertEqual(self.alice.get(find + "&yearFrom=%C2%B2").json()["error"], "votes.year_invalid")
        bodies = (dict(id=self.campaign, yearFrom="²", all=True), dict(id="abc", genre="Pop", all=True),
                  dict(id=self.campaign, genre="Pop", ids="al1"), dict(id=self.campaign, genre="Pop"), [])
        for body in bodies:
            with self.subTest(body=body):
                self.assertEqual(self.alice.post_json("/api/votes/admin/add-found", body).status, 400)
        refused = self.alice.post_json("/api/votes/admin/add-found", bodies[0]).json()
        self.assertEqual(refused["error"], "votes.year_invalid")

    def test_add_found_accepts_a_full_selection(self):
        ids = ["al%d-%s" % (n, "x" * 40) for n in range(1000)] + ["al1"]
        added = self.alice.post_json("/api/votes/admin/add-found", dict(id=self.campaign, genre="Pop", ids=ids[-1000:]))
        self.assertEqual((added.status, added.json()["already"]), (200, 1))
