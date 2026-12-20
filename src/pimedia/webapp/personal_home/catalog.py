"""Projections typées des lectures Subsonic déjà utilisées par la bibliothèque."""
import hashlib
import random
from dataclasses import replace

from ..library.cache import TtlCache
from ..library.catalog import album_card, visible
from ..subsonic import Credentials, SubsonicError, SubsonicUnreachable
from .entities import Album, AlbumPage, PAGE_SIZE, SEED_ATTEMPTS, SONG_SECONDS, Seed, SelectionCursor, SourcePosition
from .candidates import CandidateBatch, CandidatePages
from .families import family_of
from .selection import artist_keys

UNAVAILABLE = (SubsonicError, SubsonicUnreachable)


class HomeCatalog:
    def __init__(self, library, listening):
        self.library, self.listening = library, listening
        self.cache = TtlCache(60)
        self.songs = TtlCache(SONG_SECONDS)     # effacé après une écriture de tags (WebApplication._refresh_tags)

    def song(self, user, identity):
        try:
            return self.songs.get(("song", user.id, identity), lambda: Seed.of(self.library.song(user, identity)))
        except UNAVAILABLE:
            return None

    def album(self, user, identity):
        try:
            raw = self.library.album_brief(user, identity)
            return Album.of(raw) if raw.get("id") else None
        except UNAVAILABLE:
            return None

    def with_comments(self, user, albums):
        rows = self.library._with_site_data(user, [album.to_api() for album in albums])
        return [replace(album, comments=row["comments"]) for album, row in zip(albums, rows)]

    def current(self, user):
        try:
            queue = self.listening.play_queue(user)
        except UNAVAILABLE:
            return None
        songs, index = queue["songs"], queue["index"]
        if songs and 0 <= index < len(songs) and str(songs[index]["id"]) == queue["currentId"]:
            return Seed.of(songs[index])
        return None

    @staticmethod
    def album_seed(raw):
        album = Album.of(raw)
        return Seed(album.id, "", album.artist_id, album.artist, album.id, album.name, album.genre, album.cover_id)

    def artist_seeds(self, user, artists, folders):
        seeds = []
        for artist in artists[:SEED_ATTEMPTS]:
            try:
                data = folders.artist(user, artist["id"])
                if data.get("id3Id"):
                    albums = self._artist_albums(user, data["id3Id"])
                    seeds.extend(self.album_seed(album.to_api()) for album in albums[:1])
            except (LookupError, *UNAVAILABLE):
                continue
        return tuple(seeds)

    def suggestions(self, user, seed, excluded=(), rotation=""):
        if not seed.genre:
            return AlbumPage()
        start = Album(seed.album_id, seed.album, seed.artist)
        source = self._genre_source(user, seed.genre, self._genre_count(user, seed.genre, rotation), rotation)
        cursor = SelectionCursor("related", (source,), rotation)
        return self._first_page(user, cursor, (*excluded, start))

    def _artist_albums(self, user, artist_id):
        def load():
            raw = self.library.subsonic.call(Credentials.of(user), "getArtist", [("id", artist_id)])
            return tuple(Album.of(album_card(album)) for album in visible((raw.get("artist") or {}).get("album")))
        return self.cache.get(("artist", user.id, artist_id), load)

    def related(self, user, seed, excluded=(), rotation=""):
        sources, complete = [], True
        if seed.artist_id:
            try:
                sources = [SourcePosition("artist", artist.id)
                           for artist in self.library.similar_artists(user, seed.artist_id).artists
                           if artist.id not in ("", "-1", seed.artist_id)]
            except UNAVAILABLE:
                complete = False
        if seed.genre:
            sources.append(self._genre_source(user, seed.genre, self._genre_count(user, seed.genre, rotation), rotation))
        start = Album(seed.album_id, seed.album, seed.artist)
        page = self._first_page(user, SelectionCursor("related", tuple(sources), rotation), (*excluded, start))
        page = self._completed_by_family(user, seed, page, (*excluded, start), rotation)
        return page if complete else replace(page, complete=False)

    def _completed_by_family(self, user, seed, page, excluded, rotation):
        """Style exact épuisé avant une rangée pleine : la suite vient des autres styles de sa grande famille."""
        family = family_of(seed.genre)
        if not family or page.next is not None or len(page.albums) >= PAGE_SIZE:
            return page
        seen_artists = {key for album in page.albums for key in artist_keys(album)}
        more = self.family_albums(user, family, (*excluded, *page.albums), rotation, seen_artists=seen_artists)
        return AlbumPage(page.albums + more.albums, more.next, page.complete and more.complete)

    def family_albums(self, user, family, excluded=(), rotation="", seen_albums=(), seen_artists=()):
        try:
            genres = [genre for genre in self.library.genres(user) if family_of(genre["name"]) == family]
        except UNAVAILABLE:
            return AlbumPage(complete=False)
        if rotation:
            genres.sort(key=lambda genre: self._rotation(user, rotation, genre["name"]))
        sources = tuple(self._genre_source(user, genre["name"], genre.get("albums", 0), rotation) for genre in genres)
        return self._first_page(user, SelectionCursor("family", sources, rotation), excluded, seen_albums, seen_artists)

    def selection_page(self, user, cursor, excluded=(), seen_albums=(), seen_artists=()):
        return CandidatePages(self).page(user, cursor, excluded, seen_albums, seen_artists)

    def _first_page(self, user, cursor, excluded=(), seen_albums=(), seen_artists=()):
        try:
            return self.selection_page(user, cursor, excluded, seen_albums, seen_artists)
        except UNAVAILABLE:
            return AlbumPage(complete=False)

    def _genre_count(self, user, name, rotation):
        if not rotation:
            return 0
        try:
            return next((genre["albums"] for genre in self.library.genres(user) if genre["name"] == name), 0)
        except UNAVAILABLE:
            return 0

    def _genre_source(self, user, name, count, rotation):
        start = self._rotation(user, rotation, name) % count if rotation and count else 0
        return SourcePosition("genre", name, start, start)

    @staticmethod
    def _rotation(user, rotation, reference):
        value = str(user.id) + ":" + rotation + ":" + reference
        return int.from_bytes(hashlib.blake2s(value.encode(), digest_size=8).digest(), "big")

    def source_batch(self, user, source, page, rotation, least_played_first=False):
        """least_played_first (rangées par grand style) : redécouvrir, les albums jamais écoutés dans le sub d'abord,
        puis les moins écoutés ; à écoutes égales, l'ordre du jour est conservé."""
        if source.kind == "artist":
            albums = self._artist_albums(user, source.reference)
            start = self._rotation(user, rotation, source.reference) % len(albums) if rotation and albums else 0
            return CandidateBatch(albums[start:] + albums[:start])
        result = self.cache.get(("genre", user.id, source.reference, page),
                                lambda: self.library.albums(user, "genre", source.reference, page))
        albums = [Album.of(raw) for raw in result["albums"]]
        if rotation:
            random.Random(self._rotation(user, rotation, source.reference + ":" + str(page))).shuffle(albums)
        if least_played_first:
            albums.sort(key=lambda album: album.plays)
        return CandidateBatch(tuple(albums), result["hasMore"])
