"""Albums de départ des rangées « Parce que vous avez écouté… » : un départ par album écouté, pas par titre.

Les titres d'un même album sont regroupés dans l'ordre de leur première écoute : l'album prend le style le plus écouté
parmi ses titres (une compilation n'en étiquette souvent qu'une partie). Plusieurs artistes sur un album en font une
compilation : pas d'artiste de départ, donc pas d'artistes proches, seulement le style. Les rangées ne changent ainsi
plus d'un titre à l'autre d'un même album."""
from collections import Counter
from dataclasses import replace

from ...shared.text import normalize
from .entities import TasteSignal
from .families import family_of


def album_starts(signals):
    """Départs candidats, du plus récent au plus ancien (HomeSelections en essaie au plus SEED_ATTEMPTS)."""
    groups = {}
    for signal in signals:
        groups.setdefault((signal.basis, signal.seed.album_id or signal.seed.id), []).append(signal)
    return tuple(_album_start(group) for group in groups.values())


def accepts_another(start, families):
    """Après une première rangée, une autre ne vient que d'une grande famille connue et pas encore montrée."""
    family = family_of(start.seed.genre)
    return bool(family) and family not in families


def _album_start(group):
    first = group[0]
    if len(group) == 1:
        return first
    seed = replace(first.seed, id=first.seed.album_id, title="", genre=_main_genre(group))
    if len({normalize(signal.seed.artist) for signal in group if signal.seed.artist}) > 1:
        seed = replace(seed, artist="", artist_id="")       # compilation : l'artiste de l'album est lu à part
    return TasteSignal(seed, first.basis, sum(signal.plays for signal in group))


def _main_genre(group):
    plays = Counter()
    for signal in group:
        if signal.seed.genre:
            plays[signal.seed.genre] += signal.plays
    return max(plays.items(), key=lambda item: (item[1], item[0]))[0] if plays else ""
