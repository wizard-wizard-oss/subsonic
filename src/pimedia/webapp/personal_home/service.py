"""Priorité des goûts personnels : écoutes, morceau repris, puis favoris du compte."""
from .entities import PAGE_SIZE, RecentAlbumsPage, RECENT_HISTORY_PAGES


class PersonalHome:
    def __init__(self, history, catalog, selections, compilations):
        self.history, self.catalog, self.home_selections = history, catalog, selections
        self.random_compilations = compilations

    def page(self, user, before=None, collective=False):
        """Albums écoutés récemment. Plusieurs titres d'un même album occupent une page d'historique : les pages
        suivantes sont lues (au plus RECENT_HISTORY_PAGES) jusqu'à remplir une rangée d'albums différents."""
        recent, seen = [], set()
        for _ in range(RECENT_HISTORY_PAGES):
            history = self.history.page(user, before, collective=collective)
            recent.extend(self._new_albums(user, history.entries, seen))
            before = history.next_before
            if len(recent) >= PAGE_SIZE or before is None:
                break
        if collective:
            recent = self.catalog.with_comments(user, recent)
        return RecentAlbumsPage(tuple(recent), before)

    def _new_albums(self, user, entries, seen):
        albums = []
        for entry in entries:
            song = self.catalog.song(user, entry.song_id)
            if not song or not song.album_id or song.album_id in seen:
                continue
            seen.add(song.album_id)
            if album := self.catalog.album(user, song.album_id):
                albums.append(album)
        return albums

    def selections(self, user):
        return self.home_selections.build(user)

    def selection_page(self, user, body):
        return self.home_selections.page(user, body)

    def compilations(self, user):
        return self.random_compilations.pick(user)
