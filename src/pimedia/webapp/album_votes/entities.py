"""Campagnes de vote annuel d'albums : limites et entités."""
from dataclasses import dataclass
from ..mixes import PARALLEL

TOP_SIZES = (3, 5, 10)
DEFAULT_TOP_SIZE = 5
TITLE_MAX = 120
STATES = ("draft", "open", "closed")  # états stockés d'une campagne
VISIBILITIES = ("on_close", "live")
DEFAULT_VISIBILITY = "on_close"
RECENT_CLOSED_DAYS = 30
TIMEZONE = "Europe/Paris"
EDITIONS_PAGE = 20  # campagnes par page de la liste des éditions
MAX_ALBUMS = 1000  # albums candidats par campagne
ALBUMS_PAGE = 48  # albums par page de la liste d'une campagne
FIND_PAGE = 50  # résultats par page de la recherche d'albums de l'admin
FIND_CAP = 1000  # résultats lus au plus pour une recherche
SUBSONIC_PAGE = 500  # albums demandés à Subsonic par appel
FIND_TEXT_MAX = 100  # longueur maximale du texte et du style d'une recherche d'albums
RESULTS_PAGE = 20  # lignes par page du classement
HOME_CANDIDATES = 30  # albums proposés au plus sur l'accueil
COVER_MAX_BYTES = 512 * 1024  # taille maximale d'une pochette copiée en base
COVER_SIZE = 300  # côté de la vignette copiée en base (pixels, réduite par Subsonic)
# Réglages modifiables d'une campagne : nom dans l'API (reçu de l'admin, renvoyé par to_api) -> attribut.
CAMPAIGN_FIELDS = (("title", "title"), ("year", "year"), ("topSize", "top_size"), ("opensOn", "opens_on"),
                   ("closesOn", "closes_on"), ("resultsVisibility", "results_visibility"))


def limits_api():
    return dict(playbackParallel=PARALLEL, topSizes=list(TOP_SIZES), defaultTopSize=DEFAULT_TOP_SIZE, titleMax=TITLE_MAX,
                visibilities=list(VISIBILITIES), defaultVisibility=DEFAULT_VISIBILITY,
                maxAlbums=MAX_ALBUMS, albumsPage=ALBUMS_PAGE, findPage=FIND_PAGE, findTextMax=FIND_TEXT_MAX,
                resultsPage=RESULTS_PAGE, homeCandidates=HOME_CANDIDATES)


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
    has_cover: bool  # pochette copiée en base ou identifiant Subsonic permettant de la lire
    cover_ref: str = ""  # identifiant de pochette Subsonic ; jamais envoyé au front

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["campaign_id"], row["subsonic_id"], row["title"], row["artist"], row["year"],
                   bool(row["has_cover"]), row["cover_ref"])

    def to_api(self):
        return dict(id=self.id, subsonicId=self.subsonic_id, title=self.title, artist=self.artist, year=self.year,
                    hasCover=self.has_cover)


@dataclass(frozen=True)
class AlbumDraftRow:
    """Un album à importer en bloc : clés de tri et de recherche déjà calculées par l'appelant."""
    subsonic_id: str
    title: str
    artist: str
    year: int | None
    cover_ref: str
    sort_key: str
    search_key: str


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
