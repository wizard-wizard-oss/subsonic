"""Une pagination commune : proches et genres alimentent le même sélecteur."""
from collections import deque
from dataclasses import dataclass, replace

from ..library.catalog import PAGE_SIZE as LIBRARY_PAGE_SIZE
from ..subsonic import SubsonicError, SubsonicUnreachable
from .entities import AlbumPage, PAGE_SIZE, SUGGESTION_PAGES, SelectionCursor
from .selection import AlbumSelection


@dataclass(frozen=True)
class CandidateBatch:
    albums: tuple
    has_more: bool = False


class CandidatePages:
    def __init__(self, catalog):
        self.catalog = catalog

    def page(self, user, cursor, excluded=(), seen_albums=(), seen_artists=()):
        selection = AlbumSelection(excluded, seen_albums, seen_artists)
        pending, chunks, complete = deque(cursor.sources), {}, True
        while pending and len(selection.found) < PAGE_SIZE:
            source = pending.popleft()
            chunk = source.offset // LIBRARY_PAGE_SIZE if source.kind == 'genre' else 0
            key = source.kind, source.reference, chunk
            if key not in chunks:
                if len(chunks) == SUGGESTION_PAGES:
                    pending.appendleft(source)
                    break
                try:
                    chunks[key] = self.catalog.source_batch(user, source, chunk, cursor.rotation,
                                                             least_played_first=cursor.mode == 'family')
                except (SubsonicError, SubsonicUnreachable) as error:
                    if isinstance(error, SubsonicError) and error.code == 70:
                        chunks[key] = CandidateBatch(())
                        continue
                    pending.appendleft(source)
                    if not selection.found:
                        raise
                    complete = False                # albums déjà trouvés gardés, la suite a échoué
                    break
            batch = chunks[key]
            index = source.offset % LIBRARY_PAGE_SIZE if source.kind == 'genre' else source.offset
            album = batch.albums[index] if index < len(batch.albums) else None
            accepted = album is not None and selection.add(album)
            following = self._following(source, batch, index)
            if following is not None and not (accepted and source.kind == 'artist'):
                if cursor.mode == 'related' and source.kind == 'artist':
                    pending.appendleft(following)
                else:
                    pending.append(following)
        following = SelectionCursor(cursor.mode, tuple(pending), cursor.rotation) if pending else None
        return AlbumPage(tuple(selection.found), following, complete)

    @staticmethod
    def _following(source, batch, index):
        if index + 1 >= len(batch.albums) and not batch.has_more:
            if source.wrapped or source.start == 0:
                return None
            return replace(source, offset=0, wrapped=True)
        following = source.offset + 1
        if index >= len(batch.albums):
            following = (source.offset // LIBRARY_PAGE_SIZE + 1) * LIBRARY_PAGE_SIZE
        if source.wrapped and following >= source.start:
            return None
        return replace(source, offset=following)
