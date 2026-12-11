"""Trente titres uniques piochés dans le réservoir complet d'une rangée d'albums."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import random

from ..library.identifiers import ITEM_ID_MAX, item_id
from ..mixes import PARALLEL, SIZES, spread_artists, unique
from ..subsonic import SubsonicError
from .entities import MAX_SELECTION_KEYS

HOME_MIX_SIZE = min(SIZES)
HOME_MIX_BODY_LIMIT = MAX_SELECTION_KEYS * (ITEM_ID_MAX + 3) + 32


@dataclass(frozen=True)
class AlbumMix:
    songs: tuple

    def to_api(self):
        return dict(songs=list(self.songs))


class HomeAlbumMix:
    def __init__(self, folders, rng=None):
        self.folders = folders
        self.rng = rng or random.Random()

    def build(self, user, body):
        values = body.get("albumIds")
        if not isinstance(values, list) or len(values) > MAX_SELECTION_KEYS:
            raise ValueError("album ids")
        identities = list(dict.fromkeys(item_id(value) for value in values))
        self.rng.shuffle(identities)
        songs = []
        # Tous les albums ont une chance d'être choisis ; poursuivre si les premiers sont courts ou retirés.
        with ThreadPoolExecutor(max_workers=PARALLEL) as pool:
            for offset in range(0, len(identities), PARALLEL):
                batch = identities[offset:offset + PARALLEL]
                for tracks in pool.map(lambda identity: self._songs(user, identity), batch):
                    songs.extend(tracks)
                songs = unique(songs)
                if len(songs) >= HOME_MIX_SIZE:
                    break
        self.rng.shuffle(songs)
        return AlbumMix(tuple(spread_artists(songs[:HOME_MIX_SIZE], self.rng)))

    def _songs(self, user, identity):
        try:
            album = self.folders.album(user, identity)
        except LookupError:
            return ()
        except SubsonicError as error:
            if error.code == 70:
                return ()
            raise
        return tuple(dict(song, coverId=song.get("coverId") or album.get("coverId", ""))
                     for song in album.get("songs", ()))
