"""Recherche d'albums de la bibliothèque par filtres (texte, années, style) pour remplir une campagne, et choix des
albums à ajouter parmi les résultats."""
import time
from dataclasses import dataclass

from ...shared.text import normalize
from ..errors import AlbumVoteError
from ..library.cache import TtlCache
from .entities import FIND_CAP, FIND_TEXT_MAX, SUBSONIC_PAGE
from .fields import YEARS, integer
from .keys import album_draft


def filter_text(value):
    """Texte ou style d'une recherche : absent = vide ; borné à FIND_TEXT_MAX caractères."""
    if value is None:
        return ""
    if not isinstance(value, str) or len(value.strip()) > FIND_TEXT_MAX:
        raise AlbumVoteError("votes.filter_text_invalid", max=FIND_TEXT_MAX)
    return value.strip()


def year_bound(value):
    """Année de début ou de fin : absente (None ou champ vide), sinon une année valide."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    number = integer(value)
    if number not in YEARS:
        raise AlbumVoteError("votes.year_invalid")
    return number


def year_range(year_from, year_to):
    """(début, fin) ; une seule borne donnée vaut pour une seule année."""
    low, high = year_bound(year_from), year_bound(year_to)
    low, high = (high if low is None else low), (low if high is None else high)
    if low is not None and low > high:
        raise AlbumVoteError("votes.years_invalid")
    return low, high


@dataclass(frozen=True)
class FoundAlbum:
    subsonic_id: str
    title: str
    artist: str
    year: int | None
    genre: str
    cover_ref: str  # identifiant de pochette Subsonic

    @classmethod
    def from_card(cls, card):
        """Depuis une fiche `album_card` de la bibliothèque."""
        year = card.get("year")
        return cls(str(card["id"]), card["name"], card["artist"],
                   year if isinstance(year, int) and not isinstance(year, bool) else None,
                   card.get("genre") or "", card.get("coverId") or "")

    def draft(self):
        return album_draft(self.subsonic_id, self.title, self.artist, self.year, self.cover_ref)

    def order(self):
        """Tri des résultats : artiste, année (inconnue en dernier), titre."""
        return normalize(self.artist), self.year is None, self.year or 0, normalize(self.title)

    def to_api(self):
        return dict(subsonicId=self.subsonic_id, title=self.title, artist=self.artist, year=self.year,
                    genre=self.genre, coverId=self.cover_ref)


@dataclass(frozen=True)
class FoundAlbums:
    albums: tuple  # FoundAlbum, triés (FoundAlbum.order)
    truncated: bool  # plus de résultats que la limite de lecture : l'admin doit affiner


@dataclass(frozen=True)
class Filters:
    """Filtres d'une recherche (au moins un) ; une plage d'années a ses deux bornes ou aucune."""
    q: str
    year_from: int | None
    year_to: int | None
    genre: str

    @classmethod
    def from_body(cls, body):
        """Depuis les noms de l'API (`q`, `yearFrom`, `yearTo`, `genre`) ; AlbumVoteError si invalides ou absents."""
        if not isinstance(body, dict):
            raise AlbumVoteError("votes.filters_invalid")
        filters = cls(filter_text(body.get("q")), *year_range(body.get("yearFrom"), body.get("yearTo")),
                      filter_text(body.get("genre")))
        if not (filters.q or filters.genre or filters.year_from is not None):
            raise AlbumVoteError("votes.filter_required")
        return filters

    def source(self):
        """(type de liste, paramètres) de la lecture Subsonic : par style, sinon par années, sinon par texte."""
        if self.genre:
            return "byGenre", (("genre", self.genre),)
        if self.year_from is not None:
            return "byYear", (("fromYear", self.year_from), ("toYear", self.year_to))
        return "search", (("query", self.q),)

    def keeps(self, album, kind):
        """Les filtres que la source `kind` n'a pas appliqués, vérifiés sur la fiche."""
        return ((kind == "byYear" or self.in_years(album.year)) and (kind == "byGenre" or self.same_genre(album.genre))
                and (kind == "search" or self.has_text(album)))

    def in_years(self, year):
        return self.year_from is None or (year is not None and self.year_from <= year <= self.year_to)

    def same_genre(self, genre):
        return not self.genre or normalize(genre) == normalize(self.genre)

    def has_text(self, album):
        key = normalize(self.q)
        return not self.q or key in normalize(album.title) or key in normalize(album.artist)


def subsonic_ids(value):
    """Liste d'identifiants Subsonic envoyée par la page (au plus FIND_CAP)."""
    if not isinstance(value, list) or len(value) > FIND_CAP or not all(isinstance(i, str) and i for i in value):
        raise AlbumVoteError("votes.selection_invalid")
    return frozenset(value)


@dataclass(frozen=True)
class Selection:
    """Albums à ajouter parmi les résultats : les identifiants cochés (`ids`), ou tous sauf les décochés (`all` et
    `exclude`)."""
    ids: frozenset
    every: bool

    @classmethod
    def from_body(cls, body):
        every = body.get("all", False)
        if not isinstance(every, bool) or every == ("ids" in body):
            raise AlbumVoteError("votes.selection_invalid")
        return cls(subsonic_ids(body.get("exclude", []) if every else body["ids"]), every)

    def pick(self, albums):
        """Les albums choisis parmi `albums` ; un identifiant absent des résultats n'ajoute rien."""
        return [album for album in albums if (album.subsonic_id in self.ids) != self.every]


def unseen(cards, seen):
    """Fiches avec un identifiant encore jamais lu (qui entre dans `seen`)."""
    fresh = []
    for card in cards:
        if card.get("id") and card["id"] not in seen:
            seen.add(card["id"])
            fresh.append(card)
    return fresh


class AlbumFinder:
    """Lit la source Subsonic par pages de `page` albums jusqu'à `cap` résultats ; résultats gardés `ttl` secondes par
    compte et filtres, pour paginer et ajouter sans réinterroger Subsonic."""

    def __init__(self, library, clock=time.time, ttl=300, cap=FIND_CAP, page=SUBSONIC_PAGE):
        self.library, self.cap, self.page = library, cap, page
        self.cache = TtlCache(ttl, clock)

    def find(self, user, filters):
        return self.cache.get((user.username, filters), lambda: self._search(user, filters))

    def _search(self, user, filters):
        kind, extra = filters.source()
        kept = []
        for cards in self._pages(user, kind, extra):
            kept += [album for album in map(FoundAlbum.from_card, cards) if filters.keeps(album, kind)]
            if len(kept) > self.cap:
                break
        return FoundAlbums(tuple(sorted(kept[:self.cap], key=FoundAlbum.order)), len(kept) > self.cap)

    def _pages(self, user, kind, extra):
        """Pages de fiches nouvelles, jusqu'à une page vide ou sans album nouveau (fin de la liste, même si Subsonic
        ignore le décalage)."""
        seen, offset = set(), 0
        while True:
            fresh = unseen(self.library.album_source(user, kind, self.page, offset, extra), seen)
            if not fresh:
                return
            yield fresh
            offset += self.page
