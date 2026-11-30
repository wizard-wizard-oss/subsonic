"""Vignettes du vote annuel : seules les images raster complètes d'une taille raisonnable sont gardées."""
import http.client
import unittest

from pimedia.webapp.album_votes.covers import accepted_image, subsonic_thumbnail
from tests.fake_subsonic import PNG


class Upstream:
    """Réponse Subsonic minimale : statut, en-têtes, corps ; `error` est levée à la lecture."""

    def __init__(self, body, ctype="image/png", status=200, length=None, error=None):
        self.status, self.body, self.error = status, body, error
        self.headers = {"Content-Type": ctype}
        if length is not False:
            self.headers["Content-Length"] = str(len(body) if length is None else length)
        self.closed = False

    def read(self, size=-1):
        if self.error:
            raise self.error
        return self.body[:size] if size >= 0 else self.body

    def close(self):
        self.closed = True


class Subsonic:
    def __init__(self, upstream):
        self.upstream = upstream

    def open(self, credentials, method, params):
        return self.upstream


class User:
    username, subsonic_salt, subsonic_token = "alice", "s", "t"


class CoverAcceptanceTest(unittest.TestCase):
    def test_only_raster_types_are_kept(self):
        for ctype in ("image/jpeg", "image/png", "image/webp", "image/gif", "IMAGE/PNG; charset=x"):
            with self.subTest(ctype=ctype):
                self.assertEqual(PNG, accepted_image(Upstream(PNG, ctype)))
        for ctype in ("image/svg+xml", "image/x-icon", "image/tiff", "text/html", "application/octet-stream", ""):
            with self.subTest(ctype=ctype):
                self.assertIsNone(accepted_image(Upstream(PNG, ctype)))

    def test_body_that_differs_from_content_length_is_discarded(self):
        self.assertIsNone(accepted_image(Upstream(PNG, length=len(PNG) + 10)))
        self.assertIsNone(accepted_image(Upstream(PNG, length=len(PNG) - 1)))
        self.assertEqual(PNG, accepted_image(Upstream(PNG, length=False)))        # sans Content-Length : accepté

    def test_truncated_or_broken_read_returns_none_and_closes(self):
        for error in (http.client.IncompleteRead(b"ab"), http.client.HTTPException("x"), ConnectionResetError()):
            with self.subTest(error=type(error).__name__):
                upstream = Upstream(PNG, error=error)
                self.assertIsNone(subsonic_thumbnail(Subsonic(upstream), self.user(), "cv1"))
                self.assertTrue(upstream.closed)

    @staticmethod
    def user():
        return User()


if __name__ == "__main__":
    unittest.main()
