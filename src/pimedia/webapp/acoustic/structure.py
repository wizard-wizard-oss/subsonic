"""Descripteurs temporels approximatifs sur les passages successifs."""
import json
import math


def construct(previous, vector, features, index, final):
    # Énergie logarithmique normalisée, périodicité de l'enveloppe, position de son pic.
    if not isinstance(features, list) or len(features) != 3 or not all(
            type(x) in (float, int) and 0 <= x <= 1 for x in features):
        raise ValueError("features")
    norm = math.hypot(*vector)
    unit = [v/norm for v in vector]
    state = json.loads(previous) if previous else dict(n=0, energy=0., energy2=0., xy=0.,
                                                       repeat=0., texture=0., rhythm=0., period=0., period2=0., first=unit,last=unit)
    energy, rhythm, period = features
    if index:
        similarity = max(0., min(1., sum(a*b for a,b in zip(unit,state["last"]))))
        state["repeat"] += similarity
        state["texture"] += 1-similarity
    state["last"] = unit
    state["n"] += 1
    state["energy"] += energy
    state["energy2"] += energy*energy
    state["xy"] += index*energy
    state["rhythm"] += rhythm
    state["period"] += period
    state["period2"] += period*period
    if not final:
        return json.dumps(state,separators=(",",":")), None
    n = state["n"]
    trend = (state["xy"]-(n-1)*state["energy"]/2)*12/(n*(n+1)) if n>1 else 0
    dynamic = math.sqrt(max(0,state["energy2"]/n-(state["energy"]/n)**2))
    changes = max(1,n-1)
    drift = max(0.,min(1.,1-sum(a*b for a,b in zip(state["first"],unit))))
    consistency = math.sqrt(max(0,state["period2"]/n-(state["period"]/n)**2))
    return None, [state["repeat"]/changes, max(-1,min(1,trend)), drift,
                  dynamic, state["rhythm"]/n, state["period"]/n, consistency, state["texture"]/changes]
