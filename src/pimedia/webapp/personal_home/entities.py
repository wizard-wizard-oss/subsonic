"""Projections de l’accueil ; seules les références des écoutes sont persistées."""
from dataclasses import asdict, dataclass
from typing import Optional

PAGE_SIZE = 12
SEED_ATTEMPTS = 6
# Recherche bornée, même si les premières pages contiennent surtout un seul artiste.
SUGGESTION_PAGES = 12
PERSONAL_ROWS = 2
PROFILE_SIZE = 80
PROFILE_DAYS = 90
SOURCE_PAGES = 2
UPLOAD_SAMPLE = 16
CATALOG_PARALLEL = 4
ROTATION_SECONDS = 86400
COMPILATION_COUNT = 20               # compilations tirées pour l'accueil
COMPILATION_STYLE_SHARE = 2 / 3      # part des compilations tirées dans les styles écoutés, le reste au hasard
TASTE_SECONDS = 600                  # goûts relus au plus toutes les 10 minutes pour les tirages suivants
SELECTION_KEY_BYTES = 16
MAX_SELECTION_KEYS = 65536
MAX_SELECTION_SOURCES = 1024
SELECTION_BODY_LIMIT = MAX_SELECTION_KEYS * (SELECTION_KEY_BYTES * 2 + 4) * 2 + MAX_SELECTION_SOURCES * 256
# Au-delà de TASTE_SECONDS, goûts et rangées gardés restent servis pendant leur recalcul en arrière-plan ;
# plus vieux qu'une semaine, ils sont recalculés avant de répondre (le premier calcul coûte plusieurs secondes).
TASTE_KEEP_SECONDS = 7 * 86400
# Titres écoutés (album, artiste, style) gardés pour relire l'historique à chaque visite sans tout redemander.
SONG_SECONDS = 86400
# Pages d'historique lues au plus pour remplir la rangée « Écoutés récemment » d'albums différents.
RECENT_HISTORY_PAGES = 8


@dataclass(frozen=True)
class ListeningPolicy:
    minimum_duration: int = 30
    maximum_seconds: int = 240
    fraction: float = 0.5

    def to_api(self):
        return asdict(self)


@dataclass(frozen=True)
class Album:
    id: str
    name: str
    artist: str
    artist_id: str = ""
    cover_id: str = ""
    genre: str = ""
    year: Optional[int] = None
    plays: int = 0                      # écoutes de tout le serveur (Subsonic ne compte pas par compte)
    comments: int = 0

    @classmethod
    def of(cls, data):
        return cls(str(data["id"]), data["name"], data.get("artist", ""), str(data.get("artistId") or ""),
                   data.get("coverId") or "", data.get("genre") or "", data.get("year"), int(data.get("plays") or 0))

    def to_api(self):
        data = dict(id=self.id, name=self.name, artist=self.artist, artistId=self.artist_id,
                    coverId=self.cover_id, genre=self.genre, year=self.year)
        if self.comments:
            data["comments"] = self.comments
        return data


@dataclass(frozen=True)
class Seed:
    id: str
    title: str
    artist_id: str
    artist: str
    album_id: str
    album: str
    genre: str
    cover_id: str

    @classmethod
    def of(cls, data):
        return cls(str(data["id"]), data.get("title") or "", str(data.get("artistId") or ""),
                   data.get("artist") or "", str(data.get("albumId") or ""), data.get("album") or "",
                   data.get("genre") or "", data.get("coverId") or "")

    def to_api(self):
        return dict(id=self.id, title=self.title, artistId=self.artist_id, artist=self.artist,
                    albumId=self.album_id, album=self.album, genre=self.genre, coverId=self.cover_id)


@dataclass(frozen=True)
class HistoryEntry:
    id: int
    song_id: str
    played_at: int

    def to_api(self):
        return dict(id=self.id, songId=self.song_id, playedAt=self.played_at)


@dataclass(frozen=True)
class HistoryPage:
    entries: tuple
    next_before: Optional[int] = None

    def to_api(self):
        return dict(entries=[entry.to_api() for entry in self.entries], nextBefore=self.next_before)


@dataclass(frozen=True)
class ListeningSignal:
    song_id: str
    plays: int


@dataclass(frozen=True)
class TasteSignal:
    seed: Seed
    basis: str
    plays: int = 1


@dataclass(frozen=True)
class SourcePosition:
    kind: str
    reference: str
    offset: int = 0
    start: int = 0
    wrapped: bool = False

    def to_api(self):
        return asdict(self)


@dataclass(frozen=True)
class SelectionCursor:
    mode: str
    sources: tuple
    rotation: str = ""

    def to_api(self):
        return dict(mode=self.mode, sources=[source.to_api() for source in self.sources], rotation=self.rotation)


@dataclass(frozen=True)
class AlbumPage:
    """complete est faux quand une lecture Subsonic a échoué : la page vide ou courte n'est pas définitive."""
    albums: tuple = ()
    next: Optional[SelectionCursor] = None
    complete: bool = True

    def to_api(self):
        from .selection import album_keys, artist_keys
        return dict(albums=[album.to_api() for album in self.albums],
                    next=self.next.to_api() if self.next else None,
                    albumKeys=sorted({key for album in self.albums for key in album_keys(album)}),
                    artistKeys=sorted({key for album in self.albums for key in artist_keys(album)}))


@dataclass(frozen=True)
class HomeSelection:
    kind: str
    albums: tuple
    seed: Optional[Seed] = None
    family: str = ""
    next: Optional[SelectionCursor] = None

    def to_api(self):
        return dict(AlbumPage(self.albums, self.next).to_api(), kind=self.kind,
                    seed=self.seed.to_api() if self.seed else None, family=self.family)


@dataclass(frozen=True)
class SelectionPlan:
    """Rangées personnelles de l'accueil, servies à part des albums récents (plus lentes à calculer)."""
    basis: str = "newest"
    seed: Optional[Seed] = None
    rows: tuple = ()
    exclusions: tuple = ()
    complete: bool = True                   # faux si une rangée a pu manquer à cause d'un échec de Subsonic

    def to_api(self):
        return dict(basis=self.basis, seed=self.seed.to_api() if self.seed else None,
                    selections=[row.to_api() for row in self.rows], selectionExclusions=list(self.exclusions))


@dataclass(frozen=True)
class RecentAlbumsPage:
    """Albums écoutés récemment, page par page."""
    recent: tuple
    next_before: Optional[int] = None

    def to_api(self):
        return dict(recent=[album.to_api() for album in self.recent], nextBefore=self.next_before)


@dataclass(frozen=True)
class CompilationPick:
    """Compilations tirées au hasard ; available est faux quand le dossier des compilations n'existe pas."""
    available: bool = False
    folder_id: str = ""
    albums: tuple = ()
    families: tuple = ()

    def to_api(self):
        return dict(available=self.available, folderId=self.folder_id, albums=list(self.albums),
                    families=list(self.families))
