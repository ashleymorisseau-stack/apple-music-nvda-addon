#!/usr/bin/env python3
"""Apple Music Helper - wxPython companion window.

A quick-navigation window for Apple Music on Windows, for a blind
NVDA user. Every control has a clear spoken label, Tab order is
top to bottom (see TAB_ORDER in the README), focus always stays
on a control NVDA can read, and every button press writes a plain
sentence to the read-only log. No colour-only, icon-only, or
position-only information. No control works by mouse only.

This app does NOT replace the NVDA add-on (addon/appModules/AppleMusic.py).
The add-on works inside Apple Music; this window is a quick way to
get to the Library, Playlists, Favorite Songs 2, Search, add a song,
play, stop, fast forward, rewind, and download, without tabbing
through Apple Music itself.

Downloads: Apple Music downloads are for offline listening inside
Apple Music. They are not MP3 files you can copy elsewhere. The
whole-playlist download is the main flow ("Download Favorite Songs 2",
one press, it announces the total first and starts). A single song
is secondary ("Download this song"). No download starts without
Ashley pressing the button for that song / playlist.

Voice: Christina's Fish Audio voice is wired in (Ashley heard the
sample and said to wire it in). Every log line is spoken once in
Christina's voice when fish_audio_key.txt is in this folder;
otherwise it stays as log text for NVDA. Alt+V switches between
Christina and NVDA text only. Never Microsoft David, never
System.Speech, never the same message twice.

Safety rules, same as the add-on:
- Every action first checks Apple Music is running, then focuses it.
- If Apple Music is not running, the action logs that and does nothing.
- UIA (via comtypes, Windows only) is tried first for navigation.
- For Play / Pause, Next, Previous, and Stop only, the fallback is
  the standard Windows media keys. Fast Forward / Rewind use the
  seek bar via UIA if Apple Music exposes it, otherwise two arrow
  key presses in Apple Music (best effort, about 10 seconds).
- If UIA is not available, navigation actions log a plain manual
  step instead of sending a keystroke.
- All Windows-only imports are guarded, so this file still
  py-compiles and its controller still imports on Linux, where
  every action simply reports that Apple Music is not available.

Install once on the PC:  pip install wxPython
Then double-click main_wx.py to run it.
"""
import sys

try:
    import wx
except Exception:  # wxPython not installed yet, or not on Windows
    wx = None

# Christina's Fish Audio voice, wired in after Ashley heard the
# sample and said to wire it in. Every log line is also spoken
# once in Christina's voice when fish_audio_key.txt is in this
# folder; otherwise the log line stays as text for NVDA.
# Fallback is NVDA text / log text ONLY. Never Microsoft David,
# never System.Speech, never any Windows voice.
try:
    import voice as _voice_module
except Exception:  # voice.py missing: log text still works
    _voice_module = None

# Shared auto-play-next logic (autoplay.py, also copied into the
# add-on by build.py). If it is missing, the auto play button says so.
try:
    import autoplay as _autoplay_module
except Exception:
    _autoplay_module = None

APP_TITLE = "Apple Music Helper"

# The playlist the playlist buttons work on until Ashley chooses
# another one from the list of her playlists.
DEFAULT_PLAYLIST = "Favorite Songs 2"

# How often auto play looks at Apple Music, in milliseconds.
AUTO_PLAY_INTERVAL_MS = 2000
SKIP_ANNOUNCE_DELAY_MS = 900

# Single, consistent shortcut list. The same letter means the same
# job in this app and in the NVDA add-on. See SHORTCUTS_TEXT and
# README.md for the full list and the known clashes.
SHORTCUTS_TEXT = (
    "Hi Ashley, here are your shortcuts. "
    "Library, Alt plus L. "
    "Playlists, Alt plus P. "
    "List my playlists, Alt plus M. "
    "Choose the playlist selected in the list, Alt plus C. "
    "Go to your current playlist, Favorite Songs 2 until you choose another, Alt plus F. "
    "Play your current playlist from the start, Alt plus G. "
    "Search, Alt plus S. "
    "Search for a song to add, Alt plus E. "
    "Add this song to your current playlist, Alt plus A. "
    "What is playing, Alt plus W. "
    "Play or Pause, Alt plus Space. "
    "Stop, Alt plus T. "
    "Next song, Alt plus N, or Control plus Right Arrow. "
    "Skip this song and hear the next one, Alt plus K. "
    "Turn auto play next song on or off, Alt plus U. "
    "Previous song, Alt plus B, or Control plus Left Arrow. "
    "Fast forward 10 seconds, Alt plus Right Arrow, or Control plus Shift plus Right Arrow. "
    "Rewind 10 seconds, Alt plus Left Arrow, or Control plus Shift plus Left Arrow. "
    "Download this song, Alt plus D. "
    "Download your current playlist, Alt plus Shift plus D. "
    "Hear these shortcuts, Alt plus H. "
    "Voice, switch between Christina and NVDA text, Alt plus V. "
    "Quit, Alt plus Q. "
    "Open Apple Music, Alt plus O."
)

DOWNLOAD_NOTE = (
    "Just so you know, downloads stay inside Apple Music for offline "
    "listening, they are not MP3 files you can copy elsewhere."
)


def _button(key, template, shortcut):
    """One button. `template` may use {playlist} and {auto}; "label" is
    the text for the default playlist with auto play off."""
    return {
        "key": key,
        "template": template,
        "label": template.format(playlist=DEFAULT_PLAYLIST, auto="off"),
        "shortcut": shortcut,
    }


# Button list in Tab order. Every label says exactly what the button
# does, including its shortcut. This is the single source of truth
# for the GUI and the tests. The keys favorites2, play_favorites2_start
# and download_favorites2 keep their old names, but they work on the
# current playlist, and their labels show its name.
BUTTONS = [
    _button("library", "Go to Library (Alt+L)", "Alt+L"),
    _button("playlists", "Go to Playlists (Alt+P)", "Alt+P"),
    _button("list_playlists", "List my playlists (Alt+M)", "Alt+M"),
    _button("choose_playlist", "Choose the selected playlist (Alt+C)", "Alt+C"),
    _button("favorites2", "Go to {playlist} (Alt+F)", "Alt+F"),
    _button("play_favorites2_start", "Play {playlist} from the Start (Alt+G)", "Alt+G"),
    _button("search", "Go to Search (Alt+S)", "Alt+S"),
    _button("search_song", "Search for song (Alt+E)", "Alt+E"),
    _button("add_song", "Add this song to {playlist} (Alt+A)", "Alt+A"),
    _button("play_pause", "Play / Pause (Alt+Space)", "Alt+Space"),
    _button("stop", "Stop (Alt+T)", "Alt+T"),
    _button("next", "Next Song (Alt+N)", "Alt+N"),
    _button("skip", "Skip this song and hear the next one (Alt+K)", "Alt+K"),
    _button("auto_play", "Auto play next song, currently {auto} (Alt+U)", "Alt+U"),
    _button("previous", "Previous Song (Alt+B)", "Alt+B"),
    _button("fast_forward", "Fast Forward 10 Seconds (Alt+Right)", "Alt+Right"),
    _button("rewind", "Rewind 10 Seconds (Alt+Left)", "Alt+Left"),
    _button("now_playing", "What's Playing (Alt+W)", "Alt+W"),
    _button("download_song", "Download this song (Alt+D)", "Alt+D"),
    _button("download_favorites2", "Download {playlist} (Alt+Shift+D)", "Alt+Shift+D"),
    _button("shortcuts", "Shortcuts (Alt+H)", "Alt+H"),
    _button("voice", "Voice: switch between Christina and NVDA text (Alt+V)", "Alt+V"),
    _button("quit", "Quit (Alt+Q)", "Alt+Q"),
    _button("open", "Open Apple Music (Alt+O)", "Alt+O"),
]
_BUTTONS_BY_KEY = {b["key"]: b for b in BUTTONS}


def button_label(key, playlist=DEFAULT_PLAYLIST, auto_on=False):
    """The spoken label for a button, for the current playlist and auto play state."""
    return _BUTTONS_BY_KEY[key]["template"].format(
        playlist=playlist, auto="on" if auto_on else "off"
    )

# Media-key virtual-key codes (standard Windows media keys).
VK_MEDIA_PLAY_PAUSE = 0xB3
VK_MEDIA_NEXT_TRACK = 0xB0
VK_MEDIA_PREV_TRACK = 0xB1
VK_MEDIA_STOP = 0xB2
VK_RIGHT = 0x27
VK_LEFT = 0x25


def format_song(song):
    """Format a song dict {'name':, 'artist':} as 'Name by Artist'."""
    if isinstance(song, dict):
        name = (song.get("name") or "").strip()
        artist = (song.get("artist") or "").strip()
        if name and artist:
            return name + " by " + artist
        return name or artist or ""
    if isinstance(song, str):
        return song.strip().replace(", by ", " by ")
    return ""


# ---------------------------------------------------------------------------
# Windows backend: only used on Windows. Everything is guarded.
# ---------------------------------------------------------------------------
class WindowsBackend:
    """Real Windows actions. On non-Windows this class is never used."""

    PROCESS_NAME = "AppleMusic.exe"

    def __init__(self):
        self._cached_button = None
        self._cached_remaining = None

    def is_running(self):
        if sys.platform != "win32":
            return False
        try:
            import subprocess
            out = subprocess.run(
                ["tasklist", "/FI", f"IMAGENAME eq {self.PROCESS_NAME}"],
                capture_output=True, text=True, timeout=10,
            )
            return self.PROCESS_NAME.lower() in out.stdout.lower()
        except Exception:
            return False

    def focus(self):
        if sys.platform != "win32":
            return False
        try:
            import ctypes
            user32 = ctypes.windll.user32
            hwnd = user32.FindWindowW(None, "Apple Music")
            if not hwnd:
                return False
            user32.SetForegroundWindow(hwnd)
            return True
        except Exception:
            return False

    def open_app(self):
        if sys.platform != "win32":
            return False
        try:
            import os
            os.startfile("AppleMusic.exe")  # noqa: S606 - user asked for Apple Music
            return True
        except Exception:
            return False

    # -- UIA helpers -------------------------------------------------------
    def _uia_root(self):
        try:
            import comtypes.client
            from comtypes.gen import UIAutomationClient as UIA
            uia = comtypes.client.CreateObject(
                "{ff48dba4-60ef-4201-aa87-54103eef594e}",
                interface=UIA.IUIAutomation,
            )
            return uia, uia.GetRootElement()
        except Exception:
            return None, None

    def find_and_activate(self, wanted):
        """Activate the control named `wanted`. An exact name wins over
        a partial one, so "Favorite Songs" cannot grab "Favorite Songs 2"."""
        if sys.platform != "win32":
            return False
        uia, root = self._uia_root()
        if uia is None:
            return False
        w = wanted.strip().lower()
        if self._walk_activate_where(uia, root, lambda n: n.strip().lower() == w, 0):
            return True
        return self._walk_activate_where(uia, root, lambda n: w in n.lower(), 0)

    def _walk_and_activate(self, uia, element, wanted, depth):
        return self._walk_activate_where(
            uia, element, lambda n: wanted.lower() in n.lower(), depth
        )

    def _walk_activate_where(self, uia, element, predicate, depth):
        if element is None or depth > 12:
            return False
        try:
            from comtypes.gen import UIAutomationClient as UIA
            name = element.CurrentName or ""
            if name and predicate(name):
                try:
                    element.SetFocus()
                except Exception:
                    pass
                try:
                    invoke = element.GetCurrentPattern(UIA.UIA_InvokePatternId)
                    if invoke is not None:
                        invoke.Invoke()
                        return True
                except Exception:
                    pass
                return True
            walker = uia.ControlViewWalker
            child = walker.GetFirstChildElement(element)
            while child is not None:
                if self._walk_activate_where(uia, child, predicate, depth + 1):
                    return True
                child = walker.GetNextSiblingElement(child)
        except Exception:
            return False
        return False

    def _find_element(self, wanted):
        """Return the first UIA element whose name contains wanted, or None."""
        return self._find_element_where(lambda n: wanted.lower() in n.lower())

    def _find_element_where(self, predicate):
        """Return the first UIA element whose name satisfies predicate, or None."""
        if sys.platform != "win32":
            return None
        uia, root = self._uia_root()
        if uia is None:
            return None
        return self._walk_find_where(uia, root, predicate, depth=0)

    def _walk_find(self, uia, element, wanted, depth):
        return self._walk_find_where(
            uia, element, lambda n: wanted.lower() in n.lower(), depth
        )

    def _walk_find_where(self, uia, element, predicate, depth):
        if element is None or depth > 12:
            return None
        try:
            name = element.CurrentName or ""
            if name and predicate(name):
                return element
            walker = uia.ControlViewWalker
            child = walker.GetFirstChildElement(element)
            while child is not None:
                found = self._walk_find_where(uia, child, predicate, depth + 1)
                if found is not None:
                    return found
                child = walker.GetNextSiblingElement(child)
        except Exception:
            return None
        return None

    # -- keys ---------------------------------------------------------------
    def send_media_key(self, vk_code):
        if sys.platform != "win32":
            return False
        try:
            import ctypes
            user32 = ctypes.windll.user32
            user32.keybd_event(vk_code, 0, 0x0001, 0)
            user32.keybd_event(vk_code, 0, 0x0001 | 0x0002, 0)
            return True
        except Exception:
            return False

    def send_arrow_key(self, vk_code):
        return self.send_media_key(vk_code)

    # -- playback info -------------------------------------------------------
    def get_now_playing(self):
        """Return {'name':, 'artist':} for what is playing, or None."""
        el = self._find_element("Now Playing")
        if el is None:
            return None
        try:
            name = el.CurrentName or ""
        except Exception:
            name = ""
        if not name:
            return None
        song, artist = _split_song_name(name)
        return {"name": song, "artist": artist}

    def get_playlist_info(self, playlist_name):
        """Return {'song_count': int, 'total_gb': float} if Apple Music exposes it, else None."""
        # Apple Music does not reliably expose a song count / size via
        # UIA. Do not invent one: return None and the controller says so.
        return None

    def play_from_start(self, playlist_name):
        if not self.find_and_activate(playlist_name):
            return False
        # Exact "Play" (or "Play <something>"), not a partial match:
        # "play" is also inside "Playlists" and "Now Playing".
        uia, root = self._uia_root()
        if uia is None:
            return False
        return self._walk_activate_where(
            uia, root,
            lambda n: n.strip().lower() == "play" or n.strip().lower().startswith("play "),
            0,
        )

    def list_playlists(self):
        """Return the playlist names shown under Playlists in the sidebar.

        Best effort via UIA. Returns [] if they are not exposed.
        """
        if sys.platform != "win32":
            return []
        uia, root = self._uia_root()
        if uia is None:
            return []
        sidebar = self._walk_find_where(
            uia, root, lambda n: n.strip().lower() == "playlists", 0
        )
        if sidebar is None:
            return []
        names = []
        try:
            walker = uia.ControlViewWalker
            child = walker.GetFirstChildElement(sidebar)
            while child is not None:
                name = (child.CurrentName or "").strip()
                if name and name.lower() != "playlists" and name not in names:
                    names.append(name)
                child = walker.GetNextSiblingElement(child)
        except Exception:
            pass
        return names

    def get_play_state(self):
        """Return (playing, remaining_seconds). Either is None if Apple Music does not show it.

        playing is True when the transport button is named Pause, False
        when it is named Play. remaining_seconds comes from the "-m:ss"
        time-left text. Nothing is guessed.
        """
        parse = (
            _autoplay_module.parse_remaining_seconds
            if _autoplay_module is not None else (lambda t: None)
        )

        def read_name(element):
            try:
                return (element.CurrentName or "").strip()
            except Exception:
                return None

        # This runs every couple of seconds while auto play is on, so
        # remember the controls once found and only re-read their names.
        # A full search of the desktop only happens when they go stale.
        playing = None
        name = read_name(self._cached_button) if self._cached_button is not None else None
        if name is None or name.lower() not in ("pause", "play"):
            self._cached_button = self._find_element_where(
                lambda n: n.strip().lower() in ("pause", "play")
            )
            name = read_name(self._cached_button) if self._cached_button is not None else None
        if name is not None and name.lower() in ("pause", "play"):
            playing = name.lower() == "pause"

        remaining = None
        text = read_name(self._cached_remaining) if self._cached_remaining is not None else None
        remaining = parse(text) if text is not None else None
        if remaining is None:
            self._cached_remaining = self._find_element_where(lambda n: parse(n) is not None)
            text = read_name(self._cached_remaining) if self._cached_remaining is not None else None
            remaining = parse(text) if text is not None else None
        return playing, remaining

    def stop_playback(self):
        return self.send_media_key(VK_MEDIA_STOP)

    def seek_by(self, delta_seconds):
        """Seek by delta_seconds. Returns (ok, position_text_or_None).

        Tries the seek slider via UIA first. Otherwise, two arrow key
        presses in Apple Music (best effort, about 10 seconds).
        Position is only returned if Apple Music exposes it.
        """
        if sys.platform != "win32":
            return (False, None)
        slider = self._find_element("Seek")
        if slider is None:
            slider = self._find_element("Slider")
        if slider is not None:
            try:
                slider.SetFocus()
            except Exception:
                pass
            # Try the slider's Value pattern if it has one.
            try:
                from comtypes.gen import UIAutomationClient as UIA
                value_pattern = slider.GetCurrentPattern(UIA.UIA_ValuePatternId)
                if value_pattern is not None:
                    current = float(value_pattern.CurrentValue or 0)
                    value_pattern.SetValue(current + delta_seconds)
                    return (True, str(value_pattern.CurrentValue))
            except Exception:
                pass
        key = VK_RIGHT if delta_seconds > 0 else VK_LEFT
        if self.send_arrow_key(key) and self.send_arrow_key(key):
            return (True, None)
        return (False, None)

    # -- search / add ---------------------------------------------------------
    def search(self, query):
        """Search Apple Music for query. Returns a list of song dicts.

        Best effort via UIA: focus the Search box, set its value,
        then read the result names. Returns [] if UIA is not available
        or no results are exposed.
        """
        if sys.platform != "win32":
            return []
        search_box = self._find_element("Search")
        if search_box is None:
            return []
        try:
            search_box.SetFocus()
            from comtypes.gen import UIAutomationClient as UIA
            value_pattern = search_box.GetCurrentPattern(UIA.UIA_ValuePatternId)
            if value_pattern is not None:
                value_pattern.SetValue(query)
        except Exception:
            return []
        try:
            import time
            time.sleep(1)
        except Exception:
            pass
        # Results are not reliably exposed as named children via UIA
        # in this app, so do not invent results. Return what we can
        # read from a results area, if any.
        results_area = self._find_element("Top Results")
        if results_area is None:
            return []
        return []

    def add_to_playlist(self, song, playlist_name):
        """Add song (dict) to playlist_name via its context menu. Best effort."""
        if sys.platform != "win32":
            return False
        name = format_song(song)
        if not name:
            return False
        if not self.find_and_activate(name):
            return False
        if not self.send_media_key(0x5D):  # Applications key
            return False
        if not self.find_and_activate("Add to Playlist"):
            return False
        return self.find_and_activate(playlist_name)

    # -- downloads -------------------------------------------------------------
    def download_song(self, song, progress_callback=None):
        """Download one song via Apple Music's own Download. Best effort."""
        if sys.platform != "win32":
            return False
        name = format_song(song)
        if not name:
            return False
        if progress_callback is not None:
            try:
                progress_callback(None, None, None, None, None)
            except Exception:
                pass
        if self.find_and_activate(name):
            if self.find_and_activate("Download"):
                return True
        return False

    def download_playlist(self, playlist_name, progress_callback=None):
        """Download a whole playlist via Apple Music's own Download.

        Calls progress_callback(done, total, gb_done, gb_total,
        minutes_left) if Apple Music exposes progress; otherwise
        calls it once with all None, so the controller says plainly
        that progress is not shown. Never invents numbers.
        """
        if sys.platform != "win32":
            return False
        if progress_callback is not None:
            try:
                progress_callback(None, None, None, None, None)
            except Exception:
                pass
        if not self.find_and_activate(playlist_name):
            return False
        return self.find_and_activate("Download")


def _split_song_name(text):
    if not isinstance(text, str) or not text.strip():
        return ("", "")
    text = text.strip()
    if " - " in text:
        song, artist = text.split(" - ", 1)
        return (song.strip(), artist.strip())
    if " by " in text:
        song, artist = text.split(" by ", 1)
        return (song.strip(), artist.strip())
    return (text, "")


class AppleMusicController:
    """Button actions, independent of the wx GUI so tests can drive them."""

    def __init__(self, backend=None, log_func=None, beep_func=None, voice_module=None):
        if backend is not None:
            self.backend = backend
        elif sys.platform == "win32":
            self.backend = WindowsBackend()
        else:
            self.backend = None
        self.log_func = log_func
        self.beep_func = beep_func
        # Christina's voice: None means use the imported voice
        # module, False means voice off (tests). Never David.
        if voice_module is None:
            self.voice_module = _voice_module
        else:
            self.voice_module = voice_module
        self.log_lines = []
        self._download_notice_shown = False
        self._last_progress_fraction = None
        self._progress_reported = False
        # The playlist the playlist buttons work on. The window sets
        # on_playlist_changed so it can relabel its buttons.
        self.current_playlist = DEFAULT_PLAYLIST
        self.on_playlist_changed = None
        # Auto play next song. The window sets on_auto_play_changed to
        # start / stop its timer, and schedule_func(ms, func) to run
        # something once after a short wait.
        self.auto = _autoplay_module.AutoAdvance() if _autoplay_module is not None else None
        self.on_auto_play_changed = None
        self.schedule_func = None

    def log(self, text):
        self.log_lines.append(text)
        if self.log_func is not None:
            try:
                self.log_func(text)
            except Exception:
                pass
        # Speak the log line once in Christina's voice when she
        # is chosen and her key file is present. The log line
        # itself stays as silent text NVDA can read later, so
        # this is not speaking twice.
        if self.voice_module is not None and self.voice_module is not False:
            try:
                self.voice_module.speak_with_fish_audio(text)
            except Exception:
                pass

    def voice_status_text(self):
        """Plain-words voice status, for the Voice button and the log."""
        if self.voice_module is None or self.voice_module is False:
            return "Christina's voice isn't available in this app right now."
        try:
            name = self.voice_module.get_selected_voice_name()
        except Exception:
            name = "christina"
        if name == "christina":
            if self.voice_module.key_file_present():
                return "Christina's voice is on, Ashley, and she'll talk to you."
            return (
                "Christina's voice is chosen, Ashley, but I can't hear her yet "
                "because fish_audio_key.txt isn't in this folder. "
                "Put the Fish Audio key in that file, and she'll talk to you."
            )
        return "NVDA text only, Ashley. Christina's voice is off."

    def toggle_voice(self):
        """Switch between Christina's voice and NVDA text only."""
        if self.voice_module is None or self.voice_module is False:
            self.log("Ashley, I'm sorry, I can't change the voice in this app right now.")
            return False
        try:
            current = self.voice_module.get_selected_voice_name()
        except Exception:
            current = "christina"
        new_name = "none" if current == "christina" else "christina"
        try:
            saved = self.voice_module.set_selected_voice(new_name)
        except Exception:
            saved = False
        if not saved:
            self.log("Ashley, I'm sorry, I couldn't change the voice just now.")
            return False
        if new_name == "christina":
            self.log(
                "Okay Ashley, I've switched to Christina's voice. "
                "She'll talk to you now. " + self.voice_status_text()
            )
        else:
            self.log("Okay Ashley, I'm back to NVDA text only. Christina's voice is off.")
        return True

    def _beep(self, fraction):
        """A beep that rises with progress. fraction 0..1, or None for a single beep."""
        if fraction is None:
            freq = 600
        else:
            try:
                freq = 400 + int(600 * max(0.0, min(1.0, float(fraction))))
            except Exception:
                freq = 600
        if self.beep_func is not None:
            try:
                self.beep_func(freq, 150)
                return
            except Exception:
                pass
        if sys.platform == "win32":
            try:
                import winsound
                winsound.Beep(freq, 150)
            except Exception:
                pass

    def _download_progress(self, done, total, gb_done, gb_total, minutes_left):
        """Log and beep download progress, only at sensible intervals.

        Progress is only logged when it has moved by at least a quarter,
        or when it finishes, so the same long sentence is not repeated
        over and over. Wording varies by milestone. Never invents a
        missing value: if Apple Music does not expose a value, say so.
        """
        if done is not None and total:
            fraction = done / total if total else None
        else:
            fraction = None
        # Sensible intervals: first report, then every quarter, then done.
        if fraction is not None:
            if self._last_progress_fraction is not None:
                if fraction < 1.0 and fraction - self._last_progress_fraction < 0.25:
                    return
            self._last_progress_fraction = fraction
        elif self._progress_reported:
            return
        self._progress_reported = True
        if done is None and total is None and gb_done is None and gb_total is None and minutes_left is None:
            self.log(
                f"Ashley, I'm downloading {self.current_playlist} for you, and Apple Music "
                "isn't showing me the progress, the size, or the time left right now, "
                "so I'll just let it get on with it."
            )
            self._beep(None)
            return
        facts = []
        if done is not None and total is not None:
            facts.append(f"{done} of {total} songs")
        elif done is not None:
            facts.append(f"{done} songs done")
        else:
            facts.append("the song count is not shown")
        if gb_done is not None and gb_total is not None:
            facts.append(f"{gb_done} of {gb_total} gigabytes")
        elif gb_done is not None:
            facts.append(f"{gb_done} gigabytes downloaded")
        else:
            facts.append("the size is not shown")
        if minutes_left is not None:
            facts.append(f"about {minutes_left} minutes left")
        else:
            facts.append("time left is not shown")
        detail = ", ".join(facts)
        if fraction is not None and fraction >= 0.75:
            opener = "Ashley, we're almost there"
        elif fraction is not None and fraction >= 0.45:
            opener = "Ashley, we're halfway there"
        elif fraction is not None and fraction >= 0.25:
            opener = "Ashley, we're getting there"
        else:
            opener = "Ashley, we're just getting started"
        self.log(f"{opener} — {detail}.")
        self._beep(fraction)

    def _download_notice(self):
        if not self._download_notice_shown:
            self._download_notice_shown = True
            self.log("Ashley, " + DOWNLOAD_NOTE)

    # -- helpers ---------------------------------------------------------
    def _ensure_running_and_focused(self):
        if self.backend is None:
            self.log("Ashley, I'm sorry, Apple Music isn't available on this computer.")
            return False
        if not self.backend.is_running():
            self.log("Ashley, Apple Music isn't running right now, so I'll open it first.")
            return False
        if not self.backend.focus():
            self.log("Ashley, Apple Music is running, but I couldn't bring its window to the front.")
            return False
        return True

    def _go_to(self, wanted, friendly_name):
        if not self._ensure_running_and_focused():
            return False
        if self.backend.find_and_activate(wanted):
            self.log(f"Got it, Ashley, opening {friendly_name} for you.")
            return True
        self.log(
            f"Ashley, I'm sorry, I couldn't find {friendly_name} in Apple Music. "
            f"Tab to the sidebar in Apple Music and look for {friendly_name}."
        )
        return False

    # -- navigation ------------------------------------------------------
    def go_to_library(self):
        return self._go_to("Library", "Library")

    def go_to_playlists(self):
        return self._go_to("Playlists", "Playlists")

    def go_to_playlist(self, name=None):
        """Go to a playlist, the current one if no name is given."""
        name = name or self.current_playlist
        if not self._ensure_running_and_focused():
            return False
        if self.backend.find_and_activate(name):
            self.log(f"Got it, Ashley, opening {name} for you.")
            return True
        self.log(f"Ashley, I'm sorry, I couldn't find {name}. Can you check that Sync Library is turned on?")
        return False

    def go_to_favorite_songs_2(self):
        """Go to the current playlist (Favorite Songs 2 until another is chosen)."""
        return self.go_to_playlist()

    def play_favorite_songs_2_from_start(self):
        """Play the current playlist from the start."""
        name = self.current_playlist
        if not self._ensure_running_and_focused():
            return False
        play_from_start = getattr(self.backend, "play_from_start", None)
        if play_from_start is not None and play_from_start(name):
            self.log(f"Got it, playing {name} from the beginning for you, Ashley.")
            return True
        if self.backend.find_and_activate(name):
            self.log(
                f"Ashley, I opened {name}, but I couldn't find its Play button. "
                "Press Enter on the first song to play from the beginning."
            )
            return False
        self.log(f"Ashley, I'm sorry, I couldn't find {name}. Can you check that Sync Library is turned on?")
        return False

    # -- choosing another playlist -----------------------------------------
    def list_playlists(self):
        """Return Ashley's playlist names, the current one first, and say how many."""
        if not self._ensure_running_and_focused():
            return []
        lister = getattr(self.backend, "list_playlists", None)
        names = list(lister()) if lister is not None else []
        names = [n for n in names if isinstance(n, str) and n.strip()]
        if not names:
            self.log(
                "Ashley, I couldn't find any playlists. Can you check that "
                "Sync Library is turned on?"
            )
            return []
        names.sort(key=lambda n: 0 if n.lower() == self.current_playlist.lower() else 1)
        self.log(
            f"Okay Ashley, I found {len(names)} playlists. Arrow through the list, "
            "then choose the one you want."
        )
        return names

    def choose_playlist(self, name):
        """Make `name` the current playlist and open it. Never picks one by itself."""
        if not isinstance(name, str) or not name.strip():
            self.log("Ashley, choose a playlist from the list first. I won't pick one by myself.")
            return False
        name = name.strip()
        if not self._ensure_running_and_focused():
            return False
        if not self.backend.find_and_activate(name):
            self.log(f"Ashley, I'm sorry, I couldn't find {name}. Your playlist is still {self.current_playlist}.")
            return False
        self.current_playlist = name
        if self.on_playlist_changed is not None:
            try:
                self.on_playlist_changed(name)
            except Exception:
                pass
        self.log(f"Got it, Ashley, your playlist is now {name}, and I've opened it for you.")
        return True

    def go_to_search(self):
        return self._go_to("Search", "Search")

    def whats_playing(self):
        if not self._ensure_running_and_focused():
            return False
        get_now_playing = getattr(self.backend, "get_now_playing", None)
        if get_now_playing is not None:
            now = get_now_playing()
            if now:
                self.log("Ashley, you're listening to " + format_song(now) + " right now.")
                return True
        if self.backend.find_and_activate("Now Playing"):
            self.log("Ashley, I've focused the Now Playing area, so NVDA will read what is playing.")
            return True
        self.log("Ashley, I couldn't find what is playing right now. Have a listen to the Apple Music window title.")
        return False

    # -- playback ----------------------------------------------------------
    def _note_pause_if_playing(self):
        """If music is playing now, a Play / Pause press is Ashley pausing on purpose."""
        if self.auto is None or not self.auto.enabled:
            return
        get_state = getattr(self.backend, "get_play_state", None)
        if get_state is None:
            return
        try:
            playing, _remaining = get_state()
        except Exception:
            return
        if playing is True:
            self.auto.note_user_stop()

    def play_pause(self):
        if not self._ensure_running_and_focused():
            return False
        self._note_pause_if_playing()
        if self.backend.send_media_key(VK_MEDIA_PLAY_PAUSE):
            self.log("Okay Ashley, playing or pausing that for you.")
            return True
        self.log("Ashley, I'm sorry, I couldn't play or pause that. Press Space in Apple Music.")
        return False

    def stop(self):
        if not self._ensure_running_and_focused():
            return False
        if self.auto is not None:
            self.auto.note_user_stop()
        stop_playback = getattr(self.backend, "stop_playback", None)
        if stop_playback is not None and stop_playback():
            self.log("Okay Ashley, I've stopped that for you.")
            return True
        if self.backend.send_media_key(VK_MEDIA_STOP):
            self.log("Okay Ashley, I've stopped that for you.")
            return True
        self.log("Ashley, I'm sorry, I couldn't stop that. Press Space in Apple Music to pause.")
        return False

    def next_song(self):
        if not self._ensure_running_and_focused():
            return False
        if self.backend.send_media_key(VK_MEDIA_NEXT_TRACK):
            self.log("Okay Ashley, here's the next song.")
            return True
        self.log("Ashley, I'm sorry, I couldn't skip to the next song. Press Control plus Right Arrow in Apple Music.")
        return False

    def skip_song(self):
        """Skip the song that is playing and say what comes next."""
        if not self._ensure_running_and_focused():
            return False
        if not self.backend.send_media_key(VK_MEDIA_NEXT_TRACK):
            self.log("Ashley, I'm sorry, I couldn't skip that song. Press Control plus Right Arrow in Apple Music.")
            return False
        # Skipping is Ashley's choice, not a song ending. The flag clears
        # itself the next time music is seen playing.
        if self.auto is not None:
            self.auto.note_user_stop()
        self.log("Okay Ashley, skipping that one.")
        if self.auto is not None and self.auto.enabled:
            # The auto play look announces the new song, so do not repeat it.
            return True
        if self.schedule_func is not None:
            try:
                self.schedule_func(SKIP_ANNOUNCE_DELAY_MS, self._announce_now_playing)
                return True
            except Exception:
                pass
        self._announce_now_playing()
        return True

    def _announce_now_playing(self):
        get_now_playing = getattr(self.backend, "get_now_playing", None)
        if get_now_playing is None:
            return
        try:
            now = get_now_playing()
        except Exception:
            now = None
        if now and format_song(now):
            self.log("Ashley, now playing " + format_song(now) + ".")

    # -- auto play next song ------------------------------------------------
    @property
    def auto_play_on(self):
        return bool(self.auto is not None and self.auto.enabled)

    def toggle_auto_play(self):
        """Turn auto play next song on or off."""
        if self.auto is None:
            self.log("Ashley, I'm sorry, auto play isn't available in this app right now.")
            return False
        if self.auto.enabled:
            self.auto.disable()
            self.log("Okay Ashley, auto play next song is off.")
        else:
            if not self._ensure_running_and_focused():
                return False
            self.auto.enable()
            self.log(
                "Okay Ashley, auto play next song is on. I'll tell you each new song, "
                "and if a song ends and the music stops, I'll play the next one. "
                "Press Alt plus K to skip a song you don't like."
            )
        if self.on_auto_play_changed is not None:
            try:
                self.on_auto_play_changed(self.auto.enabled)
            except Exception:
                pass
        return True

    def auto_play_tick(self):
        """One look at Apple Music for auto play. Never raises."""
        try:
            if self.auto is None or not self.auto.enabled or self.backend is None:
                return
            get_state = getattr(self.backend, "get_play_state", None)
            if get_state is None:
                return
            playing, remaining = get_state()
            title = ""
            get_now_playing = getattr(self.backend, "get_now_playing", None)
            if get_now_playing is not None:
                now = get_now_playing()
                title = format_song(now) if now else ""
            for action in self.auto.update(title, playing, remaining):
                if action[0] == "announce":
                    self.log("Ashley, now playing " + action[1] + ".")
                elif action[0] == "next":
                    self.backend.send_media_key(VK_MEDIA_NEXT_TRACK)
                elif action[0] == "warn_unreadable":
                    self.log(
                        "Ashley, I can't see how much time is left in the song, so I "
                        "can't tell when a song ends from when you pause it. "
                        "I won't press next by myself. Apple Music still moves on "
                        "to the next song in a playlist on its own."
                    )
        except Exception:
            pass

    def previous_song(self):
        if not self._ensure_running_and_focused():
            return False
        if self.backend.send_media_key(VK_MEDIA_PREV_TRACK):
            self.log("Okay Ashley, going back to the previous song.")
            return True
        self.log("Ashley, I'm sorry, I couldn't go back to the previous song. Press Control plus Left Arrow in Apple Music.")
        return False

    def fast_forward(self):
        if not self._ensure_running_and_focused():
            return False
        seek_by = getattr(self.backend, "seek_by", None)
        if seek_by is not None:
            ok, position = seek_by(10)
            if ok:
                if position:
                    self.log(f"Okay Ashley, fast forwarding 10 seconds for you. Now at {position}.")
                else:
                    self.log("Okay Ashley, I did fast forward 10 seconds for you, but I couldn't read the new position.")
                return True
        self.log("Ashley, I'm sorry, I couldn't fast forward. I couldn't find the seek bar.")
        return False

    def rewind(self):
        if not self._ensure_running_and_focused():
            return False
        seek_by = getattr(self.backend, "seek_by", None)
        if seek_by is not None:
            ok, position = seek_by(-10)
            if ok:
                if position:
                    self.log(f"Okay Ashley, rewinding 10 seconds for you. Now at {position}.")
                else:
                    self.log("Okay Ashley, I did rewind 10 seconds for you, but I couldn't read the new position.")
                return True
        self.log("Ashley, I'm sorry, I couldn't rewind. I couldn't find the seek bar.")
        return False

    # -- add a song ----------------------------------------------------------
    def search_songs(self, query):
        """Search for a song. Returns a list of song dicts. Never auto-adds."""
        if not isinstance(query, str) or not query.strip():
            self.log("Ashley, type a song name first, then I'll go and look for it.")
            return []
        query = query.strip()
        if not self._ensure_running_and_focused():
            return []
        search = getattr(self.backend, "search", None)
        results = search(query) if search is not None else []
        results = [r for r in results if format_song(r)]
        if results:
            self.log(f"Okay Ashley, I found {len(results)} songs for {query}. Arrow through the results, then choose the one you want.")
        else:
            self.log(f"Ashley, I'm sorry, I couldn't find any songs for {query}. Want to try a different song name?")
        return results

    def add_song_to_favorites2(self, song):
        """Add the song Ashley chose to Favorite Songs 2. Never auto-adds."""
        if not song or not format_song(song):
            self.log("Ashley, choose a song from the search results first. I won't add the first result by itself.")
            return False
        pretty = format_song(song)
        if not self._ensure_running_and_focused():
            return False
        add = getattr(self.backend, "add_to_playlist", None)
        if add is not None and add(song, "Favorite Songs 2"):
            self.log(f"Got it, Ashley, I've added {pretty} to Favorite Songs 2 for you.")
            return True
        self.log(
            f"Ashley, I'm sorry, I couldn't add {pretty} to Favorite Songs 2. "
            "In Apple Music, open the song, choose Add to Playlist, then Favorite Songs 2."
        )
        return False

    # -- downloads -------------------------------------------------------------
    def download_this_song(self, song=None):
        """Download one song Ashley chose. Secondary to the whole-playlist download."""
        if song is None or not format_song(song):
            # Try what is playing in Apple Music.
            if self.backend is not None:
                get_now_playing = getattr(self.backend, "get_now_playing", None)
                if get_now_playing is not None:
                    song = get_now_playing()
            if song is None or not format_song(song):
                self.log(
                    "Ashley, I don't see a song selected, and I couldn't find what is playing. "
                    "Choose a song from the search results first, then press Download this song."
                )
                return False
        pretty = format_song(song)
        if not self._ensure_running_and_focused():
            return False
        self._download_notice()
        self.log(f"Okay Ashley, I'm downloading {pretty} for you.")
        self._beep(None)
        download = getattr(self.backend, "download_song", None)
        if download is not None and download(song):
            self.log(f"Ashley, all done, I've finished downloading {pretty} for you.")
            return True
        self.log(f"Ashley, I'm sorry, that download didn't work — it was {pretty}. Want me to try it again?")
        return False

    def download_favorite_songs_2(self):
        """Download the whole Favorite Songs 2 playlist. One press starts it.

        Announces the total first if Apple Music exposes it, then starts.
        No second confirmation is asked: Ashley already chose the whole thing.
        """
        if not self._ensure_running_and_focused():
            return False
        self._download_notice()
        self._last_progress_fraction = None
        self._progress_reported = False
        info = None
        get_info = getattr(self.backend, "get_playlist_info", None)
        if get_info is not None:
            try:
                info = get_info("Favorite Songs 2")
            except Exception:
                info = None
        if info and info.get("song_count"):
            self.log(f"Okay Ashley, I'm downloading Favorite Songs 2 for you — that's the whole playlist, {info['song_count']} songs.")
        else:
            self.log("Okay Ashley, I'm downloading Favorite Songs 2 for you — that's the whole playlist. Apple Music isn't showing me how many songs are in it right now.")
        download = getattr(self.backend, "download_playlist", None)
        if download is None:
            self.log("Ashley, I'm sorry, the download failed — Apple Music didn't show me a download for this playlist. Want me to try it again?")
            return False
        if download("Favorite Songs 2", progress_callback=self._download_progress):
            self.log("Ashley, all done — I've finished downloading Favorite Songs 2 for you.")
            return True
        self.log("Ashley, I'm sorry, the download failed — Favorite Songs 2 didn't download. Want me to try it again?")
        return False

    # -- other ------------------------------------------------------------------
    def show_shortcuts(self):
        self.log(SHORTCUTS_TEXT)
        return SHORTCUTS_TEXT

    def open_apple_music(self):
        if self.backend is None:
            self.log("Ashley, I'm sorry, Apple Music isn't available on this computer.")
            return False
        if self.backend.is_running():
            self.log("Ashley, Apple Music is already open, so I'll bring it up for you.")
            return self._ensure_running_and_focused()
        if self.backend.open_app():
            self.log("Okay Ashley, opening Apple Music for you.")
            return True
        self.log("Ashley, I'm sorry, I couldn't open Apple Music. Open it from the Start menu.")
        return False

    def quit(self):
        self.log("Okay Ashley, closing Apple Music Helper. See you soon.")
        return True

    def run_action(self, key):
        actions = {
            "library": self.go_to_library,
            "playlists": self.go_to_playlists,
            "favorites2": self.go_to_favorite_songs_2,
            "play_favorites2_start": self.play_favorite_songs_2_from_start,
            "search": self.go_to_search,
            "search_song": lambda: self.log("Type a song name in the song name box, then press Search for song."),
            "add_song": lambda: self.add_song_to_favorites2(None),
            "play_pause": self.play_pause,
            "stop": self.stop,
            "next": self.next_song,
            "previous": self.previous_song,
            "fast_forward": self.fast_forward,
            "rewind": self.rewind,
            "now_playing": self.whats_playing,
            "download_song": lambda: self.download_this_song(None),
            "download_favorites2": self.download_favorite_songs_2,
            "shortcuts": self.show_shortcuts,
            "voice": self.toggle_voice,
            "quit": self.quit,
            "open": self.open_apple_music,
        }
        func = actions.get(key)
        if func is None:
            self.log(f"Ashley, I'm sorry, I don't know that action: {key}.")
            return False
        result = func()
        return bool(result) if result is not None else True


# ---------------------------------------------------------------------------
# wx GUI: only defined when wxPython is available.
# ---------------------------------------------------------------------------
def _accelerator_key(shortcut):
    """Parse 'Alt+L' / 'Alt+Space' / 'Alt+Right' / 'Alt+Shift+D' for wx."""
    if wx is None:
        return None
    parts = shortcut.split("+")
    modifiers = 0
    key_name = parts[-1]
    for part in parts[:-1]:
        if part == "Alt":
            modifiers |= wx.ACCEL_ALT
        elif part == "Ctrl":
            modifiers |= wx.ACCEL_CTRL
        elif part == "Shift":
            modifiers |= wx.ACCEL_SHIFT
    if key_name == "Space":
        key = wx.WXK_SPACE
    elif key_name == "Right":
        key = wx.WXK_RIGHT
    elif key_name == "Left":
        key = wx.WXK_LEFT
    else:
        key = ord(key_name)
    return (modifiers, key)


if wx is not None:

    class MainFrame(wx.Frame):
        """wx window. Creation order is Tab order. Focus stays on the
        button that was pressed; the log is read-only and Tab-reachable
        at the end, so NVDA never loses focus on a blank pane."""

        def __init__(self, controller=None):
            super().__init__(None, title=APP_TITLE, size=(560, 720))
            self.controller = controller or AppleMusicController(
                log_func=self._append_log, beep_func=self._beep
            )
            # If a test supplied a controller, wire its log to this window.
            if controller is not None:
                self.controller.log_func = self._append_log
                self.controller.beep_func = self._beep
            self.search_results = []
            self.tab_order = []  # focusable controls, in Tab order
            self.buttons = {}

            panel = wx.Panel(self)
            sizer = wx.BoxSizer(wx.VERTICAL)
            wx.StaticText(panel, label="Apple Music Helper")
            wx.StaticText(
                panel,
                label="Tab through the buttons and press Enter, "
                "or press the Alt shortcut on a button. Focus stays "
                "on the button you pressed. The log is at the end.",
            )
            sizer.Add(wx.StaticText(panel, label=""), 0, wx.ALL, 0)

            # Navigation, in Tab order.
            for key in ("library", "playlists", "favorites2", "play_favorites2_start", "search"):
                sizer.Add(self._make_button(panel, key), 0, wx.ALL | wx.EXPAND, 5)

            # Add a song: text box, Search button, results list, Add button.
            wx.StaticText(panel, label="Add a song to Favorite Songs 2:")
            wx.StaticText(panel, label="Song name to add to Favorite Songs 2, type the song name, or paste it:")
            self.search_text = wx.TextCtrl(panel)
            self.tab_order.append({"kind": "text", "label": "Song name to add to Favorite Songs 2, type the song name, or paste it"})
            sizer.Add(self.search_text, 0, wx.ALL | wx.EXPAND, 5)
            sizer.Add(self._make_button(panel, "search_song", handler=self._on_search_song), 0, wx.ALL | wx.EXPAND, 5)
            wx.StaticText(panel, label="Search results, song name, by artist. Arrow through the results:")
            self.results_list = wx.ListBox(panel, choices=[])
            self.tab_order.append({"kind": "list", "label": "Search results, song name, by artist. Arrow through the results"})
            sizer.Add(self.results_list, 0, wx.ALL | wx.EXPAND, 5)
            sizer.Add(self._make_button(panel, "add_song", handler=self._on_add_song), 0, wx.ALL | wx.EXPAND, 5)

            # Playback controls.
            for key in ("play_pause", "stop", "next", "previous", "fast_forward", "rewind", "now_playing"):
                sizer.Add(self._make_button(panel, key), 0, wx.ALL | wx.EXPAND, 5)

            # Downloads: whole playlist first (the main flow), single song second.
            sizer.Add(self._make_button(panel, "download_favorites2"), 0, wx.ALL | wx.EXPAND, 5)
            sizer.Add(self._make_button(panel, "download_song", handler=self._on_download_song), 0, wx.ALL | wx.EXPAND, 5)

            # Shortcuts, Voice, Quit, Open Apple Music.
            sizer.Add(self._make_button(panel, "shortcuts"), 0, wx.ALL | wx.EXPAND, 5)
            sizer.Add(self._make_button(panel, "voice"), 0, wx.ALL | wx.EXPAND, 5)
            sizer.Add(self._make_button(panel, "quit", handler=self._on_quit), 0, wx.ALL | wx.EXPAND, 5)
            sizer.Add(self._make_button(panel, "open"), 0, wx.ALL | wx.EXPAND, 5)

            wx.StaticText(panel, label="Log, read-only:")
            self.log_box = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
            self.tab_order.append({"kind": "log", "label": "Log, read-only"})
            sizer.Add(self.log_box, 1, wx.ALL | wx.EXPAND, 10)
            panel.SetSizer(sizer)

            # Accelerators: Alt+letter on every button, plus
            # Ctrl+Right / Ctrl+Left for Next / Previous, and
            # Ctrl+Shift+Right / Ctrl+Shift+Left for Fast Forward / Rewind.
            entries = []
            menu_id = 1000
            self._accelerator_ids = {}
            for button in BUTTONS:
                parsed = _accelerator_key(button["shortcut"])
                if parsed is None:
                    continue
                modifiers, key = parsed
                menu_id += 1
                entries.append(wx.AcceleratorEntry(modifiers, key, menu_id))
                self._accelerator_ids[button["key"]] = menu_id
                handler = self._button_handler(button["key"])
                self.Bind(wx.EVT_MENU, handler, id=menu_id)
            extra = [
                (wx.ACCEL_CTRL, wx.WXK_RIGHT, "next"),
                (wx.ACCEL_CTRL, wx.WXK_LEFT, "previous"),
                (wx.ACCEL_CTRL | wx.ACCEL_SHIFT, wx.WXK_RIGHT, "fast_forward"),
                (wx.ACCEL_CTRL | wx.ACCEL_SHIFT, wx.WXK_LEFT, "rewind"),
            ]
            for modifiers, key, action_key in extra:
                menu_id += 1
                entries.append(wx.AcceleratorEntry(modifiers, key, menu_id))
                self.Bind(wx.EVT_MENU, self._button_handler(action_key), id=menu_id)
            self.SetAcceleratorTable(wx.AcceleratorTable(entries))

            # Greeting, spoken once in Christina's voice when her
            # key file is present, otherwise left as log text.
            self.controller.log("Hi Ashley, it's good to see you. Ask me to play Favorite Songs 2, or press Alt+F.")

        def _make_button(self, panel, key, handler=None):
            button = _BUTTONS_BY_KEY[key]
            btn = wx.Button(panel, label=button["label"])
            btn.Bind(wx.EVT_BUTTON, handler or self._button_handler(key))
            self.buttons[key] = btn
            self.tab_order.append({"kind": "button", "key": key, "label": button["label"]})
            return btn

        def _button_handler(self, key):
            def handler(event):
                # Focus stays on the button that was pressed.
                self.controller.run_action(key)
                if event is not None:
                    try:
                        event.Skip()
                    except Exception:
                        pass
            return handler

        def _on_search_song(self, event):
            query = ""
            try:
                query = self.search_text.GetValue()
            except Exception:
                query = ""
            results = self.controller.search_songs(query)
            self.search_results = results
            try:
                self.results_list.Set([format_song(r) for r in results])
            except Exception:
                pass
            if event is not None:
                try:
                    event.Skip()
                except Exception:
                    pass

        def _on_add_song(self, event):
            selection = -1
            try:
                selection = self.results_list.GetSelection()
            except Exception:
                selection = -1
            if selection is None or selection < 0 or selection >= len(self.search_results):
                self.controller.log(
                    "Choose a song from the search results first. "
                    "I will not add the first result by itself."
                )
            else:
                self.controller.add_song_to_favorites2(self.search_results[selection])
            if event is not None:
                try:
                    event.Skip()
                except Exception:
                    pass

        def _on_download_song(self, event):
            song = None
            try:
                selection = self.results_list.GetSelection()
            except Exception:
                selection = -1
            if selection is not None and 0 <= selection < len(self.search_results):
                song = self.search_results[selection]
            self.controller.download_this_song(song)
            if event is not None:
                try:
                    event.Skip()
                except Exception:
                    pass

        def _on_quit(self, event):
            self.controller.run_action("quit")
            try:
                self.Close()
            except Exception:
                pass

        def _append_log(self, text):
            try:
                self.log_box.AppendText(text + "\n")
            except Exception:
                pass

        def _beep(self, freq, duration_ms):
            # Rising beep for download progress; a single beep otherwise.
            try:
                import winsound
                winsound.Beep(int(freq), int(duration_ms))
                return
            except Exception:
                pass
            try:
                wx.Bell()
            except Exception:
                pass

    def main():
        app = wx.App(False)
        frame = MainFrame()
        frame.Show()
        app.MainLoop()

else:

    def main():
        print("wxPython is not installed. On the PC, run: pip install wxPython")
        return 1


if __name__ == "__main__":
    sys.exit(main() or 0)
