"""Paroles de secours du site, sans réseau."""
import unittest
from unittest.mock import Mock
from urllib.error import HTTPError

from pimedia.shared.providers.cache import MemoryStore
from pimedia.webapp.providers.betterlyrics import BetterLyrics

TTML = """<tt xmlns="http://www.w3.org/ns/ttml"><body><div>
<p begin="0.100" end="0:02.500"><span begin="0.100" end="0.800">Un</span> <span
 begin="0.800" end="2.500">jour</span></p></div></body></tt>"""


class BetterLyricsTest(unittest.TestCase):
    def setUp(self):
        self.http = Mock()
        self.provider = BetterLyrics(MemoryStore(), self.http)

    def find(self):
        return self.provider.find("Artiste", "Titre", "Album", 123)

    def test_words_spaces_and_cache(self):
        self.http.get_json.return_value = {"ttml": TTML}
        result = self.find()
        line, = result.timed_lines
        self.assertEqual((line.cue.text, line.cue.end_ms), ("Un jour", 2500))
        self.assertEqual([word.start_ms for word in line.words], [100, 800])
        self.assertEqual(self.find(), result)
        self.http.get_json.assert_called_once()

    def test_refused(self):
        self.http.get_json.side_effect = HTTPError("", 401, "", {}, None)
        self.assertIsNone(self.find())

    def test_explicit_syllables_preserve_their_unequal_intervals(self):
        nested = '<span begin="0.800" end="2.500"><span begin="0.800" end="0.900">jo</span><span begin="0.900" end="2.500">ur</span></span>'
        self.http.get_json.return_value = {"ttml": TTML.replace('<span\n begin="0.800" end="2.500">jour</span>', nested)}
        word = self.find().to_api()["timedLines"][0]["words"][1]
        self.assertEqual(word["text"], "jour")
        self.assertEqual([(cue["start_ms"], cue["end_ms"]) for cue in word["syllables"]], [(800, 900), (900, 2500)])

    def test_no_word_timing(self):
        self.http.get_json.return_value = {"ttml": '<tt><p begin="0" end="1">Un jour</p></tt>'}
        self.assertIsNone(self.find())

    def test_invalid_xml(self):
        self.http.get_json.return_value = {"ttml": "<tt>"}
        self.assertIsNone(self.find())

    def test_complex_line_keeps_its_text_without_losing_other_words(self):
        complex_line = '<p begin="3" end="4"><span begin="3" end="4"><span>Chœur</span></span></p>'
        self.http.get_json.return_value = {"ttml": TTML.replace("</div>", complex_line + "</div>")}
        first, second = self.find().timed_lines
        self.assertEqual(len(first.words), 2)
        self.assertEqual((second.cue.text, second.words), ("Chœur", ()))
