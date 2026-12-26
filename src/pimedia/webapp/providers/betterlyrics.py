"""Better Lyrics expérimental : uniquement les paroles TTML avec mots horodatés."""
import math
import xml.etree.ElementTree as ET

from ...shared.external import query_url
from ...shared.providers.lyrics import LyricsResult
from ...shared.providers.lyricsfile import LyricCue, TimedLyricLine, TimedLyricWord, MAX_LYRICSFILE_LENGTH
from ...shared.providers.metadata import PublicMetadata, ProviderUnavailable


def _milliseconds(value):
    """Secondes décimales ou horloge [hh:]mm:ss.sss."""
    parts = value.removesuffix("s").split(":")
    if len(parts) > 3 or not all(part.isdecimal() for part in parts[:-1]):
        raise ValueError
    seconds = float(parts[-1])
    for index, part in enumerate(reversed(parts[:-1]), 1):
        seconds += int(part) * 60 ** index
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError
    return round(seconds * 1000)


def _cue(node, text):
    start, end = (_milliseconds(node.attrib[key]) for key in ("begin", "end"))
    if end <= start:
        raise ValueError
    return LyricCue(text, start, end)


def _word(span):
    if not len(span):
        if not span.text:
            raise ValueError
        return _cue(span, span.text + (span.tail or ""))
    if span.text or len(span.findall("{*}span")) != len(span):
        raise ValueError
    cue = _cue(span, "".join(span.itertext()) + (span.tail or ""))
    syllables = []
    previous_end = cue.start_ms
    for index, child in enumerate(span):
        if len(child) or not child.text or any(key.rsplit("}", 1)[-1] == "role" for key in child.attrib):
            raise ValueError
        tail = (span.tail or "") if index == len(span) - 1 else ""
        part = _cue(child, child.text + (child.tail or "") + tail)
        if not previous_end <= part.start_ms < part.end_ms <= cue.end_ms:
            raise ValueError
        syllables.append(part)
        previous_end = part.end_ms
    return TimedLyricWord(cue.text, cue.start_ms, cue.end_ms, tuple(syllables))


def _words(node, text):
    """Les chœurs imbriqués ou les mots incomplets gardent le suivi à la ligne."""
    words = tuple(_word(span) for span in node.findall("{*}span"))
    return words if "".join(word.text for word in words).strip() == text else ()


def _line(node):
    text = "".join(node.itertext()).strip()
    cue = _cue(node, text)
    try:
        words = _words(node, text)
    except (KeyError, ValueError, OverflowError):
        words = ()
    return TimedLyricLine(cue, words)


def _timed_lines(xml):
    if not isinstance(xml, str) or len(xml) > MAX_LYRICSFILE_LENGTH or "<!DOCTYPE" in xml:
        return ()
    root = ET.fromstring(xml)
    lines = [_line(node) for node in root.iterfind(".//{*}p")]
    if not any(len(line.words) > 1 for line in lines):
        return ()
    return tuple(sorted(lines, key=lambda line: line.cue.start_ms))


class BetterLyrics(PublicMetadata):
    prefix = "betterlyrics:"
    endpoint = "https://api.betterlyrics.org/getLyrics"

    def find(self, artist, title, album, duration):
        url = query_url(self.endpoint, dict(s=title, a=artist, al=album, d=duration))
        try:
            lines = _timed_lines(self.fetch(url, url).data.get("ttml"))
        except (ProviderUnavailable, ET.ParseError, KeyError, ValueError, OverflowError):
            return None
        return LyricsResult("Better Lyrics", timed_lines=lines) if lines else None
