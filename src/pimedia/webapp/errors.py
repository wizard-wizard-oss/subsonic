"""Erreurs de droits du domaine, levées par les services et traduites en réponses HTTP par app.error_reply."""


class Unauthorized(Exception):
    pass


class Forbidden(Exception):
    pass


class MissingRight(Forbidden):
    """Le compte Subsonic n'a pas ce droit (télécharger, écouter, playlists, noter et commenter…)."""


class AlbumVoteError(ValueError):
    """Refus d'une règle du vote annuel : `code` = clé de texte (« votes.not_open »), `params` = valeurs du texte."""

    def __init__(self, code, **params):
        super().__init__(code)
        self.code, self.params = code, params
