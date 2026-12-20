import heapq
import logging
import json
import math
import threading
import time
from ...shared.text import normalize
from ...shared.limits import is_request_id
from ..library.identifiers import item_id
from ..library.cache import TtlCache
from ..subsonic import SubsonicError
from .entities import (Assignment, Contributor, Contributors, Coverage, CuePreparation, CueRefinement, Job, Matches,
                       MixConfiguration, Progress, QueueEntry, QueuePage)
from .pairs import SAMPLE_SIZE, acoustic_pairs
from .sampling import ACTIVE_SECONDS, RATE_SECONDS, DIMENSIONS, SECONDS, aggregate, interval_for
from .structure import construct
from .details import PassageDetails
from .mixer import CANDIDATE_PAGE, DEFAULT_WEIGHTS, MAX_WEIGHT, MIX_SIZE, QUICK_MIN_TEXTURE, rank, weights_from
from .presets import PRESETS, PresetMixer, parameters_for
from ..mixes import MixError

QUEUE_PAGE = 8
CONTRIBUTOR_PAGE = 12
HOME_LEADERS = 5
REFERENCE_PREVIEW_PASSAGES = 3
INVENTORY_DELAY = 0.2
logger = logging.getLogger(__name__)


class AcousticAnalysis:
    def __init__(self, repository, library, statistics, users=None, storage=None, cues=None, server_device=""):
        self.repo = repository
        self.library = library
        self.statistics = statistics
        self.users = users
        self.storage = storage
        self.cues = cues
        self.server_device = server_device
        self.inventory_lock = threading.Lock()
        self.labels = TtlCache(600)
        self.coverage_cache = TtlCache(15)

    def inventory_total(self, counts, scanning):
        stats = self.statistics.get() if scanning else None
        return max(counts.known, stats.songs) if stats else counts.known

    def coverage(self):
        return self.coverage_cache.get("coverage", self._coverage)

    def _coverage(self):
        counts = self.repo.progress_counts()
        return Coverage(self.inventory_total(counts,self.repo.cursor() >= 0),
                        max(0,counts.usable-counts.detailed),counts.detailed,
                        self.repo.contribution_leaders(HOME_LEADERS))

    def progress(self):
        counts = self.repo.progress_counts()
        scanning = self.repo.cursor() >= 0
        eta = None if scanning else self.repo.eta(int(time.time()))
        remaining = counts.known - counts.detailed - counts.failed
        return Progress(done=counts.done, total=self.inventory_total(counts,scanning),
                        failed=counts.failed, scanning=scanning, known=counts.known, remainingSeconds=eta,
                        legacy=counts.legacy, usable=counts.usable, analysed=counts.analysed, remaining=remaining,
                        enrichment=counts.enrichment, unanalysed=remaining-counts.enrichment, detailed=counts.detailed,
                        storage=self.storage.status() if self.storage else None)

    def inventory(self, user):
        try:
            while (cursor := self.repo.cursor()) >= 0:
                albums = self.library.analysis_albums(user, cursor)
                songs = self.library.album(user, albums[0]["id"])["songs"] if albums else []
                self.repo.discover(cursor, ((s["id"],s.get("plays",0),int(s.get("duration") or 0),
                                             normalize(s.get("artist")),normalize(s.get("genre"))) for s in songs),
                                   finished=not albums)
                time.sleep(INVENTORY_DELAY)
        except Exception:
            logger.exception("Acoustic inventory interrupted")
        finally:
            self.inventory_lock.release()

    def start_inventory(self, user):
        if self.repo.cursor() < 0:
            return
        if self.users and not user.is_admin:
            user = next((u for u in self.users.by_priority() if u.is_admin), None)
            if user is None:
                return
        if self.repo.cursor() >= 0 and self.inventory_lock.acquire(blocking=False):
            threading.Thread(target=self.inventory, args=(user,), daemon=True).start()

    def next(self, user, song=None):
        if self.storage and self.storage.paused():
            return Assignment("storage_full")
        if song is not None:
            return self.reference_job(user,item_id(song))
        if self.repo.cursor() < 0 and self.users:
            stats = self.statistics.get()
            stamp = stats.last_scan if stats else int(time.time())//86400
            self.repo.scan_refresh(stamp)
        self.start_inventory(user)
        owner = user.id if user else None
        job = self.repo.claim(int(time.time()), owner)
        if job:
            if user and not user.is_admin:
                try:
                    self.library.song(user, job.song)
                except SubsonicError:
                    self.repo.fail(job.song,job.token,job.passage,owner,int(time.time())+300)
                    return Assignment("waiting")
            return Assignment("work", job)
        done, known, failed = self.repo.counts()
        return Assignment("complete" if self.repo.cursor() < 0 and done+failed == known else "waiting")

    def reference_job(self,user,song):
        if user:
            self.library.song(user,song)
        reference=self.repo.mix_track(song)
        if reference is None:
            return Assignment("unavailable")
        if reference.detail_complete:
            return Assignment("complete")
        job=self.repo.claim(int(time.time()),user.id if user else None,song=song)
        return Assignment("work",job,REFERENCE_PREVIEW_PASSAGES) if job else Assignment("waiting")

    def passage(self, fields, user=None):
        song, token = item_id(fields.get("song")), str(fields.get("token"))
        index = fields.get("index")
        if type(index) is not int or not 0 <= index < 2**31:
            raise ValueError("index")
        owner = user.id if user else None
        row = self.repo.checkpoint(song,token,index,owner)
        if row is None:
            return Assignment("expired")
        release=fields.get("release",False)
        if type(release) is not bool:
            raise ValueError("release")
        if release and "vector" not in fields:
            self.repo.fail(song,token,index,owner,0)
            return Assignment("paused")
        if self.storage and self.storage.paused():
            self.repo.fail(song,token,index,owner,0)
            return Assignment("storage_full")
        device = fields.get("device")
        if device is not None and not is_request_id(device):
            raise ValueError("device")
        vector = fields["vector"]
        if vector is None:
            self.repo.fail(song,token,index,owner,int(time.time())+300 if fields.get("retry") or (user and not user.is_admin) else -1)
            return Assignment("failed")
        duration = row.duration or fields.get("duration")
        if type(duration) is not int or not 0 < duration < 2**31:
            raise ValueError("duration")
        interval = interval_for(duration)
        remaining = duration-index*interval
        if remaining <= 0:
            raise ValueError("index")
        final = remaining <= interval
        seconds = min(SECONDS,remaining)
        details = PassageDetails.from_fields(fields,index*interval,seconds)
        data = aggregate(row.accumulated,vector,seconds,final)
        state, construction = construct(row.structure_state,vector,fields.get("features"),index,final)
        if not self.repo.save(song,token,index,duration,data,final,int(time.time()),owner,state,
                              json.dumps(construction) if final else None,device or "",ACTIVE_SECONDS,details=details,release=release):
            return Assignment("expired")
        if final:
            return Assignment("saved")
        return Assignment("paused") if release else Assignment("more", Job(song,token,index+1,duration))

    def contributors(self, page):
        if not 0 <= page < 2**31:
            raise ValueError("page")
        totals, rows = self.repo.contributors(
            int(time.time()),RATE_SECONDS,ACTIVE_SECONDS,CONTRIBUTOR_PAGE+1,page*CONTRIBUTOR_PAGE)
        devices = [Contributor(row.id, row.tracksRate, row.passagesRate, row.id == self.server_device)
                   for row in rows[:CONTRIBUTOR_PAGE]]
        return Contributors(totals.count, totals.tracks, totals.passages, devices,
                            len(rows)>CONTRIBUTOR_PAGE, totals.unidentified, RATE_SECONDS, ACTIVE_SECONDS)

    def mix_configuration(self):
        return MixConfiguration(DEFAULT_WEIGHTS, MAX_WEIGHT, list(PRESETS))

    def refine_transition(self,user,fields):
        client=fields.get("client",False)
        if type(client) is not bool:
            raise ValueError("client")
        if client:
            return self.cues.prepare(user,fields) if self.cues else CuePreparation()
        return self.cues.refine(user,fields) if self.cues else CueRefinement()

    def mix_candidates(self, song, include_artist=True):
        after = ""
        while page := self.repo.mix_candidates(song, after, CANDIDATE_PAGE, include_artist):
            yield from page
            after = page[-1].song

    def mix(self, user, fields):
        song = item_id(fields.get("song"))
        if "preset" in fields:
            preset = fields["preset"]
            include_reference = fields.get("includeReference",True)
            if (type(preset) is not str or preset not in PRESETS or "weights" in fields or
                    type(include_reference) is not bool):
                raise ValueError("preset")
            reference = self.library.song(user, song)
            seed = self.repo.mix_track(song)
            if seed is None:
                raise MixError("acoustic.seed_unanalysed")
            mixer=PresetMixer(self.repo,self.library)
            parameters=parameters_for(preset,seed.genre)
            if "continuation" in fields:
                return self.extend_mix(user,mixer,seed,parameters,fields["continuation"])
            return mixer.build(user,reference,seed,parameters,include_reference)
        weights = weights_from(fields)
        quick = "weights" not in fields
        reference = self.library.song(user,song)
        seed = self.repo.mix_seed(song)
        if seed is None:
            raise MixError("acoustic.seed_unanalysed")
        if not seed.construction and weights[2] and not any(weights[:2]):
            raise MixError("acoustic.construction_pending")
        songs, partial = [], False
        used_artists = set()
        limit = MIX_SIZE if quick else MIX_SIZE-1
        for key, fallback, artist in rank(seed, lambda: self.mix_candidates(song, not quick), weights,
                                          minimum_texture=QUICK_MIN_TEXTURE if quick else 0, one_per_artist=quick):
            if quick and artist in used_artists:
                continue
            try:
                songs.append(self.library.song(user,key))
                partial = partial or fallback
                used_artists.add(artist)
                if len(songs) == limit:
                    break
            except SubsonicError:
                continue
        if not songs:
            raise MixError("mix.empty")
        return Matches(songs if quick else [reference,*songs],partial)

    def extend_mix(self,user,mixer,seed,parameters,continuation):
        if not parameters.progression or type(continuation) is not dict:
            raise ValueError("continuation")
        existing,seconds=continuation.get("existing"),continuation.get("seconds")
        if (type(existing) is not list or not 1<=len(existing)<=parameters.maximum_tracks or
                type(seconds) not in (int,float) or not 0<=seconds<=parameters.max_seconds):
            raise ValueError("continuation")
        protected=continuation.get("protected",len(existing)-1)
        if type(protected) is not int or not 0<=protected<len(existing):
            raise ValueError("protected")
        return mixer.extend(user,seed,parameters,item_id(continuation.get("candidate")),
                            [item_id(song) for song in existing],seconds,protected)

    def matches(self, user, song, include_artist=False, other_genre=False):
        ids = self.repo.examples()
        if song:
            seed = self.repo.vector(item_id(song))
            if not seed:
                return Matches([])
            scores = ((sum((a-b)**2 for a,b in zip(seed,v)),key)
                      for key,v in self.repo.candidates(song,include_artist,other_genre))
            ids = [key for _,key in heapq.nsmallest(10,scores)]
        songs = []
        for key in ids:
            try:
                songs.append(self.library.song(user, key))
            except SubsonicError:
                continue
        return Matches(songs)

    def pairs(self, user):
        return acoustic_pairs(self.repo.sample_vectors(SAMPLE_SIZE), lambda key: self.library.song(user,key))

    def queue(self, user, page):
        if not 0 <= page < 2**31:
            raise ValueError("page")
        rows = self.repo.upcoming(page*QUEUE_PAGE,QUEUE_PAGE+1)
        songs = []
        for row in rows[:QUEUE_PAGE]:
            key = row.song
            try:
                info = self.labels.get((user.id,key),lambda: self.library.song(user,key))
            except SubsonicError:
                info = {"title":key,"artist":""}
            songs.append(QueueEntry(info["title"], info["artist"], row.plays, row.passage,
                                    math.ceil(row.duration/interval_for(row.duration))))
        return QueuePage(songs,len(rows)>QUEUE_PAGE)

    def restart(self):
        self.repo.restart()
        return self.progress()
