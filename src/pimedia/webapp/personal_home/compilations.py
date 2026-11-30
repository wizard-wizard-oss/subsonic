"""Compilations au hasard de l'accueil : les albums du dossier des compilations, d'abord dans les styles écoutés.

Le dossier (« Compilations » à la racine) est cherché dans la liste des artistes du compte, comparé par
`normalize`. Deux tiers du tirage viennent des grandes familles de styles du compte (mêmes signaux que les
sélections), le reste de tout le dossier, pour garder la surprise. Sans signaux, le tirage est entièrement au hasard."""
import random

from ...shared.text import normalize
from ..library.cache import TtlCache
from .entities import COMPILATION_COUNT, COMPILATION_STYLE_SHARE, TASTE_SECONDS, CompilationPick
from .families import family_of
from .selections import favorite_families


class HomeCompilations:
    def __init__(self, folders, artist_indexes, sources, folder_name, rng=None, tastes=None):
        self.folders, self.artist_indexes, self.sources = folders, artist_indexes, sources
        self.folder_name = normalize(folder_name)
        self.rng = rng or random.Random()
        self.tastes = tastes or TtlCache(TASTE_SECONDS)

    def pick(self, user):
        folder = self._folder(user)
        if folder is None:
            return CompilationPick()
        families = self._families(user)
        albums = self._draw(self.folders.child_albums(user, folder), families)
        self.folders.fill_covers(user, albums)
        return CompilationPick(True, folder, tuple(albums), families)

    def _folder(self, user):
        if not self.folder_name:
            return None
        artists = (artist for group in self.artist_indexes.for_user(user) for artist in group["artists"])
        return next((artist["id"] for artist in artists if normalize(artist["name"]) == self.folder_name), None)

    def _families(self, user):
        return self.tastes.get(("families", user.id), lambda: tuple(favorite_families(self.sources.signals(user))))

    def _draw(self, albums, families):
        """Un tirage : la part des styles écoutés, puis les autres styles, complétés par ce qui reste, mélangés."""
        liked = [album for album in albums if family_of(album["genre"]) in families]
        others = [album for album in albums if family_of(album["genre"]) not in families]
        chosen = self._sample(liked, round(COMPILATION_COUNT * COMPILATION_STYLE_SHARE))
        chosen += self._sample(others, COMPILATION_COUNT - len(chosen))
        taken = {album["id"] for album in chosen}
        chosen += self._sample([album for album in albums if album["id"] not in taken], COMPILATION_COUNT - len(chosen))
        self.rng.shuffle(chosen)
        return chosen

    def _sample(self, albums, size):
        return self.rng.sample(albums, min(size, len(albums)))
