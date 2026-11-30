"""Entités de lecture du vote annuel, renvoyées par le service : page de vote, résultats, éditions, accueil."""
from dataclasses import dataclass

from .entities import Ballot, Campaign, CampaignAlbum, limits_api
from .rules import Standing, points


def api_or_none(entity):
    return entity.to_api() if entity is not None else None


@dataclass(frozen=True)
class CampaignView:
    """Page de vote : campagne (None s'il n'y en a aucune), état effectif, albums en lice, vote de la personne.
    `rankPoints` : points de chaque rang (barème du serveur), pour que la page ne le recalcule pas."""
    campaign: Campaign | None
    status: str | None = None
    albums: tuple = ()
    ballot: Ballot | None = None
    voters: int = 0

    def to_api(self):
        return dict(campaign=api_or_none(self.campaign), status=self.status,
                    albums=[album.to_api() for album in self.albums], ballot=api_or_none(self.ballot),
                    voters=self.voters, rankPoints=self.rank_points(), limits=limits_api())

    def rank_points(self):
        size = self.campaign.top_size if self.campaign else 0
        return [points(size, rank) for rank in range(1, size + 1)]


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
    """Classement ; `visible` False (résultats « à la clôture ») : aucun classement, seulement le nombre de votants."""
    campaign: Campaign
    status: str
    visible: bool
    voters: int
    standings: tuple = ()  # RankedAlbum, du premier au dernier

    def to_api(self):
        return dict(campaign=self.campaign.to_api(), status=self.status, visible=self.visible, voters=self.voters,
                    standings=[ranked.to_api() for ranked in self.standings])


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
    candidates: tuple = ()  # albums en lice, ordre mélangé (kind = vote)
    winner: CampaignAlbum | None = None  # n°1 (kind = closed)

    def to_api(self):
        return dict(kind=self.kind, campaign=api_or_none(self.campaign), daysLeft=self.days_left, voters=self.voters,
                    candidates=[album.to_api() for album in self.candidates], winner=api_or_none(self.winner))
