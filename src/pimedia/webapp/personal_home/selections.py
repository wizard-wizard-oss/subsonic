"""Deux points de départ distincts et deux familles issues des signaux personnels."""
from collections import defaultdict

from .entities import Album, HomeSelection, PERSONAL_ROWS, SelectionPlan
from .families import family_of

STYLE_SOURCES = ("history", "favorites", "uploads", "queue")


def starting_albums(signals):
    chosen, families = [], set()
    for signal in signals:
        family = family_of(signal.seed.genre)
        if chosen and (not family or not families or family in families):
            continue
        chosen.append(signal)
        if family:
            families.add(family)
        if len(chosen) == PERSONAL_ROWS:
            break
    return chosen


def favorite_families(signals):
    scores, seen = defaultdict(lambda: [0] * len(STYLE_SOURCES)), set()
    for signal in signals:
        family = family_of(signal.seed.genre)
        identity = signal.basis, signal.seed.album_id or signal.seed.id
        if not family or signal.basis not in STYLE_SOURCES or signal.basis != "history" and identity in seen:
            continue
        seen.add(identity)
        scores[family][STYLE_SOURCES.index(signal.basis)] += signal.plays
    return sorted(scores, key=lambda family: scores[family], reverse=True)[:PERSONAL_ROWS]


class HomeSelections:
    def __init__(self, catalog, sources):
        self.catalog, self.sources = catalog, sources

    def build(self, user):
        signals = self.sources.signals(user)
        if not signals:
            return SelectionPlan()
        starts = starting_albums(signals)
        excluded = [Album(s.seed.album_id, s.seed.album, s.seed.artist) for s in starts if s.seed.album_id]
        rows = self._related(user, starts, excluded)
        for family in favorite_families(signals):
            albums = self.catalog.family_albums(user, family, tuple(excluded))
            if albums:
                rows.append(HomeSelection("style", albums, family=family))
                excluded.extend(albums)
        return SelectionPlan(signals[0].basis, signals[0].seed, tuple(rows))

    def _related(self, user, starts, excluded):
        rows = []
        for signal in starts:
            albums = self.catalog.related(user, signal.seed, tuple(excluded))
            if albums:
                rows.append(HomeSelection(signal.basis, albums, signal.seed))
                excluded.extend(albums)
        return rows
