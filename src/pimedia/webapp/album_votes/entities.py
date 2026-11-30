"""Campagnes de vote annuel d'albums : limites et entités."""
from dataclasses import dataclass

TOP_SIZES = (3, 5, 10)
DEFAULT_TOP_SIZE = 5
TITLE_MAX = 120
STATES = ("draft", "open", "closed")  # états stockés d'une campagne
VISIBILITIES = ("on_close", "live")
DEFAULT_VISIBILITY = "on_close"
RECENT_CLOSED_DAYS = 30
TIMEZONE = "Europe/Paris"
EDITIONS_PAGE = 20  # campagnes par page de la liste des éditions
COVER_SIZE = 300  # côté de la vignette copiée en base (pixels, réduite par Subsonic)
# Réglages modifiables d'une campagne : nom dans l'API (reçu de l'admin, renvoyé par to_api) -> attribut.
CAMPAIGN_FIELDS = (("title", "title"), ("year", "year"), ("topSize", "top_size"), ("opensOn", "opens_on"),
                   ("closesOn", "closes_on"), ("resultsVisibility", "results_visibility"))


def limits_api():
    return dict(topSizes=list(TOP_SIZES), defaultTopSize=DEFAULT_TOP_SIZE, titleMax=TITLE_MAX,
                visibilities=list(VISIBILITIES), defaultVisibility=DEFAULT_VISIBILITY)


@dataclass(frozen=True)
class Campaign:
    id: int
    title: str
    year: int
    top_size: int
    opens_on: str
    closes_on: str
    results_visibility: str
    state: str  # stocké : draft | open | closed
    created_at: int

    @classmethod
    def from_row(cls, row):
        return cls(*(row[key] for key in ("id", "title", "year", "top_size", "opens_on", "closes_on",
                                          "results_visibility", "state", "created_at")))

    def to_api(self):
        return dict(id=self.id, state=self.state, **{api: getattr(self, name) for api, name in CAMPAIGN_FIELDS})


@dataclass(frozen=True)
class CampaignAlbum:
    id: int
    campaign_id: int
    subsonic_id: str
    title: str
    artist: str
    year: int | None
    has_cover: bool

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["campaign_id"], row["subsonic_id"], row["title"], row["artist"], row["year"],
                   bool(row["has_cover"]))

    def to_api(self):
        return dict(id=self.id, subsonicId=self.subsonic_id, title=self.title, artist=self.artist, year=self.year,
                    hasCover=self.has_cover)


@dataclass(frozen=True)
class Ballot:
    campaign_id: int
    user_id: int
    album_ids: tuple  # du premier au dernier rang
    updated_at: int

    @classmethod
    def from_row(cls, row):
        """`album_ids` : suite d'identifiants déjà classés, ou texte « 4,3 » (GROUP_CONCAT)."""
        ids = row["album_ids"] or ()
        if isinstance(ids, str):
            ids = [int(part) for part in ids.split(",") if part]
        return cls(row["campaign_id"], row["user_id"], tuple(ids), row["updated_at"])

    def to_api(self):
        return dict(campaignId=self.campaign_id, albumIds=list(self.album_ids), updatedAt=self.updated_at)
