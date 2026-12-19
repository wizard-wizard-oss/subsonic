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


def rank(seed, rows, weights, limit=MIX_SIZE-1):
    _, vector, genre, structure = seed
    construction = json.loads(structure) if structure else None
    complete, fallback = [], []
    for key,v,g,s in rows:
        use_construction = bool(construction and s)
        partial = bool(weights[2] and not use_construction)
        active = weights if not partial else (*weights[:2],0)
        if not any(active):
            continue
        scores = (genre_score(genre,g), texture_score(vector,v),
                  construction_score(construction,json.loads(s)) if use_construction and active[2] else 0)
        heap = fallback if partial else complete
        item = weighted_score(scores,active), key
        if len(heap) < limit:
            heapq.heappush(heap,item)
        else:
            heapq.heappushpop(heap,item)
    ranked = [(key,False) for _,key in sorted(complete,reverse=True)]
    ranked += [(key,True) for _,key in sorted(fallback,reverse=True)[:limit-len(ranked)]]
    return ranked
