"""Deux points de départ distincts et deux familles issues des signaux personnels."""
from collections import defaultdict
import time

from .entities import Album, HomeSelection, PERSONAL_ROWS, ROTATION_SECONDS, SelectionPlan
from .families import family_of
from .pagination import selection_request
from .selection import album_keys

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
    """Rangées personnelles de l'accueil. Avec un cache (RefreshingCache), le dernier plan d'un compte est servi
    aussitôt ; il est reconstruit en arrière-plan quand il a vieilli, que les goûts ou le jour de rotation changent,
    ou qu'une lecture Subsonic a échoué pendant son calcul (plan incomplet, refait dès la visite suivante)."""

    def __init__(self, catalog, sources, clock=time.time, cache=None):
        self.catalog, self.sources = catalog, sources
        self.clock, self.cache = clock, cache

    def rotation(self, refresh=""):
        return str(int(self.clock() // ROTATION_SECONDS)) + ":" + refresh

    def build(self, user):
        signals, rotation = self.sources.signals(user), self.rotation()
        if self.cache is None:
            return self._plan(user, signals, rotation)
        basis = rotation, signals
        return self.cache.get(("plan", user.id), lambda: (basis, self._plan(user, signals, rotation)),
                              current=lambda kept: kept[0] == basis and kept[1].complete)[1]

    def refresh(self, user):
        """Après une écoute : le plan est reconstruit en arrière-plan, prêt pour la prochaine visite de l'accueil."""
        if self.cache is not None:
            self.cache.refresh(("plan", user.id), lambda: self._current_entry(user))

    def _current_entry(self, user):
        signals, rotation = self.sources.signals(user), self.rotation()
        return (rotation, signals), self._plan(user, signals, rotation)

    def forget(self, user):
        if self.cache is not None:
            self.cache.forget(("plan", user.id))

    def _plan(self, user, signals, rotation):
        if not signals:
            return SelectionPlan()
        starts = starting_albums(signals)
        excluded = [Album(s.seed.album_id, s.seed.album, s.seed.artist) for s in starts if s.seed.album_id]
        pages = []                                  # pour savoir si une lecture a échoué (plan incomplet)
        rows = self._related(user, starts, excluded, rotation, pages)
        for family in favorite_families(signals):
            page = self.catalog.family_albums(user, family, tuple(excluded), rotation=rotation)
            pages.append(page)
            if page.albums:
                rows.append(HomeSelection("style", page.albums, family=family, next=page.next))
                excluded.extend(page.albums)
        keys = {key for album in excluded for key in album_keys(album)}
        return SelectionPlan(signals[0].basis, signals[0].seed, tuple(rows), tuple(keys),
                             all(page.complete for page in pages))

    def _related(self, user, starts, excluded, rotation, pages):
        rows = []
        for signal in starts:
            page = self.catalog.related(user, signal.seed, tuple(excluded), rotation=rotation)
            pages.append(page)
            if page.albums:
                rows.append(HomeSelection(signal.basis, page.albums, signal.seed, next=page.next))
                excluded.extend(page.albums)
        return rows

    def page(self, user, body):
        request = selection_request(body)
        if request.refresh:
            return self.catalog.family_albums(user, request.family, rotation=self.rotation(request.refresh),
                                              seen_albums=request.excluded)
        return self.catalog.selection_page(user, request.cursor, seen_albums=request.excluded,
                                           seen_artists=request.artists)
