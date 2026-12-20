"""Profil MusiCNN par passages réguliers, accumulé en précision flottante jusqu’au dernier passage."""
import math
import struct

DIMENSIONS = 200
MODEL_SAMPLE_RATE = 16000
INTERVALS = ((180, 30), (360, 20), (600, 15), (float("inf"), 10))
INTERVAL = INTERVALS[0][1]

def interval_for(duration):
    return next(step for upper, step in INTERVALS if duration <= upper)

SECONDS = 5
FAST_BYTES = 64 * 1024 * 1024
FAST_DURATION = 1200
RATE_SECONDS = 60
ACTIVE_SECONDS = 120
PACKED = struct.Struct(f"<{DIMENSIONS}f")


def aggregate(previous, vector, seconds, final):
    if not isinstance(vector, list) or len(vector) != DIMENSIONS or not all(
            type(v) in (int, float) and 0 <= v <= 1e10 for v in vector):
        raise ValueError("vector")
    norm = math.hypot(*vector)
    if not norm:
        raise ValueError("vector")
    summed = list(PACKED.unpack(previous)) if previous else [0.] * DIMENSIONS
    for i, value in enumerate(vector):
        summed[i] += seconds * value / norm
    if final:
        length = math.hypot(*summed)
        return bytes(round(255*v/length) for v in summed)
    return PACKED.pack(*summed)
