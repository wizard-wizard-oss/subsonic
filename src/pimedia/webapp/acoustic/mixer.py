"""Classement pondéré des titres analysés, avec trois axes indépendants."""
import heapq
import json
import math
from ..personal_home.families import family_of
from functools import lru_cache

AXES = ("genre", "texture", "construction")
DEFAULT_WEIGHTS = dict.fromkeys(AXES, 1)
QUICK_WEIGHTS = dict(zip(AXES, (4, 5, 0)))
MAX_WEIGHT = 5
MIX_SIZE = 30
CANDIDATE_PAGE = 256


def weights_from(body):
    values = body.get("weights", QUICK_WEIGHTS)
    if not isinstance(values, dict) or set(values) != set(AXES):
        raise ValueError("weights")
    result = tuple(values[key] for key in AXES)
    if any(type(x) is not int or not 0 <= x <= MAX_WEIGHT for x in result) or not any(result):
        raise ValueError("weights")
    return result


def weighted_score(scores, weights):
    return sum(s*w for s,w in zip(scores,weights))/sum(weights)


@lru_cache(maxsize=1024)
def genre_score(a,b):
    if not a or not b:
        return 0.
    if a == b:
        return 1.
    family = family_of(a)
    return .5 if family and family == family_of(b) else 0.


def texture_score(a,b):
    return sum(x*y for x,y in zip(a,b))/(math.hypot(*a)*math.hypot(*b) or 1)


def construction_score(a,b):
    # Le domaine du crescendo est [-1,1], les autres descripteurs sont dans [0,1].
    differences = [abs(x-y)/(2 if i==1 else 1) for i,(x,y) in enumerate(zip(a,b))]
    return 1-sum(differences)/len(differences)


def scored_titles(seed, rows, weights):
    construction = json.loads(seed.construction) if seed.construction else None
    for candidate in rows:
        use_construction = bool(construction and candidate.construction)
        partial = bool(weights[2] and not use_construction)
        active = weights if not partial else (*weights[:2], 0)
        if not any(active):
            continue
        scores = (genre_score(seed.genre, candidate.genre), texture_score(seed.vector, candidate.vector),
                  construction_score(construction, json.loads(candidate.construction)) if use_construction and active[2] else 0)
        yield (not partial, weighted_score(scores, active), candidate.song)


def rank(seed, rows, weights):
    """Parcours en lots classés de taille bornée, poursuivi seulement si le mix en a besoin."""
    before = None
    while True:
        scores = (score for score in scored_titles(seed, rows(), weights) if before is None or score < before)
        batch = heapq.nlargest(MIX_SIZE, scores)
        for complete, _, song in batch:
            yield song, not complete
        if len(batch) < MIX_SIZE:
            return
        before = batch[-1]
