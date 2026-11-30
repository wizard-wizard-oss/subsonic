"""Lecture des campagnes pour les règles du vote : existence, droit de voir, état effectif du jour, campagne courante."""
from datetime import date

from ..errors import AlbumVoteError
from .entities import EDITIONS_PAGE
from .rules import effective_status, today_in_paris

ACTIVE = ("upcoming", "open")  # ouverte par l'admin et pas encore close : une seule à la fois
IDENTITY_LIMIT = 2 ** 63  # un identifiant SQLite est un entier signé de 64 bits ; au-delà, la requête échouerait


def is_identity(value):
    """Identifiant envoyé par la page : entier strictement positif que SQLite sait lire (sinon refusé, jamais une 500)."""
    return isinstance(value, int) and not isinstance(value, bool) and 0 < value < IDENTITY_LIMIT


class CampaignLookup:
    def __init__(self, repository, clock):
        self.repository, self.clock = repository, clock

    def today(self):
        return today_in_paris(self.clock)

    def status(self, campaign):
        """État effectif (`draft | upcoming | open | closed`) : le seul calcul de date, par `rules.effective_status`."""
        return effective_status(campaign.state, campaign.opens_on, campaign.closes_on, self.today())

    def days_since(self, iso_day):
        return (self.today() - date.fromisoformat(iso_day)).days

    def existing(self, campaign_id):
        campaign = self.repository.campaign(campaign_id) if is_identity(campaign_id) else None
        if campaign is None:
            raise AlbumVoteError("votes.unknown_campaign")
        return campaign

    def visible(self, user, campaign_id):
        """Comme `existing`, mais un brouillon n'existe que pour les admins."""
        campaign = self.existing(campaign_id)
        if campaign.state == "draft" and not user.is_admin:
            raise AlbumVoteError("votes.unknown_campaign")
        return campaign

    def active(self, ignored_id=None):
        """La campagne ouverte par l'admin et pas encore close (ouverte ou à venir), autre que `ignored_id`."""
        return next((campaign for campaign in self.repository.open_campaigns()
                     if campaign.id != ignored_id and self.status(campaign) in ACTIVE), None)

    def latest_closed(self):
        """La campagne close la plus récente (identifiant le plus grand), ou None."""
        before = None
        while True:
            page = self.repository.campaigns(before, EDITIONS_PAGE)
            found = next((campaign for campaign in page if self.status(campaign) == "closed"), None)
            if found or len(page) < EDITIONS_PAGE:
                return found
            before = page[-1].id

    def current(self):
        """La campagne de la page de vote sans identifiant : l'ouverte (ou à venir), sinon la plus récente close."""
        return self.active() or self.latest_closed()

    def listed(self, user, before, wanted):
        """Jusqu'à `wanted` campagnes d'identifiant inférieur à `before`, de la plus récente à la plus ancienne ;
        les brouillons pour les admins seulement."""
        if before is not None and not is_identity(before):
            raise AlbumVoteError("votes.page_invalid")
        found = []
        while len(found) < wanted:
            page = self.repository.campaigns(before, wanted)
            found += [campaign for campaign in page if user.is_admin or campaign.state != "draft"]
            if len(page) < wanted:
                break
            before = page[-1].id
        return found[:wanted]
