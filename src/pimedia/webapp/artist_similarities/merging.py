"""Union stable : une relation confirmée ne disparaît pas quand un fournisseur change sa réponse."""
from ...shared.text import normalize
from ...shared.providers.artists import ArtistIdentities
from .entities import SOURCES, ArtistSuggestion


def merge_sources(*groups):
    return tuple(source for source in SOURCES if any(source in group for group in groups))


def merge_provenance(left, right):
    sources = merge_sources(left.sources, right.sources)
    direct = {source for artist in (left, right) for source in artist.sources if source not in artist.reverse_sources}
    return sources, tuple(source for source in sources if source not in direct)


def relation_priority(artist):
    direct = [SOURCES.index(source) for source in artist.sources if source not in artist.reverse_sources]
    return min(direct) if direct else len(SOURCES) + min(SOURCES.index(source) for source in artist.sources)


def merge_suggestions(existing, incoming, seed):
    found = list(existing)
    identities = ArtistIdentities(found)
    for artist in incoming:
        if not normalize(artist.name) or normalize(artist.name) == normalize(seed):
            continue
        index = identities.match(artist)
        if index is None:
            found.append(artist)
            index = len(found) - 1
        else:
            old = found[index]
            sources, reverse = merge_provenance(old, artist)
            found[index] = ArtistSuggestion(old.name, old.mbid or artist.mbid, sources, reverse)
        identities.remember(index, found[index])
    return tuple(sorted(found, key=relation_priority))
