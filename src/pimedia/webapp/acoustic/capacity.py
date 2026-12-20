"""Capacité du volume qui héberge SQLite et réserve pour le reste du site."""
import os
import shutil

from .entities import StorageStatus

MIN_FREE_BYTES = 4*1024**3


class StorageMonitor:
    def __init__(self, path, disk_usage=shutil.disk_usage):
        self.path = path
        self.disk_usage = disk_usage

    def status(self):
        usage = self.disk_usage(os.path.dirname(self.path))
        size = os.path.getsize(self.path)
        try:
            size += os.path.getsize(self.path+"-wal")
        except FileNotFoundError:
            pass
        return StorageStatus(usage.free, usage.total, size, MIN_FREE_BYTES, usage.free < MIN_FREE_BYTES)

    def paused(self):
        return self.disk_usage(os.path.dirname(self.path)).free < MIN_FREE_BYTES
