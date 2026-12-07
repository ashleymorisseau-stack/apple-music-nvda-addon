"""Auto-play the next song, and announce song changes.

Pure logic with no NVDA, wx, or Windows imports, so the NVDA add-on
and the wxPython app share it (build.py copies this file into
addon/appModules/, the same way it copies voice.py) and tests can
drive it directly.

The caller polls Apple Music every second or two and calls
AutoAdvance.update(title, playing, remaining_seconds). update()
returns a list of actions for the caller to carry out:

  ("announce", title)    the song changed: say what is playing now
  ("next",)              the song ended and playback stopped: press Next
  ("warn_unreadable",)   say once that the time left cannot be read

Apple Music already moves on to the next song by itself in most
cases. This only steps in when playback has stopped at the end of
a song. To avoid starting a song Ashley paused on purpose, it
presses Next only when ALL of these are true:

  - playback was seen playing since the last time it pressed Next,
  - the song was within NEAR_END_SECONDS of its end when last seen,
  - playback has been stopped for `polls_needed` polls in a row,
  - Ashley did not stop it with this helper's own Stop / Pause.

If Apple Music does not show the time left, the end of a song cannot
be told apart from a pause, so it never presses Next and says so
once, instead of guessing.
"""

NEAR_END_SECONDS = 5


def parse_remaining_seconds(text):
    """Parse Apple Music's time-left text, like '-0:03' or '-1:12'.

    Returns whole seconds, or None if the text is not a time-left
    value. Only the leading-minus form counts, so an elapsed time
    like '1:12' is never mistaken for time left.
    """
    if not isinstance(text, str):
        return None
    text = text.strip().replace("\u2212", "-")
    if not text.startswith("-") or ":" not in text:
        return None
    parts = text[1:].split(":")
    if not all(p.isdigit() for p in parts) or not 2 <= len(parts) <= 3:
        return None
    seconds = 0
    for part in parts:
        seconds = seconds * 60 + int(part)
    return seconds


class AutoAdvance:
    def __init__(self, polls_needed=2, warn_after_polls=5):
        self.polls_needed = polls_needed
        self.warn_after_polls = warn_after_polls
        self.enabled = False
        self._reset()

    def _reset(self):
        self._title = None
        self._near_end = False
        self._seen_playing = False
        self._stopped_polls = 0
        self._playing_polls = 0
        self._remaining_seen = False
        self._warned = False
        self._user_stopped = False

    def enable(self):
        self._reset()
        self.enabled = True

    def disable(self):
        self.enabled = False
        self._reset()

    def note_user_stop(self):
        """Ashley stopped or paused on purpose. Do not press Next."""
        self._user_stopped = True

    def update(self, title, playing, remaining_seconds):
        """Feed one look at Apple Music. Returns a list of actions.

        title: text of what is playing, or "" / None if unknown.
        playing: True, False, or None if the play state is unknown.
        remaining_seconds: whole seconds left, or None if not shown.
        """
        if not self.enabled:
            return []
        actions = []

        if title and title != self._title:
            if self._title is not None:
                actions.append(("announce", title))
            self._title = title
            self._near_end = False

        if remaining_seconds is not None:
            self._remaining_seen = True
            if playing is not False and remaining_seconds <= NEAR_END_SECONDS:
                self._near_end = True

        if playing is True:
            self._seen_playing = True
            self._stopped_polls = 0
            self._user_stopped = False
            self._playing_polls += 1
            if (
                not self._remaining_seen
                and not self._warned
                and self._playing_polls >= self.warn_after_polls
            ):
                self._warned = True
                actions.append(("warn_unreadable",))
        elif playing is False:
            self._stopped_polls += 1
            if (
                self._stopped_polls >= self.polls_needed
                and self._seen_playing
                and self._near_end
                and not self._user_stopped
            ):
                actions.append(("next",))
                # Do not press Next again until playback is seen again.
                self._seen_playing = False
                self._near_end = False
                self._stopped_polls = 0
        return actions
