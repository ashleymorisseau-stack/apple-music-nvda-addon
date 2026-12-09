"""Remember the song Ashley left off on in a playlist, so she can resume later.

Pure logic with no NVDA, wx, or Windows imports. build.py copies this
file into addon/appModules/, the same way it copies sharing.py, and
tests drive it directly.

Bookmarks are kept one per playlist, in a small JSON file the add-on
stores in NVDA's settings folder (never in the add-on folder, so
updates keep it, and never in the repo):

    {"favorite songs 2": {"playlist": "Favorite Songs 2",
                          "song": "One Track Mind - Naïka",
                          "saved": "2026-12-09T12:05:00"}}
"""
import json


def parse(text):
    """Bookmarks from the file's text. Bad or missing text means no bookmarks."""
    if not isinstance(text, str) or not text.strip():
        return {}
    try:
        data = json.loads(text)
    except ValueError:
        return {}
    if not isinstance(data, dict):
        return {}
    good = {}
    for key, entry in data.items():
        if (
            isinstance(key, str)
            and isinstance(entry, dict)
            and isinstance(entry.get("playlist"), str)
            and isinstance(entry.get("song"), str)
            and entry["song"].strip()
        ):
            good[key] = entry
    return good


def dumps(data):
    return json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def remember(data, playlist, song, saved=""):
    """Return a copy of data with `song` bookmarked for `playlist`."""
    new = dict(data or {})
    new[playlist.strip().lower()] = {
        "playlist": playlist.strip(),
        "song": song.strip(),
        "saved": saved,
    }
    return new


def recall(data, playlist):
    """The bookmark for `playlist`, or None."""
    if not isinstance(playlist, str):
        return None
    return (data or {}).get(playlist.strip().lower())


def split_song(text):
    """('Song', 'Artist') from 'Song - Artist' or 'Song by Artist'."""
    if not isinstance(text, str):
        return ("", "")
    text = text.strip()
    for sep in (" - ", " — ", " by "):
        if sep in text:
            song, artist = text.split(sep, 1)
            return (song.strip(), artist.strip())
    return (text, "")


def match_score(row_name, song):
    """How well a row in the playlist matches the bookmarked song.

    3: the row starts with the song name and also names the artist.
    2: the row starts with the song name.
    1: the row has the song name somewhere in it.
    0: no match.
    """
    if not isinstance(row_name, str) or not row_name.strip():
        return 0
    title, artist = split_song(song)
    if not title:
        return 0
    row = row_name.strip().lower()
    title = title.lower()
    if row.startswith(title):
        if artist and artist.lower() in row:
            return 3
        return 2
    if title in row:
        return 1
    return 0


def pick_row(row_names, song):
    """Index of the row that best matches the bookmarked song, or None.

    The first row wins a tie, so the song's own row (which comes first
    in the page) beats a later row that only mentions it.
    """
    best, best_score = None, 0
    for index, name in enumerate(row_names):
        score = match_score(name, song)
        if score > best_score:
            best, best_score = index, score
    return best
