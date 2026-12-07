"""Read how many songs a playlist has, from text Apple Music shows.

Pure logic with no NVDA, wx, or Windows imports, so the NVDA add-on
and the wxPython app share it (build.py copies this file into
addon/appModules/, the same way it copies voice.py and autoplay.py).

Apple Music shows a count on a playlist page as text like
"609 songs" or "1 song", often followed by a length, as in
"609 songs, 41 hours". Only text that starts with a whole number and
the word song or songs counts, so a name like "Top 40 Songs" or
"Songs" is never mistaken for a count.
"""
import re

_COUNT_RE = re.compile(r"^\s*(\d{1,3}(?:,\d{3})+|\d+)\s+songs?\b", re.IGNORECASE)


def parse_song_count(text):
    """Return the song count in text like '609 songs', or None."""
    if not isinstance(text, str):
        return None
    match = _COUNT_RE.match(text)
    if match is None:
        return None
    return int(match.group(1).replace(",", ""))


def say_song_count(playlist, count):
    """A full sentence for the count, or "" if the count is not known."""
    if count is None:
        return ""
    noun = "song" if count == 1 else "songs"
    verb = "has" if count == 1 else "has"
    return f"{playlist} {verb} {count} {noun}."
