"""Vote annuel des albums : vote, albums en lice, résultats, éditions et accueil ; l'administration est déléguée à
CampaignAdmin, la lecture des albums en lice à CampaignAlbums."""
import random
import threading
import time
from datetime import date

from ..errors import AlbumVoteError
from .admin import CampaignAdmin
from .albums import CampaignAlbums, page_offset
from .campaigns import CampaignLookup, is_identity
from .entities import EDITIONS_PAGE, HOME_CANDIDATES, RECENT_CLOSED_DAYS, RESULTS_PAGE
from .finder import AlbumFinder
from .playback import VoteAlbumPlayback
from .rules import rank_standings
from .views import CampaignView, Edition, EditionsPage, HomeState, RankedAlbum, Results


def checked_ballot(album_ids, top_size, known_ids):
    """Le vote est un tout : exactement `top_size` albums distincts de la campagne, sinon AlbumVoteError.
    `known_ids(ids)` : parmi ces identifiants (au plus `top_size`), ceux qui sont des albums de la campagne."""
    if not isinstance(album_ids, list) or not all(is_identity(album_id) for album_id in album_ids):
        raise AlbumVoteError("votes.ballot_invalid")
    if len(album_ids) != top_size:
        raise AlbumVoteError("votes.ballot_incomplete", count=top_size)
    if len(set(album_ids)) != len(album_ids):
        raise AlbumVoteError("votes.ballot_duplicate")
    if not set(album_ids) <= known_ids(album_ids):
        raise AlbumVoteError("votes.ballot_unknown_album")
    return tuple(album_ids)


class AlbumVotes:
    def __init__(self, repository, library, subsonic, clock=time.time, finder=None, deezer=None):
        self.repository, self.clock = repository, clock
        self.lookup = CampaignLookup(repository, clock)
        # Un seul processus (serveur à fils) : ce verrou rend atomiques « vérifier puis écrire » des opérations qui
        # changent l'état, la taille du top ou les albums d'une campagne, et l'enregistrement d'un vote.
        self.lock = threading.Lock()
        self.admin = CampaignAdmin(repository, library, subsonic, self.lookup, clock, self.lock,
                                   finder or AlbumFinder(library, clock))
        self.candidates = CampaignAlbums(repository, subsonic)
        self.playback = VoteAlbumPlayback(library, deezer)

    # --- administration (Forbidden si le compte n'est pas admin) ---
    def create(self, user, fields):
        return self.admin.create(user, fields)

    def update(self, user, campaign_id, fields):
        return self.admin.update(user, campaign_id, fields)

    def add_album(self, user, campaign_id, subsonic_album_id):
        return self.admin.add_album(user, campaign_id, subsonic_album_id)

    def remove_album(self, user, campaign_id, album_id):
        return self.admin.remove_album(user, campaign_id, album_id)

    def find(self, user, campaign_id, filters_body, offset):
        return self.admin.find(user, campaign_id, filters_body, offset)

    def genres(self, user):
        return self.admin.genres(user)

    def add_found(self, user, campaign_id, body):
        return self.admin.add_found(user, campaign_id, body)

    def open(self, user, campaign_id):
        return self.admin.open(user, campaign_id)

    def close(self, user, campaign_id):
        return self.admin.close(user, campaign_id)

    def reopen(self, user, campaign_id, closes_on):
        return self.admin.reopen(user, campaign_id, closes_on)

    # --- vote ---
    def campaign(self, user, campaign_id=None):
        """Sans identifiant : la campagne ouverte, sinon la plus récente close (CampaignView vide s'il n'y en a pas)."""
        campaign = self.lookup.current() if campaign_id is None else self.lookup.visible(user, campaign_id)
        if campaign is None:
            return CampaignView(None)
        ballot = self.repository.ballot(campaign.id, user.id)
        return CampaignView(campaign, self.lookup.status(campaign), self.repository.album_count(campaign.id), ballot,
                            self.candidates.ranked(ballot) if ballot else (), self.repository.ballot_count(campaign.id))

    def albums(self, user, campaign_id, offset, query, ids):
        """Albums en lice d'une campagne visible : une page (`offset`, recherche `query`), ou, si `ids` est donné, ces
        albums-là (au plus la taille du top : ceux d'un brouillon ou d'un vote absents de la page affichée)."""
        campaign = self.lookup.visible(user, campaign_id)
        if ids is not None:
            return self.candidates.chosen(campaign, ids)
        return self.candidates.page(campaign, offset, query)

    def album_song(self, user, campaign_id, album_id):
        campaign = self.lookup.visible(user, campaign_id)
        albums = self.candidates.chosen(campaign, [album_id]).albums
        if not albums:
            raise AlbumVoteError("votes.ballot_unknown_album")
        return self.playback.select(user, albums[0].subsonic_id)

    def vote(self, user, campaign_id, album_ids):
        """Remplace le vote de la personne ; un refus laisse l'ancien vote intact. Sous le verrou : la taille du top
        et les albums lus restent ceux de la campagne au moment de l'écriture."""
        with self.lock:
            campaign = self.lookup.visible(user, campaign_id)
            if self.lookup.status(campaign) != "open":
                raise AlbumVoteError("votes.not_open")
            ballot = checked_ballot(album_ids, campaign.top_size,
                                    lambda ids: {album.id for album in self.repository.albums_by_ids(campaign.id, ids)})
            return self.repository.save_ballot(campaign.id, user.id, ballot, int(self.clock()))

    def results(self, user, campaign_id, offset=0):
        """Une page (RESULTS_PAGE lignes à partir de `offset`) du classement de tous les albums. Résultats « à la
        clôture » : rien avant la clôture, sauf pour un admin (le serveur décide), quel que soit `offset`."""
        campaign = self.lookup.visible(user, campaign_id)
        status, voters = self.lookup.status(campaign), self.repository.ballot_count(campaign.id)
        if campaign.results_visibility == "on_close" and status != "closed" and not user.is_admin:
            return Results(campaign, status, False, voters)
        ranking = self._ranking(campaign)
        start = page_offset(offset, len(ranking))
        return Results(campaign, status, True, voters, ranking[start:start + RESULTS_PAGE], len(ranking), start)

    def editions(self, user, before):
        found = self.lookup.listed(user, before, EDITIONS_PAGE + 1)
        page = found[:EDITIONS_PAGE]
        return EditionsPage(tuple(Edition(campaign, self.lookup.status(campaign)) for campaign in page),
                            page[-1].id if len(found) > EDITIONS_PAGE else None)

    def cover(self, user, campaign_id, album_id):
        """Vignette copiée en base (à la première demande), ou None : campagne ou album inconnus, pas de pochette."""
        try:
            campaign = self.lookup.visible(user, campaign_id)
        except AlbumVoteError:
            return None
        return self.candidates.cover(user, campaign, album_id)

    # --- accueil ---
    def home(self, user):
        campaign = self.lookup.active()
        if campaign and self.lookup.status(campaign) == "open":
            return self._invitation(user, campaign)
        return self._recent_winner(self.lookup.latest_closed())

    def _invitation(self, user, campaign):
        voters = self.repository.ballot_count(campaign.id)
        days_left = (date.fromisoformat(campaign.closes_on) - self.lookup.today()).days + 1
        if self.repository.ballot(campaign.id, user.id):
            return HomeState("voted", campaign, days_left, voters)
        ids = self.repository.album_ids(campaign.id)
        return HomeState("vote", campaign, days_left, voters, self._shuffled_albums(user, campaign, ids), len(ids))

    def _shuffled_albums(self, user, campaign, ids):
        """Les HOME_CANDIDATES premiers d'un mélange de tous les albums, le même toute la journée pour un compte
        (graine : compte et jour) ; seules les fiches retenues sont lues."""
        random.Random("%d:%s" % (user.id, self.lookup.today().isoformat())).shuffle(ids)
        by_id = {album.id: album for album in self.repository.albums_by_ids(campaign.id, ids[:HOME_CANDIDATES])}
        return tuple(by_id[ident] for ident in ids[:HOME_CANDIDATES])

    def _recent_winner(self, campaign):
        """Campagne close depuis au plus RECENT_CLOSED_DAYS jours, avec au moins un vote : son n°1."""
        if campaign is None or self.lookup.days_since(campaign.closes_on) > RECENT_CLOSED_DAYS:
            return HomeState("none")
        ranking = self._ranking(campaign)
        if not ranking or not ranking[0].standing.points:
            return HomeState("none")
        return HomeState("closed", campaign, voters=self.repository.ballot_count(campaign.id),
                         winner=ranking[0].album)

    def _ranking(self, campaign):
        """Classement de tous les albums de la campagne (au plus MAX_ALBUMS fiches légères, sans pochette)."""
        albums = {album.id: album for album in self.repository.albums(campaign.id)}
        ranked = rank_standings(albums.values(), self.repository.all_picks(campaign.id), campaign.top_size)
        return tuple(RankedAlbum(albums[standing.album_id], rank, standing) for rank, standing in enumerate(ranked, 1))
