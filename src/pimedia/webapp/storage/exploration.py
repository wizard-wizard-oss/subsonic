"""Cache persistant des réponses musicales publiques, indépendant des comptes Subsonic."""
import json

from ...shared.providers.cache import CachedMetadata


class ExplorationRepository:
    def __init__(self, db):
        self.db = db

    def get(self, key):
        row = self.db.one("SELECT payload, fetched_at FROM music_metadata WHERE cache_key = ?", (key,))
        return CachedMetadata(key, json.loads(row["payload"]), row["fetched_at"]) if row else None

    def save(self, entry):
        self.db.execute("INSERT OR REPLACE INTO music_metadata (cache_key, payload, fetched_at) VALUES (?, ?, ?)",
                        (entry.key, json.dumps(entry.data, ensure_ascii=True), entry.fetched_at))

    def page(self, prefix, offset, limit):
        rows = self.db.query("SELECT cache_key, payload, fetched_at FROM music_metadata "
                             "WHERE cache_key LIKE ? ORDER BY cache_key LIMIT ? OFFSET ?",
                             (prefix + "%", limit, offset))
        return tuple(CachedMetadata(row["cache_key"], json.loads(row["payload"]), row["fetched_at"]) for row in rows)

    def save_many(self, entries):
        with self.db.transaction():
            for entry in entries:
                self.save(entry)

    def expire(self, prefix, before):
        self.db.execute("DELETE FROM music_metadata WHERE cache_key LIKE ? AND fetched_at < ?", (prefix + "%", before))

    def discard(self, prefix, keep):
        self.db.execute("DELETE FROM music_metadata WHERE cache_key LIKE ? AND cache_key != ?", (prefix + "%", keep))
