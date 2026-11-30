"""Campagnes de vote annuel : état effectif, points et classement (fonctions pures, sans base)."""
from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

from pimedia.shared.text import normalize
from pimedia.webapp.album_votes.entities import TIMEZONE


def effective_status(state, opens_on, closes_on, today):
    """`draft | upcoming | open | closed` d'après l'état stocké et le jour (dates ISO, jours entiers)."""
    if state != "open":
        return state
    if today > date.fromisoformat(closes_on):
        return "closed"
    if today < date.fromisoformat(opens_on):
        return "upcoming"
    return "open"


def points(top_size, rank):
    """Le rang 1 vaut `top_size` points, le dernier rang 1 point."""
    return top_size - rank + 1


@dataclass(frozen=True)
class Standing:
    album_id: int
    points: int
    rank_counts: tuple  # votes reçus au rang 1, 2, … `top_size`
    voters: int


def rank_standings(albums, picks, top_size):
    """Classement des albums (objets à `id` et `artist`) d'après `picks` = (ballot_id, rank, album_id).

    Égalité : plus de votes n°1, puis plus de votants, puis artiste (clé `normalize`), puis identifiant.
    """
    counts = {album.id: [0] * top_size for album in albums}
    voters = {album.id: set() for album in albums}
    for ballot_id, rank, album_id in picks:
        if album_id in counts and 1 <= rank <= top_size:
            counts[album_id][rank - 1] += 1
            voters[album_id].add(ballot_id)
    standings = {album.id: Standing(album.id, sum(points(top_size, rank) * n for rank, n in enumerate(counts[album.id], 1)),
                                    tuple(counts[album.id]), len(voters[album.id])) for album in albums}
    artists = {album.id: normalize(album.artist) for album in albums}
    return sorted(standings.values(), key=lambda s: (-s.points, -s.rank_counts[0], -s.voters, artists[s.album_id],
                                                     s.album_id))


def today_in_paris(clock):
    """Jour civil à Paris ; `clock` renvoie des secondes depuis l'époque (convention `clock=time.time`)."""
    return datetime.fromtimestamp(clock(), ZoneInfo(TIMEZONE)).date()
