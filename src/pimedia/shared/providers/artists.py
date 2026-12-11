"""Index temporaire d'identités musicales pour unir des réponses sans confondre des MBID différents."""
from ..text import normalize


class ArtistIdentities:
    def __init__(self, artists=()):
        self.by_id, self.by_name, self.artists = {}, {}, {}
        for index, artist in enumerate(artists):
            self.remember(index, artist)

    def match(self, artist):
        if artist.mbid and artist.mbid in self.by_id:
            return self.by_id[artist.mbid]
        for index in self.by_name.get(normalize(artist.name), ()):
            old = self.artists[index]
            if not (old.mbid and artist.mbid and old.mbid != artist.mbid):
                return index
        return None

    def remember(self, index, artist):
        self.artists[index] = artist
        if artist.mbid:
            self.by_id[artist.mbid] = index
        matches = self.by_name.setdefault(normalize(artist.name), [])
        if index not in matches:
            matches.append(index)
