"""Administration des campagnes de vote (comptes admin seulement) : réglages, albums en lice, ouverture, clôture."""
from dataclasses import replace
from datetime import date

from ..errors import AlbumVoteError, Forbidden
from ..library.folders import NOT_FOUND
from ..subsonic import Credentials, SubsonicError, SubsonicUnreachable
from .entities import COVER_SIZE
from .campaigns import ACTIVE, is_identity
from .fields import campaign_fields, day


def require_admin(user):
    if not user.is_admin:
        raise Forbidden()


class CampaignAdmin:
    """`lock` : le verrou des écritures du vote (cf. AlbumVotes) ; chaque changement d'état, de taille ou de retrait
    d'album vérifie ses règles et écrit sous ce verrou, pour qu'aucune autre écriture ne se glisse entre les deux."""

    def __init__(self, repository, library, subsonic, lookup, clock, lock):
        self.repository, self.library, self.subsonic = repository, library, subsonic
        self.lookup, self.clock, self.lock = lookup, clock, lock

    def create(self, user, sent):
        require_admin(user)
        return self.repository.create_campaign(dict(campaign_fields(sent), state="draft"), int(self.clock()))

    def update(self, user, campaign_id, sent):
        """Réglages envoyés (noms de l'API) par-dessus les actuels ; l'état ne change pas ici."""
        require_admin(user)
        with self.lock:
            campaign = self.lookup.existing(campaign_id)
            fields = campaign_fields(sent, campaign)
            self._check_top_size(campaign, fields["top_size"])
            self._check_alone(campaign, replace(campaign, **fields))
            return self.repository.update_campaign(campaign.id, dict(fields, state=campaign.state))

    def add_album(self, user, campaign_id, subsonic_id):
        """Copie titre, artiste, année et vignette : la campagne ne dépend plus de Subsonic ensuite."""
        require_admin(user)
        campaign = self.lookup.existing(campaign_id)
        album = self._library_album(user, subsonic_id)
        return self.repository.add_album(campaign.id, album["id"], album["name"], album["artist"], album["year"],
                                         self._thumbnail(user, album["coverId"]))

    def remove_album(self, user, campaign_id, album_id):
        """Retrait permis tant qu'aucun vote n'existe, sans descendre sous `top_size` albums si la campagne est ouverte
        (ou à venir) ; False si l'album n'est pas dans la campagne."""
        require_admin(user)
        with self.lock:
            campaign = self.lookup.existing(campaign_id)
            if self.repository.ballot_count(campaign.id):
                raise AlbumVoteError("votes.albums_locked")
            if self.lookup.status(campaign) in ACTIVE and len(self.repository.albums(campaign.id)) <= campaign.top_size:
                raise AlbumVoteError("votes.not_enough_albums", count=campaign.top_size)
            return is_identity(album_id) and self.repository.remove_album(campaign.id, album_id)

    def open(self, user, campaign_id):
        """Ouverture manuelle d'un brouillon (jamais automatique)."""
        require_admin(user)
        with self.lock:
            campaign = self.lookup.existing(campaign_id)
            if campaign.state != "draft":
                raise AlbumVoteError("votes.not_draft")
            self._check_can_open(campaign, campaign.closes_on)
            return self.repository.set_state(campaign.id, "open")

    def close(self, user, campaign_id):
        require_admin(user)
        with self.lock:
            campaign = self.lookup.existing(campaign_id)
            if campaign.state != "open":
                raise AlbumVoteError("votes.not_open")
            return self.repository.set_state(campaign.id, "closed")

    def reopen(self, user, campaign_id, closes_on):
        """Rouvre une campagne close jusqu'à `closes_on` (aujourd'hui ou plus tard) ; les votes restent valables."""
        require_admin(user)
        with self.lock:
            campaign = self.lookup.existing(campaign_id)
            if self.lookup.status(campaign) != "closed":
                raise AlbumVoteError("votes.not_closed")
            fields = campaign_fields({"closesOn": day(closes_on)}, campaign)
            self._check_can_open(campaign, fields["closes_on"])
            return self.repository.update_campaign(campaign.id, dict(fields, state="open"))

    def _check_top_size(self, campaign, top_size):
        if top_size == campaign.top_size:
            return
        if self.repository.ballot_count(campaign.id):
            raise AlbumVoteError("votes.top_size_locked")
        if campaign.state == "open":
            self._check_enough_albums(campaign.id, top_size)

    def _check_can_open(self, campaign, closes_on):
        """Une date de clôture passée, trop peu d'albums ou une autre campagne ouverte empêchent l'ouverture."""
        if date.fromisoformat(closes_on) < self.lookup.today():
            raise AlbumVoteError("votes.closes_on_past")
        self._check_enough_albums(campaign.id, campaign.top_size)
        self._check_no_other_open(campaign.id)

    def _check_alone(self, campaign, changed):
        """Des dates repoussées ne rouvrent pas une campagne close d'elle-même à côté d'une autre ouverte, ni avec trop
        peu d'albums."""
        if campaign.state == "open" and self.lookup.status(changed) in ACTIVE:
            self._check_enough_albums(campaign.id, changed.top_size)
            self._check_no_other_open(campaign.id)

    def _check_no_other_open(self, campaign_id):
        other = self.lookup.active(ignored_id=campaign_id)
        if other:
            raise AlbumVoteError("votes.already_open", campaign=other.title)

    def _check_enough_albums(self, campaign_id, top_size):
        if len(self.repository.albums(campaign_id)) < top_size:
            raise AlbumVoteError("votes.not_enough_albums", count=top_size)

    def _library_album(self, user, subsonic_id):
        """Carte de l'album dans la bibliothèque (`album_card`) ; AlbumVoteError s'il n'existe pas."""
        if not isinstance(subsonic_id, str) or not subsonic_id.strip():
            raise AlbumVoteError("votes.album_not_found")
        try:
            album = self.library.album_brief(user, subsonic_id)
        except SubsonicError as error:
            if error.code != NOT_FOUND:
                raise
            raise AlbumVoteError("votes.album_not_found") from None
        if not album.get("id"):
            raise AlbumVoteError("votes.album_not_found")
        return album

    def _thumbnail(self, user, cover_id):
        """Vignette JPEG réduite par Subsonic, ou None (pas de pochette, Subsonic en panne) : l'ajout réussit quand même."""
        if not cover_id:
            return None
        try:
            upstream = self.subsonic.open(Credentials.of(user), "getCoverArt", [("id", cover_id), ("size", COVER_SIZE)])
        except SubsonicUnreachable:
            return None
        try:
            return (upstream.read() or None) if upstream.status == 200 else None
        except OSError:
            return None
        finally:
            upstream.close()
