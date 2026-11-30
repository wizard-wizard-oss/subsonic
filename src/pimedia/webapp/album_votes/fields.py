"""Réglages d'une campagne envoyés par l'admin (noms de l'API, cf. CAMPAIGN_FIELDS) : lecture et validation."""
import re
from datetime import date

from ..errors import AlbumVoteError
from .entities import CAMPAIGN_FIELDS, DEFAULT_TOP_SIZE, DEFAULT_VISIBILITY, TITLE_MAX, TOP_SIZES, VISIBILITIES

ISO_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
YEARS = range(1000, 10000)
DEFAULTS = {"top_size": DEFAULT_TOP_SIZE, "results_visibility": DEFAULT_VISIBILITY}


def campaign_fields(sent, current=None):
    """Réglages complets, aux noms du dépôt : `sent` par-dessus la campagne `current` (ou les valeurs par défaut)."""
    if not isinstance(sent, dict):
        raise AlbumVoteError("votes.fields_invalid")
    base = {name: getattr(current, name) for _, name in CAMPAIGN_FIELDS} if current else dict(DEFAULTS)
    merged = dict(base, **{name: sent[api] for api, name in CAMPAIGN_FIELDS if api in sent})
    fields = dict(title=title(merged.get("title")), year=year(merged.get("year")),
                  top_size=top_size(merged.get("top_size")), opens_on=day(merged.get("opens_on")),
                  closes_on=day(merged.get("closes_on")),
                  results_visibility=visibility(merged.get("results_visibility")))
    if fields["opens_on"] > fields["closes_on"]:
        raise AlbumVoteError("votes.dates_invalid")
    return fields


def day(value):
    """Jour ISO strict `YYYY-MM-DD` (une date valide), renvoyé tel quel."""
    if not isinstance(value, str) or not ISO_DAY.fullmatch(value):
        raise AlbumVoteError("votes.date_invalid")
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise AlbumVoteError("votes.date_invalid") from None


def title(value):
    text = value.strip() if isinstance(value, str) else ""
    if not 0 < len(text) <= TITLE_MAX:
        raise AlbumVoteError("votes.title_invalid", max=TITLE_MAX)
    return text


def year(value):
    number = integer(value)
    if number not in YEARS:
        raise AlbumVoteError("votes.year_invalid")
    return number


def top_size(value):
    number = integer(value)
    if number not in TOP_SIZES:
        raise AlbumVoteError("votes.top_size_invalid")
    return number


def visibility(value):
    if value not in VISIBILITIES:
        raise AlbumVoteError("votes.visibility_invalid")
    return value


def integer(value):
    """Entier envoyé en nombre ou en texte de chiffres (champ de formulaire) ; None sinon."""
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return None
