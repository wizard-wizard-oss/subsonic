"""Accès audio réservé à l'analyse ; aucun appel Subsonic stream ou scrobble."""
import mimetypes
import os
import time
from dataclasses import dataclass

from ..errors import Forbidden
from ..library.identifiers import item_id
from ..subsonic import Credentials, SubsonicError
from ..tags.entities import AudioTagError
from ..tags.files import safe_path
from .cues import decode_pcm
from .sampling import MODEL_SAMPLE_RATE,SECONDS,interval_for


@dataclass(frozen=True)
class AnalysisAudio:
    upstream: object = None
    path: str = ""
    content_type: str = ""


class AcousticSource:
    def __init__(self, repository, library, subsonic, music_dir):
        self.repo = repository
        self.library = library
        self.subsonic = subsonic
        self.music_dir = os.path.realpath(music_dir) if music_dir else ""

    def open(self, user, song, token, range_header):
        song = item_id(song)
        if not user.can("stream") or not self.repo.leased(song, token, user.id, int(time.time())):
            raise Forbidden()
        if user.can("download"):
            upstream = self.subsonic.open(Credentials.of(user), "download", [("id", song)],
                                          headers={"Range": range_header})
            if self._download_usable(upstream, range_header):
                return AnalysisAudio(upstream=upstream)
            upstream.close()
        path = self.local_path(user,song)
        return AnalysisAudio(path=path, content_type=mimetypes.guess_type(path)[0] or "application/octet-stream")

    def local_path(self,user,song):
        song=item_id(song)
        if not user.can("stream"):
            raise Forbidden()
        # Le chemin provient de getSong sous l'identité de l'utilisateur, jamais du navigateur.
        try:
            return safe_path(self.music_dir, self.library.song_path(user,song))
        except AudioTagError:
            raise SubsonicError(70) from None

    def sample(self,user,song,token,index):
        song=item_id(song)
        if not user.can("stream") or type(index) is not int or index<0 or not self.repo.leased(song,token,user.id,int(time.time())):
            raise Forbidden()
        row=self.repo.checkpoint(song,token,index,user.id)
        if row is None:
            raise Forbidden()
        duration=row.duration
        start=index*interval_for(duration)
        if start>=duration:
            raise ValueError("index")
        pcm=decode_pcm(self.local_path(user,song),start,min(SECONDS,duration-start),MODEL_SAMPLE_RATE)
        if not pcm:
            raise SubsonicError(70)
        return pcm

    @staticmethod
    def _download_usable(upstream, range_header):
        ctype = upstream.headers.get("Content-Type", "").lower()
        audio = ctype.startswith(("audio/", "application/octet-stream", "application/x-download"))
        return audio and upstream.status in (200, 206) and (not range_header or upstream.status == 206)
