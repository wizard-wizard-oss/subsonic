"""Albums en lice d'une campagne déjà autorisée : lus par pages (recherche dans le titre ou l'artiste) ou par
identifiants, et leurs pochettes, copiées en base à la première demande."""
from ...shared.text import normalize
from ..errors import AlbumVoteError
from .campaigns import is_identity
from .covers import subsonic_thumbnail
from .entities import ALBUMS_PAGE
from .fields import bounded_text
from .views import AlbumsPage


def page_offset(value, count):
    """Début d'une page : entier de 0 à `count` (nombre d'albums de la campagne), jamais négatif (`LIMIT -1`)."""
    if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value <= count:
        raise AlbumVoteError("votes.offset_invalid")
    return value


def chosen_ids(value, top_size):
    """Identifiants demandés un à un (albums d'un top) : une liste d'au plus `top_size` identifiants."""
    if not isinstance(value, list) or len(value) > top_size or not all(is_identity(ident) for ident in value):
        raise AlbumVoteError("votes.ids_invalid", max=top_size)
    return value


class CampaignAlbums:
    def __init__(self, repository, subsonic):
        self.repository, self.subsonic = repository, subsonic

    def page(self, campaign, offset, query):
        """ALBUMS_PAGE albums à partir de `offset`, triés par artiste puis titre ; `total` : ceux que trouve `query`."""
        key = normalize(bounded_text(query, "votes.search_invalid"))
        start = page_offset(offset, self.repository.album_count(campaign.id))
        return AlbumsPage(tuple(self.repository.albums_page(campaign.id, start, ALBUMS_PAGE, key)),
                          self.repository.albums_matching_count(campaign.id, key), start)

    def chosen(self, campaign, ids):
        """Les albums de la campagne parmi `ids` (les autres sont ignorés), par identifiant croissant."""
        found = tuple(self.repository.albums_by_ids(campaign.id, chosen_ids(ids, campaign.top_size)))
        return AlbumsPage(found, len(found), 0)

    def ranked(self, ballot):
        """Fiches des albums d'un vote, du premier au dernier rang."""
        by_id = {album.id: album for album in self.repository.albums_by_ids(ballot.campaign_id, ballot.album_ids)}
        return tuple(by_id[ident] for ident in ballot.album_ids if ident in by_id)

    def cover(self, user, campaign, album_id):
        """Vignette en base ; sinon lue dans Subsonic grâce à l'identifiant de pochette gardé, puis copiée en base.
        None (rien d'enregistré) si l'album n'a pas de pochette ou si Subsonic ne la donne pas : nouvel essai
        à la demande suivante."""
        if not is_identity(album_id):
            return None
        return self.repository.cover(campaign.id, album_id) or self._copied_cover(user, campaign.id, album_id)

    def _copied_cover(self, user, campaign_id, album_id):
        image = subsonic_thumbnail(self.subsonic, user, self.repository.cover_ref(campaign_id, album_id))
        if image:
            self.repository.save_cover(campaign_id, album_id, image)
        return image
