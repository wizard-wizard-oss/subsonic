"""La configuration livrée borne les journaux du site sans dépendre du démon Docker de l'hôte."""
from pathlib import Path
import re
import unittest

import yaml


class DeploymentLoggingTest(unittest.TestCase):
    def test_web_logs_have_rotation_and_a_finite_size(self):
        project = Path(__file__).resolve().parents[1]
        compose = yaml.safe_load((project / "compose.yaml").read_text(encoding="utf-8"))
        logging = compose["services"]["web"].get("logging", {})
        self.assertIn(logging.get("driver"), ("local", "json-file"), "rotation explicite pour le site")
        options = logging["options"]
        size = options.get("max-size", "")
        self.assertIsInstance(size, str)
        self.assertRegex(size, r"^[1-9][0-9]*[kmg]$", "taille bornée et unité explicite")
        count = options.get("max-file", "")
        self.assertIsInstance(count, str)
        self.assertTrue(re.fullmatch(r"[1-9][0-9]*", count), "nombre fini de fichiers conservés")
