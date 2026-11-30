"""Vignette de pochette d'un album en lice, demandée à Subsonic (côté COVER_SIZE) avant d'être copiée en base : seule
une image d'au plus COVER_MAX_BYTES est gardée."""
from ..subsonic import BODY_READ_ERRORS, Credentials, SubsonicUnreachable
from .entities import COVER_MAX_BYTES, COVER_SIZE

RASTER_TYPES = ("image/jpeg", "image/png", "image/webp", "image/gif")  # ni SVG (script possible) ni autre format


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
    except BODY_READ_ERRORS:
        return None
    finally:
        upstream.close()


def accepted_image(upstream):
    """Corps d'une réponse 200 de type raster, non vide, d'au plus COVER_MAX_BYTES (lecture bornée) et complet (aussi
    long que son Content-Length s'il est annoncé), sinon None."""
    mime = (upstream.headers.get("Content-Type") or "").split(";")[0].strip().lower()
    if upstream.status != 200 or mime not in RASTER_TYPES:
        return None
    body = upstream.read(COVER_MAX_BYTES + 1)
    announced = upstream.headers.get("Content-Length")
    if announced is not None and announced.strip() != str(len(body)):
        return None
    return body if 0 < len(body) <= COVER_MAX_BYTES else None
