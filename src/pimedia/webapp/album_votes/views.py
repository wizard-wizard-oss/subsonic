"""Entités de lecture du vote annuel, renvoyées par le service : page de vote, résultats, éditions, accueil."""
from dataclasses import dataclass

from .entities import ALBUMS_PAGE, FIND_PAGE, RESULTS_PAGE, Ballot, Campaign, CampaignAlbum, limits_api
from .rules import Standing, points


def api_or_none(entity):
    return entity.to_api() if entity is not None else None


@dataclass(frozen=True)
class CampaignView:
    """Page de vote : campagne (None s'il n'y en a aucune), état effectif, nombre d'albums en lice (lus ensuite par
    pages, cf. AlbumsPage) et vote de la personne avec les fiches de ses albums classés.
    `rankPoints` : points de chaque rang (barème du serveur), pour que la page ne le recalcule pas."""
    campaign: Campaign | None
    status: str | None = None
    album_count: int = 0
    ballot: Ballot | None = None
    ballot_albums: tuple = ()  # CampaignAlbum du vote, du premier au dernier rang
    voters: int = 0

    def to_api(self):
        return dict(campaign=api_or_none(self.campaign), status=self.status, albumCount=self.album_count,
                    ballot=self.ballot_api(), voters=self.voters, rankPoints=self.rank_points(), limits=limits_api())

    def ballot_api(self):
        if self.ballot is None:
            return None
        return dict(self.ballot.to_api(), albums=[album.to_api() for album in self.ballot_albums])

    def rank_points(self):
        size = self.campaign.top_size if self.campaign else 0
        return [points(size, rank) for rank in range(1, size + 1)]


@dataclass(frozen=True)
class AlbumsPage:
    """Une page des albums en lice (ou ceux demandés par identifiants) ; `total` : albums qui satisfont la recherche."""
    albums: tuple  # CampaignAlbum
    total: int
    offset: int

    def to_api(self):
        return dict(albums=[album.to_api() for album in self.albums], total=self.total, offset=self.offset,
                    pageSize=ALBUMS_PAGE)


@dataclass(frozen=True)
class RankedAlbum:
    album: CampaignAlbum
    rank: int
    standing: Standing

    def to_api(self):
        return dict(album=self.album.to_api(), rank=self.rank, points=self.standing.points,
                    rankCounts=list(self.standing.rank_counts), voters=self.standing.voters)


@dataclass(frozen=True)
class Results:
    """Une page du classement ; `visible` False (résultats « à la clôture ») : aucun classement, seulement le nombre
    de votants."""
    campaign: Campaign
    status: str
    visible: bool
    voters: int
    standings: tuple = ()  # RankedAlbum de la page, du mieux classé au moins bien
    total: int = 0  # albums classés (0 si le classement est masqué)
    offset: int = 0

    def to_api(self):
        return dict(campaign=self.campaign.to_api(), status=self.status, visible=self.visible, voters=self.voters,
                    standings=[ranked.to_api() for ranked in self.standings], total=self.total, offset=self.offset,
                    pageSize=RESULTS_PAGE)


@dataclass(frozen=True)
class Edition:
    campaign: Campaign
    status: str

    def to_api(self):
        return dict(self.campaign.to_api(), status=self.status)


@dataclass(frozen=True)
class EditionsPage:
    """Campagnes de la plus récente à la plus ancienne ; `next_before` : curseur de la page suivante (None : fin)."""
    editions: tuple
    next_before: int | None

    def to_api(self):
        return dict(campaigns=[edition.to_api() for edition in self.editions], nextBefore=self.next_before)


@dataclass(frozen=True)
class HomeState:
    """Rangée de l'accueil : `kind` = vote | voted | closed | none."""
    kind: str
    campaign: Campaign | None = None
    days_left: int | None = None  # jours de vote restants, aujourd'hui compris
    voters: int = 0
    candidates: tuple = ()  # au plus HOME_CANDIDATES albums en lice, ordre mélangé (kind = vote)
    album_count: int = 0  # albums en lice au total (kind = vote)
    winner: CampaignAlbum | None = None  # n°1 (kind = closed)

    def to_api(self):
        return dict(kind=self.kind, campaign=api_or_none(self.campaign), daysLeft=self.days_left, voters=self.voters,
                    candidates=[album.to_api() for album in self.candidates], albumCount=self.album_count, winner=api_or_none(self.winner))


@dataclass(frozen=True)
class FoundPage:
    """Une page des résultats d'une recherche d'albums de l'admin ; `in_campaign` : ceux de la page déjà en lice."""
    albums: tuple  # FoundAlbum
    in_campaign: frozenset  # identifiants Subsonic
    total: int
    truncated: bool
    offset: int

    def to_api(self):
        return dict(albums=[dict(album.to_api(), inCampaign=album.subsonic_id in self.in_campaign)
                            for album in self.albums],
                    total=self.total, truncated=self.truncated, offset=self.offset, pageSize=FIND_PAGE)


@dataclass(frozen=True)
class AddResult:
    """Ajout en bloc : albums ajoutés, choisis mais déjà en lice, et nombre d'albums de la campagne après l'ajout."""
    added: int
    already: int
    total_albums: int

    def to_api(self):
        return dict(added=self.added, already=self.already, totalAlbums=self.total_albums)


@dataclass(frozen=True)
class Genres:
    """Styles de la bibliothèque (valeurs exactes de Subsonic), les plus fournis d'abord."""
    names: tuple

    def to_api(self):
        return dict(genres=list(self.names))
