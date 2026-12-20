"""Familles de l'accueil : les sous-genres restent inchangés dans Subsonic."""
import re

from ...shared.text import normalize

# Une famille principale par tag composite ; les styles inconnus ne sont pas inventés.
FAMILIES = (
    ("hiphop", r"hip ?hop|rap|trap|boom ?bap|grime|drill"),
    ("metal", r"\w*metal\w*|doom|grindcore|deathcore|djent"),
    ("jazz", r"jazz|bebop|bop|fusion"),
    ("soul", r"soul|funk|r ?b|rnb|rhythm ?and ?blues|neo ?soul"),
    ("reggae", r"reggae|dub|ska|dancehall|rocksteady"),
    ("punk", r"\w*punk\w*|hardcore|oi|emo"),
    ("electronic", r"electro\w*|electronica|\w*techno\w*|\w*house\w*|\w*trance\w*|ambient|idm|edm|dubstep|drum ?and ?bass|trip ?hop|synthwave|industrial|disco"),
    ("rock", r"\w*rock\w*|stoner|grunge|shoegaze|psychedelic|psychedelique"),
    ("blues", r"blues"),
    ("classical", r"classical|classique|baroque|opera|symphonic"),
    ("folk", r"folk|folklore|celtic|celtique|acoustic|singer ?songwriter"),
    ("country", r"country|bluegrass|americana"),
    ("pop", r"\w*pop\w*|chanson|variete|varietes"),
    ("world", r"world|afrobeat|afrobeats|african|latin|salsa|bossa ?nova|flamenco"),
)


def family_of(genre):
    words = " ".join(normalize(word) for word in re.findall(r"[^\W_]+", str(genre or "")))
    return next((family for family, pattern in FAMILIES if re.search(r"\b(?:" + pattern + r")\b", words)), "")
