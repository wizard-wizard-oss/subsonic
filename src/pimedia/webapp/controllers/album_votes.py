"""HTTP endpoints for the annual album vote: ballot, albums, results, editions, home row and admin of campaigns."""
from ...server.transport import Reply
from ..album_votes.entities import FIND_CAP
from .base import get, int_param, ok, post

COVER_CACHE = "private, max-age=86400"  # une vignette ne change plus une fois copiée en base
FILTER_PARAMS = ("q", "yearFrom", "yearTo", "genre")  # filtres d'une recherche d'albums, validés par le service
# Ajout en bloc : jusqu'à FIND_CAP identifiants Subsonic (quelques dizaines de caractères chacun) dans le corps.
ADD_FOUND_BODY_LIMIT = FIND_CAP * 128


def id_list(request, name):
    """Identifiants séparés par des virgules (`ids=4,7`) ; None si le paramètre est absent, liste vide s'il est vide,
    ValueError (400) si l'un n'est pas un nombre."""
    value = request.param(name, None)
    if value is None:
        return None
    return [int(part) for part in value.split(",")] if value else []


def page_start(request):
    """Début de page (`offset`) : 0 si absent ; ValueError (400) si ce n'est pas un nombre."""
    return int_param(request, "offset", strict=True) or 0


class AlbumVotesController:
    def __init__(self, votes):
        self.votes = votes

    # --- lecture ---
    def campaign(self, request, user):
        return ok(self.votes.campaign(user, int_param(request, "id", strict=True)).to_api())

    def editions(self, request, user):
        return ok(self.votes.editions(user, int_param(request, "before", strict=True)).to_api())

    def albums(self, request, user):
        return ok(self.votes.albums(user, int_param(request, "campaign", strict=True), page_start(request),
                                    request.param("q"), id_list(request, "ids")).to_api())

    def results(self, request, user):
        return ok(self.votes.results(user, int_param(request, "id", strict=True), page_start(request)).to_api())

    def album_song(self, request, user):
        return ok(self.votes.album_song(user, int_param(request, "campaign", strict=True),
                                       int_param(request, "album", strict=True)).to_api())

    def cover(self, request, user):
        image = self.votes.cover(user, int_param(request, "campaign", strict=True), int_param(request, "album", strict=True))
        if image is None:
            return Reply.not_found()
        return Reply(200, image, "image/jpeg", {"Cache-Control": COVER_CACHE})

    def home(self, request, user):
        return ok(self.votes.home(user).to_api())

    # --- vote ---
    def ballot(self, request, user, body):
        return ok(self.votes.vote(user, body.get("campaignId"), body.get("albumIds")).to_api())

    # --- administration (le service refuse les comptes non admin) ---
    def create(self, request, user, body):
        return ok(self.votes.create(user, body).to_api())

    def update(self, request, user, body):
        return ok(self.votes.update(user, body.get("id"), body).to_api())

    def add_album(self, request, user, body):
        return ok(self.votes.add_album(user, body.get("id"), body.get("subsonicAlbumId")).to_api())

    def genres(self, request, user):
        return ok(self.votes.genres(user).to_api())

    def find(self, request, user):
        filters = {name: request.param(name) for name in FILTER_PARAMS}
        return ok(self.votes.find(user, int_param(request, "campaign", strict=True), filters,
                                  page_start(request)).to_api())

    def add_found(self, request, user, body):
        return ok(self.votes.add_found(user, body.get("id"), body).to_api())

    def remove_album(self, request, user, body):
        return ok(dict(removed=self.votes.remove_album(user, body.get("id"), body.get("albumId"))))

    def open(self, request, user, body):
        return ok(self.votes.open(user, body.get("id")).to_api())

    def close(self, request, user, body):
        return ok(self.votes.close(user, body.get("id")).to_api())

    def reopen(self, request, user, body):
        return ok(self.votes.reopen(user, body.get("id"), body.get("closesOn")).to_api())

    def routes(self):
        return [
            get("/api/home/votes", self.home),
            get("/api/votes/admin/find", self.find),
            get("/api/votes/admin/genres", self.genres),
            get("/api/votes/albums", self.albums),
            get("/api/votes/album-song", self.album_song, right="stream"),
            get("/api/votes/campaign", self.campaign),
            get("/api/votes/cover", self.cover),
            get("/api/votes/editions", self.editions),
            get("/api/votes/results", self.results),
            post("/api/votes/admin/add-found", self.add_found, body_limit=ADD_FOUND_BODY_LIMIT),
            post("/api/votes/ballot", self.ballot),
            post("/api/votes/admin/album/add", self.add_album),
            post("/api/votes/admin/album/remove", self.remove_album),
            post("/api/votes/admin/close", self.close),
            post("/api/votes/admin/create", self.create),
            post("/api/votes/admin/open", self.open),
            post("/api/votes/admin/reopen", self.reopen),
            post("/api/votes/admin/update", self.update),
        ]
