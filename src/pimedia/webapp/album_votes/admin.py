"""Administration des campagnes de vote (comptes admin seulement) : réglages, albums en lice (un par un ou trouvés par
filtres), ouverture, clôture."""
from dataclasses import replace
from datetime import date

from ..errors import AlbumVoteError, Forbidden
from ..library.folders import NOT_FOUND
from ..subsonic import Credentials, SubsonicError, SubsonicUnreachable
from .entities import COVER_SIZE, FIND_CAP, FIND_PAGE, MAX_ALBUMS
from .campaigns import ACTIVE, is_identity
from .fields import campaign_fields, day
from .finder import Filters, FoundAlbum, Selection
from .views import AddResult, FoundPage, Genres


def require_admin(user):
    if not user.is_admin:
        raise Forbidden()


def found_offset(value):
    """Début d'une page de résultats de recherche : entier de 0 à FIND_CAP."""
    if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value <= FIND_CAP:
        raise AlbumVoteError("votes.offset_invalid")
    return value


class CampaignAdmin:
    """`lock` : le verrou des écritures du vote (cf. AlbumVotes) ; chaque changement d'état, de taille ou de retrait
    d'album vérifie ses règles et écrit sous ce verrou, pour qu'aucune autre écriture ne se glisse entre les deux."""

    def __init__(self, repository, library, subsonic, lookup, clock, lock, finder):
        self.repository, self.library, self.subsonic = repository, library, subsonic
        self.lookup, self.clock, self.lock, self.finder = lookup, clock, lock, finder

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
        """Copie titre, artiste, année, identifiant de pochette et vignette : la campagne ne dépend plus de Subsonic
        ensuite. Un album déjà en lice est renvoyé tel quel ; un nouveau est refusé au-delà de MAX_ALBUMS."""
        require_admin(user)
        campaign = self.lookup.existing(campaign_id)
        draft = FoundAlbum.from_card(self._library_album(user, subsonic_id)).draft()
        thumbnail = self._thumbnail(user, draft.cover_ref)
        with self.lock:
            if draft.subsonic_id not in self.repository.known_subsonic_ids(campaign.id):
                self._check_room(campaign.id, 1)
            return self.repository.add_album(campaign.id, draft.subsonic_id, draft.title, draft.artist, draft.year,
                                             thumbnail, cover_ref=draft.cover_ref, sort_key=draft.sort_key,
                                             search_key=draft.search_key)

    def find(self, user, campaign_id, filters_body, offset):
        """Une page (FIND_PAGE) des albums de la bibliothèque qui satisfont les filtres, marqués s'ils sont en lice."""
        require_admin(user)
        campaign = self.lookup.existing(campaign_id)
        filters, start = Filters.from_body(filters_body), found_offset(offset)
        found = self.finder.find(user, filters)
        page = found.albums[start:start + FIND_PAGE]
        known = self.repository.known_subsonic_ids(campaign.id)
        return FoundPage(page, frozenset(album.subsonic_id for album in page if album.subsonic_id in known),
                         len(found.albums), found.truncated, start)

    def genres(self, user):
        require_admin(user)
        return Genres(tuple(genre["name"] for genre in self.library.genres(user)))

    def add_found(self, user, campaign_id, body):
        """Ajoute en bloc des albums des résultats des filtres (relus dans le cache de recherche, ou recherche
        relancée) : jamais un album absent des résultats, jamais deux fois le même, aucune pochette demandée ; si
        le plafond MAX_ALBUMS serait dépassé, rien n'est ajouté."""
        require_admin(user)
        self.lookup.existing(campaign_id)
        filters, selection = Filters.from_body(body), Selection.from_body(body)
        chosen = selection.pick(self.finder.find(user, filters).albums)
        with self.lock:
            campaign = self.lookup.existing(campaign_id)
            known = self.repository.known_subsonic_ids(campaign.id)
            missing = [album for album in chosen if album.subsonic_id not in known]
            count = self._check_room(campaign.id, len(missing))
            added = self.repository.add_albums_bulk(campaign.id, [album.draft() for album in missing])
        return AddResult(added, len(chosen) - len(missing), count + added)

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

    def _check_room(self, campaign_id, wanted):
        """Nombre d'albums en lice ; AlbumVoteError (places restantes) si `wanted` de plus dépassent MAX_ALBUMS."""
        count = self.repository.album_count(campaign_id)
        if count + wanted > MAX_ALBUMS:
            raise AlbumVoteError("votes.too_many_albums", free=max(0, MAX_ALBUMS - count))
        return count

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
