"""Cache mémoire à durée de vie limitée pour les lectures de la bibliothèque."""
import threading
import time


class TtlCache:
    """Petit cache mémoire pour réutiliser une lecture jusqu'à son expiration."""

    def __init__(self, seconds, clock=time.time):
        self.seconds, self.clock = seconds, clock
        self._items = {}
        self._lock = threading.Lock()

    def get(self, key, compute):
        now = self.clock()
        with self._lock:
            hit = self._items.get(key)
            if hit and now - hit[0] < self.seconds:
                return hit[1]
        value = compute()
        with self._lock:
            self._items[key] = (now, value)
            if len(self._items) > 2000:
                self._items.clear()
        return value

    def forget(self, prefix):
        with self._lock:
            for key in [k for k in self._items if k[0] == prefix]:
                del self._items[key]

    def clear(self):
        with self._lock:
            self._items.clear()


def _in_background(task):
    threading.Thread(target=task, daemon=True).start()


class RefreshingCache:
    """Cache des lectures coûteuses : la dernière valeur connue est servie tout de suite et recalculée en arrière-plan.

    Fraîche (moins de `fresh` secondes) : servie telle quelle. Périmée, ou plus `current` : servie, et un seul
    recalcul part en arrière-plan. Plus vieille que `keep` secondes, ou absente : calculée avant de répondre, une seule
    fois pour tous les appels simultanés. Un échec n'est jamais gardé ; `forget` impose un nouveau calcul."""

    def __init__(self, fresh, keep, clock=time.time, background=_in_background, limit=2000):
        self.fresh, self.keep, self.clock, self.background, self.limit = fresh, keep, clock, background, limit
        self._items, self._loading, self._refreshing, self._generations = {}, {}, set(), {}
        self._requested = {}                        # clé -> dernier calcul demandé pendant un recalcul en cours
        self._lock = threading.Lock()

    def get(self, key, compute, current=None):
        now = self.clock()
        with self._lock:
            hit = self._items.get(key)
        if hit is None or now - hit[0] >= self.keep:
            return self._load(key, compute)
        if now - hit[0] >= self.fresh or (current is not None and not current(hit[1])):
            self._refresh_later(key, compute)
        return hit[1]

    def refresh(self, key, compute):
        """Recalcule en arrière-plan même une valeur fraîche (ex. après une écoute) ; la valeur gardée reste servie."""
        self._refresh_later(key, compute)

    def forget(self, key):
        with self._lock:
            self._items.pop(key, None)
            self._requested.pop(key, None)          # un recalcul demandé avant l'oubli ne vaut plus
            self._generations[key] = self._generations.get(key, 0) + 1

    def _load(self, key, compute):
        with self._lock:
            lock = self._loading.setdefault(key, threading.Lock())
        with lock:
            with self._lock:
                hit = self._items.get(key)
            if hit is not None and self.clock() - hit[0] < self.fresh:
                return hit[1]                       # calculée par un appel simultané
            generation = self._generation(key)
            value = compute()
            self._store(key, value, generation)
            return value

    def _refresh_later(self, key, compute):
        """Un seul recalcul à la fois par clé ; une demande arrivée pendant ce recalcul est relancée juste après."""
        with self._lock:
            self._requested[key] = compute
            if key in self._refreshing:
                return
            self._refreshing.add(key)
        self.background(lambda: self._run_refreshes(key))

    def _run_refreshes(self, key):
        while True:
            with self._lock:
                compute = self._requested.pop(key, None)
                if compute is None:
                    self._refreshing.discard(key)
                    return
                generation = self._generations.get(key, 0)
            try:
                self._store(key, compute(), generation)
            except Exception:                       # la valeur périmée reste servie ; un prochain appel réessaiera
                pass

    def _generation(self, key):
        with self._lock:
            return self._generations.get(key, 0)

    def _store(self, key, value, generation):
        with self._lock:
            if self._generations.get(key, 0) != generation:
                return                              # oubliée pendant le calcul : la valeur ne vaut plus
            if len(self._items) >= self.limit and key not in self._items:
                self._items.clear()
            self._items[key] = (self.clock(), value)
