"""Projection des paroles horodatées du format Lyricsfile 1.0."""
from dataclasses import dataclass

try:
    import yaml
except ImportError:
    yaml = None


MAX_LYRICSFILE_LENGTH = 256 * 1024


@dataclass(frozen=True)
class LyricCue:
    text: str
    start_ms: int
    end_ms: int | None

    def to_api(self):
        return {"text": self.text, "start_ms": self.start_ms, "end_ms": self.end_ms}


@dataclass(frozen=True)
class TimedLyricWord(LyricCue):
    syllables: tuple[LyricCue, ...]

    def to_api(self):
        return {**super().to_api(), "syllables": [cue.to_api() for cue in self.syllables]}


@dataclass(frozen=True)
class TimedLyricLine:
    cue: LyricCue
    words: tuple[LyricCue, ...]

    def to_api(self):
        return {**self.cue.to_api(), "words": [word.to_api() for word in self.words]}


if yaml is not None:
    class LyricsLoader(yaml.SafeLoader):
        def compose_node(self, parent, index):
            if self.peek_event().anchor is not None:
                raise ValueError("Lyricsfile anchors and aliases are unsupported")
            return super().compose_node(parent, index)

        def construct_mapping(self, node, deep=False):
            mapping = super().construct_mapping(node, deep=deep)
            if len(mapping) != len(node.value):
                raise ValueError("Duplicate Lyricsfile key")
            return mapping


def _read_cue(raw):
    if not isinstance(raw, dict) or not isinstance(raw.get("text"), str):
        raise ValueError("Missing lyric text")
    start, end = raw.get("start_ms"), raw.get("end_ms")
    if type(start) is not int or start < 0 or (end is not None and (type(end) is not int or end < start)):
        raise ValueError("Invalid lyric timing")
    return LyricCue(raw["text"], start, end)


def _read_words(raw, line):
    if not isinstance(raw, list) or not raw:
        return ()
    try:
        words = tuple(_read_cue(word) for word in raw)
    except ValueError:
        return ()
    return words if "".join(word.text for word in words) == line.text else ()


def _read_line(raw):
    cue = _read_cue(raw)
    return TimedLyricLine(cue, _read_words(raw.get("words"), cue))


def read_timed_lines(text):
    """Garde le LRC existant comme repli si le document ne fournit aucun mot exploitable."""
    if yaml is None or not isinstance(text, str) or len(text) > MAX_LYRICSFILE_LENGTH:
        return ()
    try:
        data = yaml.load(text, Loader=LyricsLoader)
        if not isinstance(data, dict) or data.get("version") != "1.0" or not isinstance(data.get("lines"), list):
            return ()
        lines = tuple(_read_line(line) for line in data["lines"])
    except (yaml.YAMLError, ValueError, RecursionError):
        return ()
    return tuple(sorted(lines, key=lambda line: line.cue.start_ms)) if any(line.words for line in lines) else ()
