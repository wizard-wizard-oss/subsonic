"""Validation commune des identifiants de bibliothèque reçus par le site."""
import re

ITEM_ID_MAX = 100
ITEM_ID = re.compile(rf"^[\w-]{{1,{ITEM_ID_MAX}}}$")


def item_id(value):
    value = value or ""
    if not isinstance(value, str) or not ITEM_ID.fullmatch(value):
        raise ValueError("identifiant")
    return value
