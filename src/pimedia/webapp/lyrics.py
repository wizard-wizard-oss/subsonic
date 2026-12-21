"""Paroles du titre en cours, cherchées directement sur Internet (LRCLIB, version synchronisée si possible, puis
lyrics.ovh) par la classe commune aux deux éditions. Pas de détour par Subsonic. Gardées un jour en mémoire."""
from ..shared.providers.lyrics import LyricsResult
from .library.cache import TtlCache


class InvalidSong(ValueError):
    pass


class Lyrics:
    def __init__(self, finder, cache=None, *, better=None):
        self.finder = finder
        self.better = better
        self.cache = cache or TtlCache(86400)

    def find(self, artist, title, album="", duration=0, *, enriched=False):
        artist, title, album = (str(v or "").strip() for v in (artist, title, album))
        if not artist or not title or max(len(artist), len(title), len(album)) > 300:
            raise InvalidSong(title)
        duration = int(duration) if isinstance(duration, (int, float)) and 0 < duration < 36000 else 0

        def search():
            try:
                return self.finder.find(artist, title, album, duration)
            except Exception:                 # source injoignable : on réessaiera plus tard
                return LyricsResult()
        original = self.cache.get(("lyrics", artist.lower(), title.lower(), album.lower(), duration), search)
        if enriched and self.better and not original.timed_lines and album and duration:
            return self.better.find(artist, title, album, duration) or original
        return original
