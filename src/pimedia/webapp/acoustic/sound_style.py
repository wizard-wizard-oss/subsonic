"""Familles et présence vocale estimées à partir des sorties MusiCNN, indépendamment des tags ID3."""
from .details import TAG_LABELS


FAMILY_TAGS = {
    "electronic": ("electronic", "electronica", "electro", "House"),
    "rock": ("rock", "alternative rock", "indie rock", "classic rock", "hard rock", "Progressive rock"),
    "metal": ("metal", "heavy metal"),
    "soul": ("funk", "soul", "rnb"),
    "hiphop": ("Hip-Hop",),
    "jazz": ("jazz",),
    "folk": ("folk", "acoustic", "country"),
    "pop": ("pop", "indie pop"),
    "punk": ("punk",),
    "blues": ("blues",),
}
VOCAL_TAGS = ("male vocalists", "female vocalists", "female vocalist")
FAMILY_INDICES = {family: tuple(TAG_LABELS.index(tag) for tag in tags) for family,tags in FAMILY_TAGS.items()}
VOCAL_INDICES = tuple(TAG_LABELS.index(tag) for tag in VOCAL_TAGS)


def dominant_family(tags, minimum, margin):
    if not tags:
        return ""
    groups=sorted(((max(tags[i] for i in indices),family) for family,indices in FAMILY_INDICES.items()),
                  reverse=True)
    (score,family),(second,_)=groups[:2]
    return family if score>=minimum and score-second>=margin else ""


def vocal_strength(tags):
    return max(tags[i] for i in VOCAL_INDICES) if tags else None
