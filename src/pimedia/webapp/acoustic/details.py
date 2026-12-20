"""Mesures individuelles, encodées en float32 little-endian pour les futurs calculs."""
import struct
from dataclasses import dataclass

from .sampling import DIMENSIONS

# Ordre officiel des sorties model/Sigmoid (MSD MusiCNN v1).
TAG_LABELS = (
    'rock', 'pop', 'alternative', 'indie', 'electronic', 'female vocalists',
    'dance', '00s', 'alternative rock', 'jazz', 'beautiful', 'metal',
    'chillout', 'male vocalists', 'classic rock', 'soul', 'indie rock', 'Mellow',
    'electronica', '80s', 'folk', '90s', 'chill', 'instrumental',
    'punk', 'oldies', 'blues', 'hard rock', 'ambient', 'acoustic',
    'experimental', 'female vocalist', 'guitar', 'Hip-Hop', '70s', 'party',
    'country', 'easy listening', 'sexy', 'catchy', 'funk', 'electro',
    'heavy metal', 'Progressive rock', '60s', 'rnb', 'indie pop', 'sad',
    'House', 'happy',
)
TAG_COUNT = len(TAG_LABELS)
PASSAGE_BODY_LIMIT = 32768
MEL_BANDS = 96
CHROMA_BANDS = 12
ENVELOPE_RATE = 50  # blocs de 20 ms


def packed(values, size, maximum):
    if not isinstance(values, list) or len(values) != size or not all(
            type(value) in (float, int) and 0 <= value <= maximum for value in values):
        raise ValueError("acoustic detail")
    return struct.pack(f"<{size}f", *values)


@dataclass(frozen=True)
class PassageDetails:
    position: int
    seconds: int
    embedding: bytes
    tags: bytes
    features: bytes
    mel_mean: bytes
    mel_variance: bytes
    chroma: bytes
    envelope: bytes

    @classmethod
    def from_fields(cls, fields, position, seconds):
        return cls(position, seconds,
                   packed(fields.get("vector"), DIMENSIONS, 1e10),
                   packed(fields.get("tags"), TAG_COUNT, 1),
                   packed(fields.get("features"), 3, 1),
                   packed(fields.get("melMean"), MEL_BANDS, 1e10),
                   packed(fields.get("melVariance"), MEL_BANDS, 1e10),
                   packed(fields.get("chroma"), CHROMA_BANDS, 1),
                   packed(fields.get("envelope"), seconds*ENVELOPE_RATE, 1e10))
