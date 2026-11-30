"""Votes annuels d'albums : états, points et classement (fonctions pures)."""
import unittest
from datetime import date

from pimedia.webapp.album_votes import entities
from pimedia.webapp.album_votes.rules import Standing, effective_status, points, rank_standings, today_in_paris


def album(album_id, artist="Artiste", title="T"):
    return entities.CampaignAlbum(album_id, 1, f"s{album_id}", title, artist, 2026, False)


class EffectiveStatusTest(unittest.TestCase):
    def test_draft_never_opens_by_itself(self):
        self.assertEqual("draft", effective_status("draft", "2026-01-01", "2026-12-31", date(2026, 6, 1)))

    def test_open_follows_whole_days(self):
        args = ("open", "2026-12-01", "2026-12-31")
        self.assertEqual("upcoming", effective_status(*args, date(2026, 11, 30)))
        self.assertEqual("open", effective_status(*args, date(2026, 12, 1)))
        self.assertEqual("open", effective_status(*args, date(2026, 12, 31)))
        self.assertEqual("closed", effective_status(*args, date(2027, 1, 1)))

    def test_closed_stays_closed(self):
        self.assertEqual("closed", effective_status("closed", "2026-12-01", "2026-12-31", date(2026, 12, 15)))

    def test_states_constant(self):
        self.assertEqual(("draft", "open", "closed"), entities.STATES)


class PointsTest(unittest.TestCase):
    def test_points(self):
        self.assertEqual(5, points(5, 1))
        self.assertEqual(1, points(5, 5))
        self.assertEqual(2, points(3, 2))


class RankStandingsTest(unittest.TestCase):
    def ids(self, standings):
        return [s.album_id for s in standings]

    def test_points_and_rank_counts(self):
        albums = [album(1), album(2)]
        picks = [(10, 1, 1), (10, 2, 2), (11, 1, 2), (11, 2, 1)]
        result = rank_standings(albums, picks, 3)
        by_id = {s.album_id: s for s in result}
        self.assertEqual(Standing(1, 5, (1, 1, 0), 2), by_id[1])
        self.assertEqual(Standing(2, 5, (1, 1, 0), 2), by_id[2])

    def test_album_without_vote_has_zero_points(self):
        result = rank_standings([album(1), album(2)], [(10, 1, 1)], 3)
        self.assertEqual([1, 2], self.ids(result))
        self.assertEqual(Standing(2, 0, (0, 0, 0), 0), result[1])

    def test_tie_broken_by_first_places(self):
        # A : 3 + 1 = 4 points (un n°1) ; B : 2 + 2 = 4 points (aucun n°1)
        albums = [album(1, "Zed"), album(2, "Abel")]
        picks = [(10, 1, 1), (11, 3, 1), (10, 2, 2), (11, 2, 2)]
        self.assertEqual([1, 2], self.ids(rank_standings(albums, picks, 3)))

    def test_tie_on_voters(self):
        # N=10 : A reçoit deux n°9 (2+2 = 4 pts), B un n°7 (4 pts) ; aucun n°1 ; A a plus de votants
        albums = [album(2, "Abel"), album(1, "Zed")]
        picks = [(10, 9, 1), (11, 9, 1), (12, 7, 2)]
        self.assertEqual([1, 2], self.ids(rank_standings(albums, picks, 10)))

    def test_tie_then_artist_with_normalize(self):
        albums = [album(1, "Zed"), album(2, "Éloïse")]
        self.assertEqual([2, 1], self.ids(rank_standings(albums, [], 5)))

    def test_same_artist_ordered_by_id(self):
        albums = [album(2, "Abel"), album(1, "Abel")]
        self.assertEqual([1, 2], self.ids(rank_standings(albums, [], 5)))


class TodayInParisTest(unittest.TestCase):
    def test_late_utc_is_next_day_in_paris(self):
        # 2026-12-30 23:30 UTC = 2026-12-31 00:30 à Paris (UTC+1)
        epoch = 1798673400
        self.assertEqual(date(2026, 12, 31), today_in_paris(lambda: epoch))

    def test_summer_time(self):
        # 2026-06-30 22:30 UTC = 2026-07-01 00:30 à Paris (UTC+2)
        self.assertEqual(date(2026, 7, 1), today_in_paris(lambda: 1782858600))


if __name__ == "__main__":
    unittest.main()
