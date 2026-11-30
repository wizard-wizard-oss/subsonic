"""Clés de tri et de recherche d'un album en lice, calculées une seule fois, à l'ajout (un par un ou en bloc)."""
from ...shared.text import normalize
from .entities import AlbumDraftRow

# `normalize` ne garde que lettres et chiffres : une clé de recherche (sans espace) ne chevauche jamais titre et
# artiste, et l'espace, rangé avant lettres et chiffres, trie « ABBA » avant « ABBAZ ».
KEY_SEPARATOR = " "


def album_draft(subsonic_id, title, artist, year, cover_ref):
    """Album à enregistrer : textes d'origine pour l'affichage ; tri par artiste puis titre ; recherche dans le titre
    ou l'artiste."""
    return AlbumDraftRow(subsonic_id, title, artist, year, cover_ref,
                         sort_key=normalize(artist) + KEY_SEPARATOR + normalize(title),
                         search_key=normalize(title) + KEY_SEPARATOR + normalize(artist))
