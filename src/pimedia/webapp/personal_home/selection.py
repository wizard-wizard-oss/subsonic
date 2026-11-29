"""Identités communes aux quatre sélections, avec un artiste par rangée."""
import hashlib
import json

from ...shared.text import normalize
from .entities import SELECTION_KEY_BYTES


def album_key(artist, title):
    key = normalize(artist), normalize(title)
    return key if all(key) else None


def artist_keys(album):
    identities = (("id", album.artist_id), ("name", normalize(album.artist)))
    return {_key("artist", *identity) for identity in identities if identity[1]}


def _key(*parts):
    return hashlib.blake2s(json.dumps(parts, ensure_ascii=False).encode(), digest_size=SELECTION_KEY_BYTES).hexdigest()


def album_keys(album):
    keys = {_key("album-id", album.id)} if album.id else set()
    if key := album_key(album.artist, album.name):
        keys.add(_key("album-name", *key))
    return keys


class AlbumSelection:
    def __init__(self, excluded=(), seen_albums=(), seen_artists=()):
        self.albums = set(seen_albums)
        for album in excluded:
            self.albums.update(album_keys(album))
        self.artists = set(seen_artists)
        self.found = []

    def add(self, album):
        keys, artists = album_keys(album), artist_keys(album)
        if keys & self.albums or artists & self.artists:
            return False
        self.artists.update(artists)
        self.albums.update(keys)
        self.found.append(album)
        return True
