"""Projection des anciens XML de Subsonic et union des relations Last.fm conservées."""
import math
import xml.etree.ElementTree as ET

from ...shared.text import normalize
from ...shared.providers.artists import ArtistIdentities
from .lastfm_entities import PreservedSimilarArtists, SimilarArtist, valid_mbid

PREFIX = "lastfm-preserved:"
STATE_KEY = PREFIX + "state"
SIMILAR_PREFIX = PREFIX + "similar:"


def similar_key(name):
    return SIMILAR_PREFIX + normalize(name)


def read_similar_xml(payload):
    if b"<!DOCTYPE" in payload.upper():
        return None
    try:
        root = ET.fromstring(payload)
    except ET.ParseError:
        return None
    group = root.find("similarartists")
    if root.tag != "lfm" or root.get("status") != "ok" or group is None:
        return None
    name = (group.get("artist") or "").strip()
    if not name:
        return None
    artists = []
    for node in group.findall("artist"):
        neighbour = (node.findtext("name") or "").strip()
        if not neighbour or normalize(neighbour) == normalize(name):
            continue
        try:
            score = float(node.findtext("match") or 0)
        except ValueError:
            score = 0
        score = score if math.isfinite(score) else 0
        artists.append(SimilarArtist(neighbour, valid_mbid(node.findtext("mbid")), score))
    return PreservedSimilarArtists(name, tuple(artists))


def merge_similar(existing, incoming):
    """Garde l'ordre et les libellés existants ; ajoute les relations et identifiants manquants."""
    found = list(existing.artists) if existing else []
    identities = ArtistIdentities(found)
    for artist in incoming.artists:
        index = identities.match(artist)
        if index is None:
            found.append(artist)
            index = len(found) - 1
        else:
            old = found[index]
            found[index] = SimilarArtist(old.name, old.mbid or artist.mbid, max(old.match, artist.match))
        identities.remember(index, found[index])
    return PreservedSimilarArtists(existing.name if existing else incoming.name, tuple(found))
