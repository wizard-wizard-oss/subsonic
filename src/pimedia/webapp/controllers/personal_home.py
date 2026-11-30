"""HTTP de l’accueil personnel et des écoutes confirmées du site."""
from .base import get, int_param, ok, post
from .library import item_id
from ..personal_home.entities import SELECTION_BODY_LIMIT


class PersonalHomeController:
    def __init__(self, home, history):
        self.home, self.history = home, history

    def page(self, request, user):
        return ok(self.home.page(user, int_param(request, "before", strict=True)).to_api())

    def selections(self, request, user):
        return ok(self.home.selections(user).to_api())

    def record(self, request, user, body):
        return ok(self.history.record(user, item_id(body.get("id")), body.get("requestId")).to_api())

    def selection_page(self, request, user, body):
        return ok(self.home.selection_page(user, body).to_api())

    def compilations(self, request, user):
        return ok(self.home.compilations(user).to_api())

    def routes(self):
        return [get("/api/home/personal", self.page),
                get("/api/home/selections", self.selections),
                get("/api/home/compilations", self.compilations),
                post("/api/home/selection", self.selection_page, body_limit=SELECTION_BODY_LIMIT),
                post("/api/listening/history", self.record, right="stream")]
