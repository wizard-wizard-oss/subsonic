"""Cache qui sert la dernière valeur connue et la recalcule en arrière-plan, un seul calcul à la fois par clé."""
import threading
import unittest

from pimedia.webapp.library.cache import RefreshingCache


class RefreshingCacheTest(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.tasks = []
        self.cache = RefreshingCache(10, 100, clock=lambda: self.now, background=self.tasks.append)
        self.computed = 0

    def compute(self):
        self.computed += 1
        return "value %d" % self.computed

    def run_background(self):
        tasks = list(self.tasks)
        self.tasks.clear()
        for task in tasks:
            task()

    def test_fresh_value_is_reused_without_recomputing(self):
        self.assertEqual(self.cache.get("k", self.compute), "value 1")
        self.now = 9
        self.assertEqual(self.cache.get("k", self.compute), "value 1")
        self.assertEqual((self.computed, self.tasks), (1, []))

    def test_stale_value_is_served_at_once_and_refreshed_once_in_background(self):
        self.cache.get("k", self.compute)
        self.now = 50
        self.assertEqual(self.cache.get("k", self.compute), "value 1")
        self.assertEqual(self.cache.get("k", self.compute), "value 1")
        self.assertEqual((self.computed, len(self.tasks)), (1, 1))
        self.run_background()
        self.assertEqual(self.cache.get("k", self.compute), "value 2")
        self.assertEqual(self.tasks, [])

    def test_value_older_than_the_keep_limit_is_recomputed_before_answering(self):
        self.cache.get("k", self.compute)
        self.now = 150
        self.assertEqual(self.cache.get("k", self.compute), "value 2")
        self.assertEqual(self.tasks, [])

    def test_value_no_longer_current_is_served_then_refreshed(self):
        self.cache.get("k", self.compute)
        self.assertEqual(self.cache.get("k", self.compute, current=lambda value: False), "value 1")
        self.run_background()
        self.assertEqual(self.cache.get("k", self.compute), "value 2")

    def test_failed_refresh_keeps_the_last_value_and_failed_first_load_is_not_kept(self):
        def broken():
            raise OSError("down")
        with self.assertRaises(OSError):
            self.cache.get("k", broken)
        self.assertEqual(self.cache.get("k", self.compute), "value 1")
        self.now = 50
        self.cache.get("k", broken)
        self.run_background()
        self.assertEqual(self.cache.get("k", self.compute), "value 1")
        self.assertEqual(len(self.tasks), 1, "un échec laisse la valeur périmée, à rafraîchir plus tard")

    def test_forget_drops_the_value_and_ignores_a_refresh_started_before(self):
        self.cache.get("k", self.compute)
        self.now = 50
        self.cache.get("k", self.compute)
        self.cache.forget("k")
        self.run_background()
        self.assertEqual(self.cache.get("k", lambda: "after forget"), "after forget")

    def test_refresh_recomputes_even_a_fresh_value_in_background(self):
        self.cache.get("k", self.compute)
        self.cache.refresh("k", self.compute)
        self.assertEqual(self.cache.get("k", self.compute), "value 1")
        self.run_background()
        self.assertEqual(self.cache.get("k", self.compute), "value 2")

    def test_refresh_asked_during_a_refresh_runs_again_with_the_latest_request(self):
        self.cache.get("k", self.compute)
        self.cache.refresh("k", lambda: "first")
        self.cache.refresh("k", lambda: "latest")
        self.assertEqual(len(self.tasks), 1, "un seul recalcul en cours par clé")
        self.run_background()
        self.assertEqual(self.cache.get("k", self.compute), "latest")

    def test_concurrent_first_loads_compute_only_once(self):
        started, release, results = threading.Event(), threading.Event(), []

        def slow():
            started.set()
            release.wait(5)
            return self.compute()
        first = threading.Thread(target=lambda: results.append(self.cache.get("k", slow)))
        first.start()
        started.wait(5)
        second = threading.Thread(target=lambda: results.append(self.cache.get("k", slow)))
        second.start()
        release.set()
        first.join(5)
        second.join(5)
        self.assertEqual((results, self.computed), (["value 1", "value 1"], 1))


if __name__ == "__main__":
    unittest.main()
