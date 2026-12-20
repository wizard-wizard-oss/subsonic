from ...server.transport import FileReply, Reply, StreamReply
from .base import get, ok, post
from ..acoustic.details import PASSAGE_BODY_LIMIT


class AcousticController:
    def __init__(self, service, source):
        self.service = service
        self.source = source

    def audio(self, request, user):
        if request.param("sample")!="":
            pcm=self.source.sample(user,request.param("id"),request.param("token"),int(request.param("sample")))
            return Reply(body=pcm,ctype="application/octet-stream",headers={"Cache-Control":"no-store"})
        request.set_timeout(3600)
        range_header = request.header("Range")
        source = self.source.open(user, request.param("id"), request.param("token"), range_header)
        if source.upstream:
            return StreamReply(source.upstream, source.upstream.status)
        return FileReply(source.path, source.content_type, range_header)

    def progress(self, request, user):
        return ok(self.service.progress().to_api())

    def coverage(self, request, user):
        return ok(self.service.coverage().to_api())

    def contributors(self, request, user):
        return ok(self.service.contributors(int(request.param("page") or 0)).to_api())

    def next(self, request, user, body):
        return ok(self.service.next(user,body.get("song")).to_api())

    def passage(self, request, user, body):
        return ok(self.service.passage(body,user).to_api())

    def mix_configuration(self, request, user):
        return ok(self.service.mix_configuration().to_api())

    def mix(self, request, user, body):
        return ok(self.service.mix(user,body).to_api())

    def transition(self,request,user,body):
        return ok(self.service.refine_transition(user,body).to_api())

    def matches(self, request, user):
        return ok(self.service.matches(user, request.param("song"), request.param("includeArtist") == "1",
                                       request.param("otherGenre") == "1").to_api())

    def pairs(self, request, user):
        return ok(self.service.pairs(user).to_api())

    def queue(self, request, user):
        return ok(self.service.queue(user, int(request.param("page") or 0)).to_api())

    def restart(self, request, user, body):
        return ok(self.service.restart().to_api())

    def routes(self):
        return [get("/api/acoustic/audio", self.audio, right="stream", worker=True),
                get("/api/acoustic/progress", self.progress, right="admin"),
                get("/api/acoustic/coverage", self.coverage, right="stream"),
                get("/api/acoustic/contributors", self.contributors, right="admin"),
                get("/api/acoustic/matches", self.matches, right="admin"),
                get("/api/acoustic/pairs", self.pairs, right="admin"),
                get("/api/acoustic/queue", self.queue, right="admin"),
                post("/api/acoustic/v4/next", self.next, right="stream", worker=True),
                post("/api/acoustic/v4/passage", self.passage, right="stream", body_limit=PASSAGE_BODY_LIMIT, worker=True),
                get("/api/acoustic/mix/options", self.mix_configuration, right="stream"),
                post("/api/acoustic/mix", self.mix, right="stream"),
                post("/api/acoustic/transition", self.transition, right="stream"),
                post("/api/acoustic/restart", self.restart, right="admin")]
