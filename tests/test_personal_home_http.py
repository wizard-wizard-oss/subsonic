"""Parcours HTTP réels : compte, CSRF, reprise et favoris personnels."""
from tests.webapp_support import WebAppTestCase


class PersonalHomeHttpTest(WebAppTestCase):
    def setUp(self):
        super().setUp()
        # Le faux Subsonic historique contient des favoris par dossiers d'illustration.
        self.subsonic.api_getStarred = lambda h, p: h.reply_json({"starred": {}})

    def test_history_is_private_idempotent_and_independent_of_scrobbling(self):
        alice, bob = self.client("alice", "secret"), self.client("bob", "pw2")
        body = dict(id="s1", requestId="a" * 32)
        self.assertEqual(self.client().post_json("/api/listening/history", body).status, 401)
        self.assertEqual(alice.post_json("/api/listening/history", body, csrf=False).status, 403)
        first = alice.post_json("/api/listening/history", body)
        self.assertEqual(first.status, 200)
        self.assertEqual(alice.post_json("/api/listening/history", body).json(), first.json())
        self.assertEqual(self.app.listening_history.page(self.app.users.by_name("bob")).entries, ())
        self.assertEqual(self.subsonic.scrobbles, [])
        mine = alice.get("/api/home/selections").json()
        self.assertEqual(mine["basis"], "history")
        self.assertEqual(mine["seed"]["id"], "s1")
        self.assertNotEqual(bob.get("/api/home/selections").json()["basis"], "history")

    def test_collective_recent_albums_use_only_confirmed_listens(self):
        alice, bob = self.client("alice", "secret"), self.client("bob", "pw2")
        self.assertEqual(alice.post_json("/api/listening/history", dict(id="s1",requestId="a"*32)).status, 200)
        self.assertEqual(bob.post_json("/api/listening/history", dict(id="s4",requestId="b"*32)).status, 200)
        self.assertEqual(bob.get("/api/stream?id=s3").status, 200)
        self.assertEqual(alice.post_json("/api/chat/post", {"topic":"album:al1","body":"Un classique"}).status, 200)
        for client in (alice,bob):
            response = client.get("/api/albums/recent")
            self.assertEqual(response.status, 200)
            self.assertEqual([album["id"] for album in response.json()["recent"]], ["al3","al1"])
            self.assertEqual(response.json()["recent"][1]["comments"], 1)
            self.assertIsNone(response.json()["nextBefore"])
        self.assertEqual([album["id"] for album in alice.get("/api/home/personal").json()["recent"]], ["al1"])
        self.assertEqual(self.client().get("/api/albums/recent").status, 401)
        self.assertEqual(alice.get("/api/albums/recent?before=bad").status, 400)

    def test_current_queue_song_is_used_without_creating_a_listen(self):
        alice = self.client("alice", "secret")
        alice.post_json("/api/play-queue/save", dict(ids=["s1", "s4"], current="s4", position=42))
        page = alice.get("/api/home/selections").json()
        self.assertEqual((page["basis"], page["seed"]["id"]), ("queue", "s4"))
        self.assertEqual(alice.get("/api/home/personal").json()["recent"], [])
        self.assertEqual(self.app.listening_history.page(self.app.users.by_name("alice")).entries, ())

    def test_a_queue_without_a_current_track_does_not_imply_a_listen(self):
        alice = self.client("alice", "secret")
        self.subsonic.play_queues["alice"] = dict(ids=["s1", "s4"], current="", position=0)
        self.assertEqual(alice.get("/api/home/selections").json()["basis"], "newest")

    def test_favorites_and_blank_account_use_distinct_sources(self):
        alice, bob = self.client("alice", "secret"), self.client("bob", "pw2")
        original = self.subsonic.api_getStarred2
        self.subsonic.api_getStarred2 = lambda h, p: original(h, p) if p["u"] == "alice" else h.reply_json({"starred2": {}})
        self.assertEqual(alice.get("/api/home/selections").json()["basis"], "newest")
        alice.post_json("/api/favorite", dict(kind="song", id="s1", on=True))
        page = alice.get("/api/home/selections").json()
        self.assertEqual(page["basis"], "favorites")
        self.assertEqual(page["seed"]["id"], "s1")
        self.assertNotEqual(bob.get("/api/home/selections").json()["basis"], "favorites")

    def test_reopening_the_home_reuses_the_account_tastes_without_rereading_favorites(self):
        alice = self.client("alice", "secret")
        reads, original = [], self.subsonic.api_getStarred2
        self.subsonic.api_getStarred2 = lambda h, p: reads.append(p["u"]) or original(h, p)
        first = alice.get("/api/home/selections").json()
        alice.get("/api/home/compilations")
        self.assertEqual(alice.get("/api/home/selections").json(), first)
        self.assertEqual(reads, ["alice"])

    def test_tag_writes_forget_the_kept_folder_identities(self):
        self.app.folders.identities.get(("tagged-song", "alice", "10"), lambda: {"albumId": "old"})
        self.app.personal_home.catalog.songs.get(("song", 1, "s1"), lambda: "old")
        self.app._refresh_tags()
        self.assertEqual(self.app.personal_home.catalog.songs.get(("song", 1, "s1"), lambda: "new"), "new")
        self.assertEqual(self.app.folders.identities.get(("tagged-song", "alice", "10"), lambda: {"albumId": "new"}),
                         {"albumId": "new"})

    def test_a_listen_reaches_the_kept_selections_without_waiting_for_their_expiry(self):
        import time
        alice = self.client("alice", "secret")
        self.assertEqual(alice.get("/api/home/selections").json()["basis"], "newest")
        alice.post_json("/api/listening/history", dict(id="s1", requestId="e" * 32))
        deadline, basis = time.time() + 5, None
        while time.time() < deadline and basis != "history":
            basis = alice.get("/api/home/selections").json()["basis"]
            time.sleep(0.05)
        self.assertEqual(basis, "history")

    def test_invalid_reference_and_cursor_do_not_write_history(self):
        alice = self.client("alice", "secret")
        self.assertEqual(alice.post_json("/api/listening/history", dict(id="../s1", requestId="a" * 32)).status, 400)
        self.assertEqual(alice.post_json("/api/listening/history", dict(id="missing", requestId="a" * 32)).status, 404)
        self.assertEqual(alice.get("/api/home/personal?before=-1").status, 400)
        self.assertEqual(alice.get("/api/home/personal?before=bad").status, 400)
        self.assertEqual(self.client().get("/api/home/selections").status, 401)

    def test_uploaded_albums_supply_a_personal_start_without_history_or_favorites(self):
        alice, bob = self.client("alice", "secret"), self.client("bob", "pw2")
        owner = self.app.users.by_name("alice")
        result = dict(files=2, skipped=0, placed=["ABBA/Arrival"], waiting=[])
        self.app.uploads.history.add(owner, "album.zip", 100, result, 100, self.app.uploads.library_key)
        mine = alice.get("/api/home/selections").json()
        self.assertEqual(mine["basis"], "uploads")
        self.assertEqual(mine["seed"]["album"], "Arrival")
        self.assertEqual(mine["selections"][0]["kind"], "uploads")
        self.assertEqual(alice.get("/api/home/personal").json()["recent"], [])
        self.assertEqual(bob.get("/api/home/selections").json()["basis"], "newest")

    def test_upload_origins_are_paginated_and_scoped_to_account_and_music_root(self):
        self.client("alice", "secret")
        self.client("bob", "pw2")
        alice, bob = (self.app.users.by_name(name) for name in ("alice", "bob"))
        repository = self.app.uploads.history
        def add(user, path, library):
            repository.add(user, "album.zip", 10, dict(files=1, skipped=0, placed=[path], waiting=[]), 100, library)
        add(alice, "A/One", "root")
        add(alice, "B/Two", "root")
        add(bob, "C/Three", "root")
        add(alice, "D/Four", "another-root")
        first = repository.user_origins(alice.id, "root", 1)
        second = repository.user_origins(alice.id, "root", 1, offset=1)
        self.assertEqual(([entry.path for entry in first], [entry.path for entry in second]),
                         (["B/Two"], ["A/One"]))
        self.assertEqual(repository.user_origins(alice.id, "root", 1, offset=2), ())

    def test_selection_pages_reach_the_end_without_repeating_any_other_row(self):
        from pimedia.webapp.personal_home.entities import PAGE_SIZE
        alice = self.client("alice", "secret")
        items = [dict(id="extra-%s" % i, name="Album %s" % i, artist="Band %s" % i,
                      artistId="ar-%s" % i) for i in range(75)]
        self.app.library.genres = lambda user: [dict(name="Pop", albums=len(items))]
        from pimedia.webapp.artist_similarities.entities import SimilarArtistsPage
        self.app.library.similar_artists = lambda *args: SimilarArtistsPage()
        self.app.library.albums = lambda user, kind, genre, page: dict(
            albums=items[page * 40:(page + 1) * 40], hasMore=(page + 1) * 40 < len(items))
        alice.post_json("/api/listening/history", dict(id="s1", requestId="d" * 32))
        home = alice.get("/api/home/selections").json()
        row = next(row for row in home["selections"] if row["kind"] == "style")
        ids = [album["id"] for row in home["selections"] for album in row["albums"]]
        excluded, artists = set(home["selectionExclusions"]), set(row["artistKeys"])
        after = row["next"]
        self.assertIsNotNone(after)
        while after:
            body = dict(after=after, excluded=list(excluded), artists=list(artists))
            response = alice.post_json("/api/home/selection", body)
            self.assertEqual(response.status, 200)
            page = response.json()
            self.assertEqual(alice.post_json("/api/home/selection", body).json(), page)
            self.assertLessEqual(len(page["albums"]), PAGE_SIZE)
            ids.extend(album["id"] for album in page["albums"])
            excluded.update(page["albumKeys"])
            artists.update(page["artistKeys"])
            after = page["next"]
        self.assertEqual(len(ids), len(items))
        self.assertEqual(len(ids), len(set(ids)))

    def test_selection_paging_and_refresh_require_authentication_csrf_and_valid_inputs(self):
        alice = self.client("alice", "secret")
        body = dict(family="metal", refresh="a" * 32, excluded=[], artists=[])
        self.assertEqual(self.client().post_json("/api/home/selection", body).status, 401)
        self.assertEqual(alice.post_json("/api/home/selection", body, csrf=False).status, 403)
        self.assertEqual(alice.post_json("/api/home/selection", body).status, 200)
        self.assertEqual(alice.post_json("/api/home/selection", dict(after={})).status, 400)
        for family, refresh in (("invalid", "a" * 32), ("metal", "oops")):
            self.assertEqual(alice.post_json("/api/home/selection", dict(family=family, refresh=refresh)).status, 400)
