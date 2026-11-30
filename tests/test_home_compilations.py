"""Accueil : compilations au hasard tirées du dossier « Compilations », d'abord dans les styles écoutés."""
import random
import unittest

from pimedia.webapp.personal_home.compilations import HomeCompilations
from pimedia.webapp.personal_home.entities import COMPILATION_COUNT, Seed, TasteSignal
from pimedia.webapp.personal_home.families import family_of
from tests.webapp_support import WebAppTestCase


def card(number, genre):
    return {"id": "fc%d" % number, "name": "Comp %d" % number, "genre": genre, "coverId": ""}


class FakeFolders:
    def __init__(self, cards):
        self.cards, self.covered = cards, []

    def child_albums(self, user, folder_id):
        assert folder_id == "fcomp"
        return [dict(album) for album in self.cards]

    def fill_covers(self, user, albums):
        self.covered = [album["id"] for album in albums]
        for album in albums:
            album["coverId"] = "cover-" + album["id"]


class FakeIndexes:
    def __init__(self, *names):
        self.names = names

    def for_user(self, user):
        return [{"letter": "C", "artists": [{"id": "f" + name[:4].lower(), "name": name} for name in self.names]}]


class FakeSources:
    def __init__(self, *genres):
        self.genres, self.calls = genres, 0

    def signals(self, user):
        self.calls += 1
        return tuple(TasteSignal(Seed("s%d" % i, "", "", "", "a%d" % i, "", genre, ""), "history", 3)
                     for i, genre in enumerate(self.genres))


class User:
    id = 1


def service(cards, sources=None, folder_name="Compilations", indexes=None, seed=7):
    folders = FakeFolders(cards)
    return HomeCompilations(folders, indexes or FakeIndexes("ABBA", "Compilations"), sources or FakeSources(),
                            folder_name, rng=random.Random(seed)), folders


class HomeCompilationsTest(unittest.TestCase):
    def test_listened_styles_come_first_with_some_surprise(self):
        cards = [card(i, "Stoner Rock") for i in range(30)] + [card(100 + i, "Bebop") for i in range(30)]
        compilations, _ = service(cards, FakeSources("Hard Rock", "Hard Rock"))
        pick = compilations.pick(User())
        families = [family_of(album["genre"]) for album in pick.albums]
        self.assertEqual(len(pick.albums), COMPILATION_COUNT)
        self.assertEqual(families.count("rock"), 13)                 # deux tiers dans les styles écoutés
        self.assertEqual(families.count("jazz"), 7)                 # le reste au hasard
        self.assertEqual(pick.to_api()["families"], ["rock"])

    def test_without_listening_the_draw_is_plain_random(self):
        cards = [card(i, "Bebop") for i in range(40)]
        pick = service(cards)[0].pick(User())
        self.assertEqual(len({album["id"] for album in pick.albums}), COMPILATION_COUNT)
        self.assertEqual(pick.to_api()["families"], [])

    def test_two_draws_differ(self):
        compilations, _ = service([card(i, "") for i in range(60)])
        first, second = compilations.pick(User()), compilations.pick(User())
        self.assertNotEqual([a["id"] for a in first.albums], [a["id"] for a in second.albums])

    def test_a_small_folder_gives_all_its_albums(self):
        pick = service([card(i, "Pop") for i in range(5)])[0].pick(User())
        self.assertEqual(sorted(a["id"] for a in pick.albums), ["fc0", "fc1", "fc2", "fc3", "fc4"])

    def test_only_the_chosen_albums_look_for_their_cover(self):
        compilations, folders = service([card(i, "") for i in range(50)])
        pick = compilations.pick(User())
        self.assertEqual(folders.covered, [album["id"] for album in pick.albums])
        self.assertTrue(all(album["coverId"] for album in pick.albums))

    def test_folder_name_uses_the_common_comparison(self):
        compilations, _ = service([card(1, "")], folder_name="COMPILATIONS", indexes=FakeIndexes("compilations"))
        pick = compilations.pick(User())
        self.assertEqual(pick.to_api()["folderId"], "fcomp")
        self.assertTrue(pick.available)

    def test_no_folder_means_no_row(self):
        for name, indexes in (("Compilations", FakeIndexes("ABBA")), ("", FakeIndexes("Compilations"))):
            pick = service([card(1, "")], folder_name=name, indexes=indexes)[0].pick(User())
            self.assertEqual(pick.to_api(), {"available": False, "folderId": "", "albums": [], "families": []})

    def test_tastes_are_read_once_for_several_draws(self):
        sources = FakeSources("Hard Rock")
        compilations, _ = service([card(i, "Rock") for i in range(20)], sources)
        compilations.pick(User())
        compilations.pick(User())
        self.assertEqual(sources.calls, 1)


class HomeCompilationsHttpTest(WebAppTestCase):
    def add_compilations(self, count):
        self.subsonic.indexes.append({"name": "C", "artist": [{"id": "dir-comp", "name": "Compilations"}]})
        self.subsonic.scan()
        self.app.artist_indexes.refresh()
        real = self.subsonic._folder
        children = [{"id": "dir-c%d" % i, "isDir": True, "title": "Comp %d" % i, "parent": "dir-comp",
                     "genre": "Funk", "coverArt": "c%d" % i} for i in range(count)]
        self.subsonic._folder = lambda folder_id, user: {"id": "dir-comp", "name": "Compilations", "child": children} \
            if folder_id == "dir-comp" else real(folder_id, user)

    def test_random_compilations_from_the_folder(self):
        bob = self.client("bob", "pw2")
        bob.get("/api/artists")
        self.add_compilations(30)
        answer = bob.get("/api/home/compilations").json()
        self.assertTrue(answer["available"])
        self.assertEqual(answer["folderId"], "fdir-comp")
        self.assertEqual(len(answer["albums"]), COMPILATION_COUNT)
        self.assertTrue(all(a["id"].startswith("fdir-c") and a["artistId"] == "fdir-comp" for a in answer["albums"]))

    def test_without_the_folder_the_row_is_hidden(self):
        answer = self.client("bob", "pw2").get("/api/home/compilations").json()
        self.assertEqual((answer["available"], answer["albums"]), (False, []))

    def test_needs_a_session(self):
        self.assertEqual(self.client().get("/api/home/compilations").status, 401)


if __name__ == "__main__":
    unittest.main()
