"""Priorité des goûts personnels : écoutes, morceau repris, puis favoris du compte."""
from .entities import PersonalPage, SelectionPlan


class PersonalHome:
    def __init__(self, history, catalog, selections, compilations):
        self.history, self.catalog, self.selections = history, catalog, selections
        self.random_compilations = compilations

    def page(self, user, before=None):
        history = self.history.page(user, before)
        songs = tuple(song for entry in history.entries if (song := self.catalog.song(user, entry.song_id)))
        recent, seen = [], set()
        for song in songs:
            if not song.album_id or song.album_id in seen:
                continue
            seen.add(song.album_id)
            album = self.catalog.album(user, song.album_id)
            if album:
                recent.append(album)
        plan = self.selections.build(user) if before is None else SelectionPlan()
        first = next((row.albums for row in plan.rows if row.kind != "style"), ())
        return PersonalPage(plan.basis, plan.seed, tuple(recent), first, history.next_before, plan.rows, plan.exclusions)

    def selection_page(self, user, body):
        return self.selections.page(user, body)

    def compilations(self, user):
        return self.random_compilations.pick(user)
