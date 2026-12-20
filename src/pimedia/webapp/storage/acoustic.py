import secrets
from ..acoustic.entities import (AcousticProfile, Checkpoint, Contributor, ContributionLeader, ContributionTotals,
                                 HistoricalPassages, InventoryCounts, Job, MixTrack, MixPassage, PendingTrack)
from ..acoustic.details import PassageDetails
from ..acoustic.sampling import ACTIVE_SECONDS, interval_for

LEASE_SECONDS = 300
PROFILE_TABLE = " FROM acoustic_tracks t"
PROFILE_LEGACY_JOIN = " LEFT JOIN acoustic_legacy l ON l.song=t.song AND l.complete=1"
PROFILE_JOIN = PROFILE_TABLE+PROFILE_LEGACY_JOIN
PROFILE_VECTOR = "COALESCE(t.vector,l.vector)"
PROFILE_AVAILABLE = "t.listed=1 AND "+PROFILE_VECTOR+" IS NOT NULL"
PROFILE_ORDER = " ORDER BY t.plays DESC,t.song"
DIFFERENT_ARTIST = "(s.artist_key='' OR t.artist_key<>s.artist_key)"
DETAIL_PENDING = "t.listed=1 AND t.detail_complete=0"
QUEUE_PENDING = DETAIL_PENDING+" AND t.available>=0"
QUEUE_ORDER = (" ORDER BY t.plays DESC,"+PROFILE_VECTOR+" IS NOT NULL, CASE WHEN "+PROFILE_VECTOR+
               " IS NOT NULL THEN t.duration END,t.song")


def historical_passages(connection, after, limit):
    rows = connection.execute("SELECT t.song,t.plays,coalesce(l.passage,0),t.passage,t.detail_passage "
                              "FROM acoustic_tracks t LEFT JOIN acoustic_legacy l ON l.song=t.song "
                              "WHERE t.song>? AND (coalesce(l.passage,0)>0 OR t.passage>0 OR t.detail_passage>0) "
                              "ORDER BY t.song LIMIT ?", (after,limit))
    return [HistoricalPassages(*row) for row in rows]


class AcousticRepository:
    def __init__(self, db):
        self.db = db

    def cursor(self):
        return self.db.one("SELECT cursor FROM acoustic_scan")[0]

    def discover(self, cursor, tracks, finished=False):
        with self.db.transaction() as conn:
            changed = conn.execute("UPDATE acoustic_scan SET cursor=? WHERE cursor=?",
                                   (-1 if finished else cursor + 1, cursor))
            if changed.rowcount:
                conn.executemany("INSERT INTO acoustic_tracks(song,plays,duration,artist_key,genre_key,listed,inventory_seen) "
                                 "VALUES (?,?,?,?,?,1,1) ON CONFLICT(song) DO UPDATE SET plays=excluded.plays,"
                                 "duration=CASE WHEN detail_passage=0 AND complete=0 AND passage=0 THEN excluded.duration ELSE duration END,"
                                 "artist_key=excluded.artist_key,genre_key=excluded.genre_key,listed=1,inventory_seen=1", tracks)
                if finished:
                    conn.execute("UPDATE acoustic_tracks SET listed=0,token=NULL,owner_id=NULL,available=0 "
                                 "WHERE listed=1 AND inventory_seen=0")

    def claim(self, now, owner=None, song=None):
        with self.db.transaction() as conn:
            where,params,order=(QUEUE_PENDING+" AND t.available<=?",(now,),QUEUE_ORDER) if song is None else (
                DETAIL_PENDING+" AND t.available<=? AND t.song=?",(now,song),"")
            row=conn.execute("SELECT t.song,t.detail_passage,t.duration"+PROFILE_JOIN+
                             " WHERE "+where+order+" LIMIT 1",params).fetchone()
            if row:
                job = Job(row[0], secrets.token_hex(16), row[1], row[2])
                conn.execute("UPDATE acoustic_tracks SET token=?, available=?, owner_id=? WHERE song=?",
                             (job.token, now + LEASE_SECONDS, owner, job.song))
                return job

    def leased(self, song, token, owner, now):
        return self.db.one("SELECT 1 FROM acoustic_tracks WHERE song=? AND token=? AND owner_id=? AND available>=?",
                           (song,token,owner,now)) is not None

    def checkpoint(self, song, token, index, owner=None):
        row = self.db.one("SELECT duration,detail_accumulated,detail_structure_state FROM acoustic_tracks "
                          "WHERE song=? AND token=? AND detail_passage=? AND owner_id IS ?", (song,token,index,owner))
        return Checkpoint(*row) if row else None

    def save(self, song, token, index, duration, data, final, now, owner=None, state=None, construction=None, device="", retention=ACTIVE_SECONDS, *, details, release=False):
        with self.db.transaction() as conn:
            changed = conn.execute("UPDATE acoustic_tracks SET duration=?, detail_passage=detail_passage+1,"
                                   "detail_complete=?, detail_accumulated=?, detail_structure_state=?,"
                                   "complete=CASE WHEN ? THEN 1 ELSE complete END,"
                                   "vector=CASE WHEN ? THEN ? ELSE vector END,"
                                   "construction=CASE WHEN ? THEN ? ELSE construction END,"
                                   "token=CASE WHEN ? THEN NULL ELSE token END, available=? "
                                   "WHERE song=? AND token=? AND detail_passage=? AND owner_id IS ?",
                                   (duration,final,None if final else data,state,final,final,data,
                                    final,construction,final or release,0 if final or release else now+LEASE_SECONDS,
                                    song,token,index,owner))
            if changed.rowcount:
                conn.execute("INSERT INTO acoustic_passages VALUES (?,?,?,?,?,?,?,?,?,?)",
                             (song,details.position,details.seconds,details.embedding,details.tags,
                              details.features,details.mel_mean,details.mel_variance,details.chroma,details.envelope))
                conn.execute("DELETE FROM acoustic_device_rate WHERE second<=?", (now-retention,))
                conn.execute("INSERT INTO acoustic_device_rate VALUES (?,?,?,1) ON CONFLICT(second,device) "
                             "DO UPDATE SET tracks=tracks+excluded.tracks, passages=passages+1",
                             (now,device,int(final)))
                minute = now//60
                conn.execute("DELETE FROM acoustic_rate WHERE minute<?",(minute-4,))
                conn.execute("INSERT INTO acoustic_rate VALUES (?,1,?) ON CONFLICT(minute) DO UPDATE "
                             "SET passages=passages+1",(minute,now))
            return bool(changed.rowcount)

    def fail(self, song, token, index, owner=None, retry_at=-1):
        self.db.execute("UPDATE acoustic_tracks SET token=NULL,available=?,owner_id=NULL WHERE song=? AND token=? AND detail_passage=? AND owner_id IS ?",
                        (retry_at,song,token,index,owner))

    def restart(self):
        with self.db.transaction() as conn:
            if conn.execute("UPDATE acoustic_scan SET cursor=0 WHERE cursor=-1").rowcount:
                conn.execute("UPDATE acoustic_tracks SET inventory_seen=0, available=CASE WHEN available=-1 THEN 0 ELSE available END")

    def counts(self):
        return tuple(self.db.one("SELECT count(CASE WHEN detail_complete=1 THEN 1 END),count(*),"
                                 "count(CASE WHEN available=-1 THEN 1 END) FROM acoustic_tracks WHERE listed=1"))

    def eta(self, now):
        rate = self.db.one("SELECT sum(passages),min(first_at) FROM acoustic_rate WHERE minute>=?",(now//60-4,))
        if not rate[0] or rate[0]<2 or now<=rate[1]:
            return None
        rows = self.db.query("SELECT duration,sum(detail_passage),count(*) FROM acoustic_tracks "
                             "WHERE listed=1 AND detail_complete=0 AND available>=0 GROUP BY duration")
        left = sum(max(0, ((duration+interval_for(duration)-1)//interval_for(duration) or 1)*count-done)
                   for duration,done,count in rows)
        return round(max(0,left or 0)*(now-rate[1])/(rate[0]-1))

    def progress_counts(self):
        return InventoryCounts(*self.db.one(
            "SELECT count(CASE WHEN t.listed=1 AND t.complete=1 THEN 1 END),"
            "count(CASE WHEN t.listed=1 THEN 1 END),"
            "count(CASE WHEN t.listed=1 AND t.available=-1 THEN 1 END),"
            "count(CASE WHEN l.vector IS NOT NULL THEN 1 END),"
            "count(CASE WHEN "+PROFILE_AVAILABLE+" THEN 1 END),"
            "count("+PROFILE_VECTOR+"),"
            "count(CASE WHEN "+QUEUE_PENDING+" AND "+PROFILE_VECTOR+" IS NOT NULL THEN 1 END),"
            "count(CASE WHEN t.listed=1 AND t.detail_complete=1 THEN 1 END)"+PROFILE_JOIN))

    def contribution_leaders(self,limit):
        rows=self.db.query("SELECT u.username,count(*) AS tracks FROM acoustic_tracks t "
                           "JOIN users u ON u.id=t.owner_id WHERE t.detail_complete=1 "
                           "GROUP BY u.id ORDER BY tracks DESC,u.username COLLATE NOCASE,u.id LIMIT ?",(limit,))
        return [ContributionLeader(*row) for row in rows]

    def vector(self, song):
        row = self.db.one("SELECT "+PROFILE_VECTOR+PROFILE_JOIN+
                          " WHERE "+PROFILE_AVAILABLE+" AND t.song=?",(song,))
        return row[0] if row else None

    def candidates(self, song, include_artist, other_genre):
        yield from self.db.connection().execute(
            "SELECT t.song,"+PROFILE_VECTOR+PROFILE_JOIN+" JOIN acoustic_tracks s ON s.song=? "
            "WHERE "+PROFILE_AVAILABLE+" AND t.song<>s.song "
            "AND (? OR "+DIFFERENT_ARTIST+") "
            "AND (NOT ? OR (s.genre_key<>'' AND t.genre_key<>'' AND t.genre_key<>s.genre_key))",
            (song,include_artist,other_genre))

    def examples(self):
        return [r[0] for r in self.db.query("SELECT t.song"+PROFILE_JOIN+" WHERE "+PROFILE_AVAILABLE+
                                            PROFILE_ORDER+" LIMIT 10")]

    def upcoming(self, offset, limit):
        rows = self.db.query("SELECT t.song,t.plays,t.detail_passage,t.duration,t.token"+PROFILE_JOIN+
                             " WHERE "+QUEUE_PENDING+QUEUE_ORDER+" LIMIT ? OFFSET ?",(limit,offset))
        return [PendingTrack(*row) for row in rows]

    def sample_vectors(self, limit):
        return self.db.query("SELECT t.song,"+PROFILE_VECTOR+",t.artist_key,t.genre_key"+PROFILE_JOIN+
                             " WHERE "+PROFILE_AVAILABLE+PROFILE_ORDER+" LIMIT ?", (limit,))

    def scan_refresh(self, stamp):
        with self.db.transaction() as conn:
            if conn.execute("UPDATE acoustic_scan SET cursor=0,refreshed_at=? WHERE cursor=-1 AND refreshed_at<?",
                            (stamp, stamp)).rowcount:
                conn.execute("UPDATE acoustic_tracks SET inventory_seen=0")

    def mix_seed(self, song):
        row = self.db.one("SELECT t.song,"+PROFILE_VECTOR+",t.genre_key,t.construction"+PROFILE_JOIN+
                          " WHERE "+PROFILE_AVAILABLE+" AND t.song=?", (song,))
        return AcousticProfile(*row) if row else None

    def mix_candidates(self, song, after, limit, include_artist=True):
        join = PROFILE_TABLE+" INDEXED BY sqlite_autoindex_acoustic_tracks_1"+PROFILE_LEGACY_JOIN
        rows = self.db.query("SELECT t.song,"+PROFILE_VECTOR+",t.genre_key,t.construction,t.artist_key"+
                             join+" JOIN acoustic_tracks s ON s.song=? WHERE "+PROFILE_AVAILABLE+
                             " AND t.song<>s.song AND (? OR (t.artist_key<>'' AND "+DIFFERENT_ARTIST+"))"
                             " AND t.song>? ORDER BY t.song LIMIT ?", (song, include_artist, after, limit))
        return [AcousticProfile(*row) for row in rows]

    def mix_track(self, song):
        row = self.db.one("SELECT t.song,"+PROFILE_VECTOR+",t.genre_key,t.artist_key,t.duration,t.construction,"
                          "(t.detail_complete=1 OR t.detail_passage>0),t.detail_complete"+
                          PROFILE_JOIN+" WHERE "+PROFILE_AVAILABLE+" AND t.song=?", (song,))
        return MixTrack(*row) if row else None

    def mix_tracks(self, after, limit):
        # La pagination par identifiant doit parcourir la clé primaire. L'index de priorité
        # sur listed provoque sinon un tri du catalogue entier à chaque page.
        join = PROFILE_TABLE+" INDEXED BY sqlite_autoindex_acoustic_tracks_1"+PROFILE_LEGACY_JOIN
        rows = self.db.query("SELECT t.song,"+PROFILE_VECTOR+",t.genre_key,t.artist_key,t.duration,t.construction,"
                             "(t.detail_complete=1 OR t.detail_passage>0),t.detail_complete"+
                             join+" WHERE "+PROFILE_AVAILABLE+" AND t.song>? ORDER BY t.song LIMIT ?",
                             (after, limit))
        return [MixTrack(*row) for row in rows]

    def mix_passages(self, songs):
        if not songs:
            return []
        # Début, deuxième passage (entrée possible), milieu et fin, avant de lire les BLOB.
        placeholders = ",".join("?" for _ in songs)
        rows = self.db.query(
            "WITH ranked AS (SELECT song,position,row_number() OVER w AS n,"
            "count(*) OVER (PARTITION BY song) AS total FROM acoustic_passages WHERE song IN ("+placeholders+
            ") WINDOW w AS (PARTITION BY song ORDER BY position)) "
            "SELECT p.* FROM ranked r JOIN acoustic_passages p USING(song,position) "
            "WHERE r.n IN (1,2,(r.total+1)/2,r.total) ORDER BY p.song,p.position", songs)
        return [MixPassage(row[0], PassageDetails(*row[1:])) for row in rows]

    def cue_passages(self,song,maximum_position=None):
        if maximum_position is None:
            rows=self.db.query("SELECT * FROM acoustic_passages WHERE song=? ORDER BY position DESC LIMIT 1",(song,))
        else:
            rows=self.db.query("SELECT * FROM acoustic_passages WHERE song=? AND position<=? ORDER BY position",(song,maximum_position))
        return [PassageDetails(*row[1:]) for row in rows]

    def contributors(self, now, rate_seconds, active_seconds, limit, offset):
        grouping = ("WITH active AS (SELECT device, sum(CASE WHEN second>? THEN tracks ELSE 0 END) AS tracks, "
                    "sum(CASE WHEN second>? THEN passages ELSE 0 END) AS passages FROM acoustic_device_rate "
                    "WHERE second>? GROUP BY device) ")
        params = (now-rate_seconds,now-rate_seconds,now-active_seconds)
        totals = self.db.one(grouping+"SELECT count(CASE WHEN device<>'' THEN 1 END), "
                             "coalesce(sum(tracks),0),coalesce(sum(passages),0),"
                             "coalesce(sum(CASE WHEN device='' THEN passages ELSE 0 END),0) FROM active",params)
        rows = self.db.query(grouping+"SELECT device,tracks,passages FROM active WHERE device<>'' "
                             "ORDER BY passages DESC,device LIMIT ? OFFSET ?",params+(limit,offset))
        return ContributionTotals(*totals), [Contributor(*row) for row in rows]
