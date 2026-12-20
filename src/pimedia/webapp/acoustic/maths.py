"""Mesures réutilisables, indépendantes du genre et de la sélection du mix."""
import math
from dataclasses import dataclass
from itertools import accumulate
from operator import mul
from statistics import mean


@dataclass(frozen=True)
class Pulse:
    period: float
    phase: float
    confidence: float

    @property
    def bpm(self):
        return 60 / self.period


class AcousticMath:
    @staticmethod
    def cosine(a, b):
        return sum(map(mul,a,b))/(math.hypot(*a)*math.hypot(*b) or 1)

    @staticmethod
    def distance(a, b):
        return 1 - max(-1., min(1., AcousticMath.cosine(a, b)))

    @staticmethod
    def slerp(a, b, t):
        """Interpolation sur des signatures MusiCNN non nulles et positives."""
        left, right = math.hypot(*a), math.hypot(*b)
        if not left or not right or len(a) != len(b):
            raise ValueError("signature")
        a, b = [v/left for v in a], [v/right for v in b]
        angle = math.acos(max(-1., min(1., AcousticMath.cosine(a, b))))
        if angle < 1e-8:
            return tuple(a)
        return tuple((math.sin((1-t)*angle)*x + math.sin(t*angle)*y)/math.sin(angle)
                     for x, y in zip(a, b))

    @staticmethod
    def low_band_share(mel, fraction):
        """Part des premiers canaux mel, utilisée comme approximation des graves."""
        return sum(mel[:round(len(mel)*fraction)])/(sum(mel) or 1)

    @staticmethod
    def distribution(values):
        total = sum(values)
        return tuple(value/total for value in values) if total else tuple(0. for _ in values)

    @staticmethod
    def wasserstein(a, b):
        """Transport sur des bandes mel ordonnées, normalisé par leur nombre."""
        left, right = map(AcousticMath.distribution, (a, b))
        return sum(abs(x-y) for x, y in zip(accumulate(left), accumulate(right)))/max(1, len(left)-1)

    @staticmethod
    def spectral_entropy(values):
        probabilities = AcousticMath.distribution(values)
        return -sum(p*math.log2(p) for p in probabilities if p)/math.log2(max(2, len(values)))

    @staticmethod
    def spectral_centroid(values):
        """Position moyenne sur les bandes mel, proxy de la brillance du timbre."""
        probabilities=AcousticMath.distribution(values)
        return sum(index*value for index,value in enumerate(probabilities))/max(1,len(probabilities)-1)

    @staticmethod
    def jensen_shannon(a, b):
        left, right = map(AcousticMath.distribution, (a, b))
        middle = [(x+y)/2 for x, y in zip(left, right)]
        return sum(p*math.log2(p/m)/2 for distribution in (left,right)
                   for p,m in zip(distribution,middle) if p and m)

    @staticmethod
    def spectral_flux(sequence):
        distances = [AcousticMath.distance(a,b) for a,b in zip(sequence, sequence[1:])]
        return mean(distances) if distances else 0.

    @staticmethod
    def sequence_distance(a, b, cost=lambda x,y: abs(x-y)):
        """DTW normalisé par la longueur du chemin, pour des profils échantillonnés."""
        if not a or not b:
            raise ValueError("sequence")
        previous = [(0.,0)]+[(math.inf,0)]*len(b)
        for value in a:
            row = [(math.inf,0)]
            for index, other in enumerate(b, 1):
                distance, length = min(previous[index-1], previous[index], row[-1])
                row.append((distance+cost(value,other), length+1))
            previous = row
        distance, length = previous[-1]
        return distance/length

    @staticmethod
    def percussivity(envelope, scale):
        attacks = [max(0., b-a) for a,b in zip(envelope,envelope[1:])]
        return min(1., scale*math.hypot(*attacks)/(math.hypot(*envelope) or 1))

    @staticmethod
    def intensity(energy, attacks, bass, entropy, weights):
        """Approximation de la puissance perçue, au-delà du niveau RMS seul."""
        return sum(value*weight for value,weight in zip((energy,attacks,bass,entropy),weights))/sum(weights)

    @staticmethod
    def quantile(values, fraction):
        ordered=sorted(values)
        index=fraction*(len(ordered)-1)
        left=math.floor(index)
        right=math.ceil(index)
        return ordered[left]+(ordered[right]-ordered[left])*(index-left)

    @staticmethod
    def pulse(envelope, rate, minimum_bpm, maximum_bpm, minimum_confidence):
        """Pulsation candidate issue des attaques RMS d'un court passage."""
        attacks = [max(0., b-a) for a, b in zip(envelope, envelope[1:])]
        if not any(attacks):
            return None
        low = max(1, math.floor(60*rate/maximum_bpm))
        high = min(math.ceil(60*rate/minimum_bpm), len(attacks)//2)
        scores = {lag: AcousticMath.cosine(attacks[lag:], attacks[:-lag])
                  for lag in range(low-1, high+2) if 0 < lag < len(attacks)}
        peaks = [lag for lag in range(low, high+1)
                 if scores.get(lag, 0) >= max(scores.get(lag-1, 0), scores.get(lag+1, 0))]
        if not peaks:
            return None
        best = max(peaks, key=scores.get)
        if scores[best] < minimum_confidence:
            return None
        left, center, right = (scores.get(best+i, 0.) for i in (-1, 0, 1))
        curvature = left-2*center+right
        offset = .5*(left-right)/curvature if curvature else 0.
        period = (best + max(-.5, min(.5, offset)))/rate
        return AcousticMath.pulse_phase(attacks, rate, period, center, minimum_confidence)

    @staticmethod
    def pulse_phase(attacks, rate, period, confidence, minimum_confidence):
        angles = [2*math.pi*(i+1)/(rate*period) for i in range(len(attacks))]
        x = sum(value*math.cos(angle) for value, angle in zip(attacks, angles))
        y = sum(value*math.sin(angle) for value, angle in zip(attacks, angles))
        strength = min(confidence, math.hypot(x, y)/sum(attacks))
        if strength < minimum_confidence:
            return None
        return Pulse(period, (math.atan2(y, x)/(2*math.pi) % 1)*period, strength)

    @staticmethod
    def direction_penalty(previous, candidate, tolerance=0.):
        return max(0., previous-candidate-tolerance)

    @staticmethod
    def tempo_ratio(source, target, allow_octaves=False):
        ratios = [source/target]
        if allow_octaves:
            ratios += [ratios[0]*2, ratios[0]/2]
        return min(ratios, key=lambda value: abs(math.log(value)))
