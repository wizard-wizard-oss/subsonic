"""Propose quelques rapprochements sur un échantillon borné, sans comparer tout le catalogue."""
import heapq
import math
from itertools import combinations

from .entities import Pair, Pairs
from ..subsonic import SubsonicError

SAMPLE_SIZE = 100
PAIR_COUNT = 5


def acoustic_pairs(rows, song):
    norms = [(key, vector, artist, genre, math.hypot(*vector)) for key, vector, artist, genre in rows]
    ranked = heapq.nlargest(PAIR_COUNT * SAMPLE_SIZE, (
        (bool(g1 and g2 and g1 != g2), sum(a*b for a,b in zip(v1,v2))/(n1*n2), k1,k2)
        for (k1,v1,a1,g1,n1),(k2,v2,a2,g2,n2) in combinations(norms, 2)
        if a1 and a2 and a1 != a2 and n1 and n2))
    pairs, used = [], set()
    for different, score, first, second in ranked:
        if first in used or second in used:
            continue
        try:
            resolved = [song(first), song(second)]
        except SubsonicError:
            continue
        pairs.append(Pair(resolved, round(min(1,score)*100,1), different))
        used.update((first,second))
        if len(pairs) == PAIR_COUNT:
            break
    return Pairs(pairs)
