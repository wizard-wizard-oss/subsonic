"""Clé dédiée aux trois opérations d'analyse du contributeur permanent."""
import hashlib
import hmac


class AcousticWorkerAccess:
    def __init__(self, users, username, key):
        self.users = users
        self.username = username
        self.key = key
        self.device_id = hashlib.sha256(key.encode()).hexdigest()[:32] if key else ""

    def authenticate(self, key):
        if self.username and self.key and hmac.compare_digest(self.key.encode(), key.encode()):
            return self.users.by_name(self.username)
        return None
