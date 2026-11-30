"""HTTP endpoints for the annual album vote: ballot, results, editions, home row and admin of campaigns."""
from ...server.transport import Reply
from .base import get, int_param, ok, post

COVER_CACHE = "private, max-age=86400"  # une vignette ne change plus une fois copiée en base


class AlbumVotesController:
    def __init__(self, votes):
        self.votes = votes

    # --- lecture ---
    def campaign(self, request, user):
        return ok(self.votes.campaign(user, int_param(request, "id", strict=True)).to_api())

    def editions(self, request, user):
        return ok(self.votes.editions(user, int_param(request, "before", strict=True)).to_api())

    def results(self, request, user):
        return ok(self.votes.results(user, int_param(request, "id", strict=True)).to_api())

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
            get("/api/votes/campaign", self.campaign),
            get("/api/votes/cover", self.cover),
            get("/api/votes/editions", self.editions),
            get("/api/votes/results", self.results),
            post("/api/votes/ballot", self.ballot),
            post("/api/votes/admin/album/add", self.add_album),
            post("/api/votes/admin/album/remove", self.remove_album),
            post("/api/votes/admin/close", self.close),
            post("/api/votes/admin/create", self.create),
            post("/api/votes/admin/open", self.open),
            post("/api/votes/admin/reopen", self.reopen),
            post("/api/votes/admin/update", self.update),
        ]
