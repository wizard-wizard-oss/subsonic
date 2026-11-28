"""Identités communes aux quatre sélections, avec un artiste par rangée."""
from ...shared.text import normalize


def album_key(artist, title):
    key = normalize(artist), normalize(title)
    return key if all(key) else None


def artist_keys(album):
    identities = (("id", album.artist_id), ("name", normalize(album.artist)))
    return {identity for identity in identities if identity[1]}


class AlbumSelection:
    def __init__(self, excluded=()):
        self.ids = {album.id for album in excluded if album.id}
        self.albums = {key for album in excluded if (key := album_key(album.artist, album.name))}
        self.artists = set()
        self.found = []

    def add(self, album):
        key, artists = album_key(album.artist, album.name), artist_keys(album)
        if album.id in self.ids or key and key in self.albums or artists & self.artists:
            return False
        self.ids.add(album.id)
        self.artists.update(artists)
        if key:
            self.albums.add(key)
        self.found.append(album)
        return True
