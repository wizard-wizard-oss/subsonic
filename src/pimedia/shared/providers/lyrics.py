"""Paroles : LRCLIB (version synchronisée si possible), puis lyrics.ovh, puis le serveur Subsonic."""
import urllib.parse
from dataclasses import dataclass

from ..external import clean_title, filter_lyrics_candidates, first_artist, lyrics_search_pairs, query_url
from .lyricsfile import TimedLyricLine, read_timed_lines


@dataclass(frozen=True)
class LyricsResult:
    src: str = ""
    synced: str = ""
    plain: str = ""
    timed_lines: tuple[TimedLyricLine, ...] = ()

    def to_api(self, *, include_timing=True):
        if not self.src:
            return {}
        result = {"synced": self.synced, "plain": self.plain, "src": self.src}
        if include_timing and self.timed_lines:
            result["timedLines"] = [line.to_api() for line in self.timed_lines]
        return result


def try_json(http, url):
    """Réponse JSON, ou None si le site ne répond pas ou répond autre chose (recherche facultative)."""
    try:
        return http.get_json(url)
    except (OSError, ValueError):
        return None


@dataclass(frozen=True)
class LrclibMatch:
    duration: float
    result: LyricsResult

    @classmethod
    def from_record(cls, record):
        lines = read_timed_lines(record.get("lyricsfile")) if record.get("hasWordSync") is True else ()
        return cls(record.get("duration") or 0, LyricsResult(
            "LRCLIB", record.get("syncedLyrics") or "", record.get("plainLyrics") or "", lines))

    @property
    def synchronized(self):
        return bool(self.result.synced or self.result.timed_lines)


class LyricsFinder:
    """LRCLIB d'abord (version synchronisée si possible), puis lyrics.ovh, puis le serveur Subsonic."""

    LRCLIB = "https://lrclib.net/api/"
    MAX_DURATION_GAP = 10

    def __init__(self, http, subsonic_lyrics):
        self.http = http
        self.subsonic_lyrics = subsonic_lyrics      # fonction (artiste, titre) -> texte ou ""

    def find(self, artist, title, album="", duration=0):
        attempts = lyrics_search_pairs(artist, title)
        best = self._best_lrclib(self._lrclib_candidates(attempts, album, duration), duration)
        if best:
            return best.result
        plain = self._lyrics_ovh(attempts) or self._subsonic(artist, title)
        return plain or LyricsResult()

    # --- LRCLIB ---
    def _lrclib(self, path, params):
        return try_json(self.http, query_url(self.LRCLIB + path, params))

    def _lrclib_candidates(self, attempts, album, duration):
        candidates = []
        for title, artist in attempts:
            candidates.extend(map(LrclibMatch.from_record, self._exact_and_search(title, artist, album, duration)))
            if any(match.synchronized for match in candidates):
                return candidates
        found = self._lrclib("search", [("q", "%s %s" % (clean_title(attempts[0][0]), first_artist(attempts[0][1])))])
        if isinstance(found, list):
            candidates.extend(map(LrclibMatch.from_record, filter_lyrics_candidates(found, attempts)))
        return candidates

    def _exact_and_search(self, title, artist, album, duration):
        params = [("artist_name", artist), ("track_name", title)]
        if album:
            params.append(("album_name", album))
        if duration:
            params.append(("duration", str(int(duration))))
        found = []
        exact = self._lrclib("get", params)
        if isinstance(exact, dict):
            found.append(exact)
        similar = self._lrclib("search", [("track_name", title), ("artist_name", artist)])
        return filter_lyrics_candidates(found + (similar if isinstance(similar, list) else []), [(title, artist)])

    def _best_lrclib(self, candidates, duration):
        usable = [c for c in candidates if c.synchronized or c.result.plain]

        def gap(candidate):
            return abs(candidate.duration - duration) if duration else 0
        synced = [c for c in usable if c.synchronized and (not duration or gap(c) <= self.MAX_DURATION_GAP)]
        pool = synced or usable
        return min(pool, key=lambda candidate: (gap(candidate), not candidate.result.timed_lines)) if pool else None

    # --- sources de secours ---
    def _lyrics_ovh(self, attempts):
        for title, artist in attempts:
            url = "https://api.lyrics.ovh/v1/%s/%s" % (urllib.parse.quote(artist, safe=""),
                                                       urllib.parse.quote(title, safe=""))
            data = try_json(self.http, url)
            text = ((data or {}).get("lyrics") or "").strip()
            if text:
                return LyricsResult("lyrics.ovh", plain=text)
        return None

    def _subsonic(self, artist, title):
        try:
            text = (self.subsonic_lyrics(artist, title) or "").strip()
        except Exception:
            return None
        return LyricsResult("Subsonic", plain=text) if text else None
