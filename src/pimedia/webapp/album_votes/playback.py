"""Un titre par album : indice Deezer, écoutes Subsonic puis hasard."""
from dataclasses import dataclass
import random

from ...shared.providers.deezer import DeezerNotFound
from ...shared.providers.metadata import ProviderUnavailable
from ...shared.text import normalize
from ..subsonic import SubsonicError


@dataclass(frozen=True)
class AlbumSong:
    song: dict | None
    selection: str

    def to_api(self):
        return dict(song=self.song, selection=self.selection)


def highest_scored(scored):
    scored = tuple(scored)
    highest = max((score for _, score in scored), default=0)
    return tuple(song for song, score in scored if score == highest) if highest > 0 else ()


class VoteAlbumPlayback:
    def __init__(self, library, deezer, rng=None):
        self.library, self.deezer = library, deezer
        self.rng = rng or random.Random()

    def select(self, user, album_id):
        try:
            album = self.library.album(user, album_id)
        except SubsonicError as error:
            if error.code == 70:
                return AlbumSong(None, "missing")
            raise
        songs = album.get("songs", ())
        if not songs:
            return AlbumSong(None, "missing")
        preferred = self._deezer_songs(album)
        source = "deezer"
        if not preferred:
            preferred = highest_scored((song, song.get("plays", 0)) for song in songs)
            source = "subsonic" if preferred else "random"
        song = self.rng.choice(preferred or songs)
        return AlbumSong(dict(song, coverId=song.get("coverId") or album.get("coverId", "")), source)

    def _deezer_songs(self, album):
        if self.deezer is None:
            return ()
        try:
            tracks = self.deezer.album_tracks(album.get("artist", ""), album.get("name", ""))
        except (DeezerNotFound, ProviderUnavailable):
            return ()
        ranks = {(normalize(t.title), normalize(t.artist)): t.rank for t in tracks}
        return highest_scored((song, ranks.get((normalize(song["title"]),
                              normalize(song.get("artist") or album.get("artist", ""))), 0))
                              for song in album["songs"])
