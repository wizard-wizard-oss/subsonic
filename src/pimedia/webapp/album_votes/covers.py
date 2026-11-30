"""Vignette de pochette d'un album en lice, demandée à Subsonic (côté COVER_SIZE) avant d'être copiée en base : seule
une image d'au plus COVER_MAX_BYTES est gardée."""
from ..subsonic import Credentials, SubsonicUnreachable
from .entities import COVER_MAX_BYTES, COVER_SIZE


def subsonic_thumbnail(subsonic, user, cover_ref):
    """Octets de l'image, ou None : pas d'identifiant de pochette, Subsonic en panne, réponse qui n'est pas une image
    ou trop grande."""
    if not cover_ref:
        return None
    try:
        upstream = subsonic.open(Credentials.of(user), "getCoverArt", [("id", cover_ref), ("size", COVER_SIZE)])
    except SubsonicUnreachable:
        return None
    try:
        return accepted_image(upstream)
    except OSError:
        return None
    finally:
        upstream.close()


def accepted_image(upstream):
    """Corps d'une réponse 200 `image/*` non vide d'au plus COVER_MAX_BYTES (lecture bornée), sinon None."""
    mime = (upstream.headers.get("Content-Type") or "").split(";")[0].strip().lower()
    if upstream.status != 200 or not mime.startswith("image/"):
        return None
    body = upstream.read(COVER_MAX_BYTES + 1)
    return body if 0 < len(body) <= COVER_MAX_BYTES else None
