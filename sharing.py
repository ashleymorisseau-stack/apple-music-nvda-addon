"""Share a playlist with a friend by text message.

Pure logic with no NVDA, wx, or Windows imports, so tests can drive
it directly. build.py copies this file into addon/appModules/, the
same way it copies voice.py and autoplay.py.

The friends list is a plain text file, friends.txt, kept in NVDA's
settings folder (appleMusicHelper/friends.txt), not in the add-on
folder, so add-on updates never erase it, it is never pushed to
GitHub, and it is never packed into the add-on that gets shared.
One friend per line, name, a comma, then the phone number:

    Zach, 555-123-4567
    Sarah, +1 (555) 987-6543

Blank lines and lines starting with # are skipped. A line without a
usable phone number is reported by name, never sent to.
"""
from urllib.parse import quote

FRIENDS_FILENAME = "friends.txt"

# Apple Music share links start with one of these.
LINK_PREFIXES = ("https://music.apple.com/", "http://music.apple.com/")


def clean_number(text):
    """Return the phone number with only digits and a leading +, or "".

    Needs 7 to 15 digits, the range phone numbers use, so a stray
    word or a short code is never treated as a number.
    """
    if not isinstance(text, str):
        return ""
    text = text.strip()
    plus = text.startswith("+")
    digits = "".join(ch for ch in text if ch.isdigit())
    if not 7 <= len(digits) <= 15:
        return ""
    return ("+" if plus else "") + digits


def parse_friends(text):
    """Parse friends.txt. Returns (friends, problems).

    friends is a list of (name, number) in file order, with no
    repeated names. problems lists the names (or lines) that had no
    usable phone number, so they can be said plainly.
    """
    friends = []
    problems = []
    seen = set()
    if not isinstance(text, str):
        return friends, problems
    for raw in text.splitlines():
        line = raw.strip().lstrip("\ufeff")
        if not line or line.startswith("#"):
            continue
        if "," not in line:
            problems.append(line)
            continue
        name, number = line.rsplit(",", 1)
        name = name.strip()
        number = clean_number(number)
        if not name or not number:
            problems.append(name or line)
            continue
        if name.lower() in seen:
            continue
        seen.add(name.lower())
        friends.append((name, number))
    return friends, problems


def is_share_link(text):
    """True when text is an Apple Music link and nothing else."""
    if not isinstance(text, str):
        return False
    text = text.strip()
    return text.startswith(LINK_PREFIXES) and not any(ch.isspace() for ch in text)


def message_text(friend_name, playlist, link):
    words = friend_name.split()
    first = words[0] if words else friend_name
    return f"Hey {first}, I want to share my Apple Music playlist {playlist} with you: {link}"


def sms_uri(number, body):
    """An sms: link that opens a new text to number with body filled in.

    The number is cleaned to digits and a leading + only, and the body
    is percent-encoded, so nothing in a friend's name, the playlist
    name, or the link can change what the link does.
    """
    number = clean_number(number)
    if not number:
        return ""
    return "sms:" + number + "?body=" + quote(body, safe="")
