# Apple Music Helper - NVDA add-on, version 1.0.0
# App module for Apple Music for Windows (AppleMusic.exe).
#
# Conversational first: every message speaks to Ashley by name, in
# full sentences, like talking with her - never a code-like label
# such as "Download complete: 609". Every key fact stays in the
# sentence (song name, artist, counts, gigabytes, time left, what
# failed). Progress is only spoken at sensible intervals, and the
# wording varies, so a download does not repeat the same long
# sentence over and over.
#
# Voice: Christina's Fish Audio voice is wired in (she heard the
# sample and said to wire it in). When fish_audio_key.txt is in
# the add-on's appModules folder, she speaks every message once.
# Otherwise NVDA reads it once via ui.message. Never Microsoft
# David, never System.Speech, never the same message twice.
# NVDA+Ctrl+Shift+V switches between Christina and NVDA text only.
#
# Accessibility first:
# - Every script speaks a short result via ui.message, including
#   failures. Nothing fails silently.
# - The add-on does NOT announce focus changes, and does NOT take
#   focus away from where Ashley is working, unless she pressed a
#   jump button (search, playlists, Favorite Songs 2, and so on).
# - All UI-tree walking is defensive: if Apple Music changes a
#   control name, or a control is not found, speak a short message
#   and do nothing else. Never crash NVDA, and never send keystrokes
#   without a focused target in Apple Music.
#
# Shortcuts: see SHORTCUTS_TEXT below, and README.md. The same
# letter means the same job in the wxPython companion app and here,
# wherever NVDA / Apple Music do not already use that key. Known
# clashes are listed in README.md, not hidden.

import appModuleHandler
import api
import ui
from scriptHandler import script

# Christina's Fish Audio voice, wired in after Ashley heard the
# sample (christina-greeting-sample.mp3, about 6 seconds) and said
# to wire it in. Every message is spoken once in Christina's voice
# when fish_audio_key.txt is in the add-on's appModules folder;
# otherwise it is spoken once by NVDA (ui.message). Fallback is
# NVDA text ONLY. Never Microsoft David, never System.Speech,
# never any Windows voice, and never the same message twice.
def _load_voice_module():
    try:
        import voice as _voice_module
        return _voice_module
    except Exception:
        pass
    try:
        import importlib.util
        import os

        path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "voice.py"
        )
        spec = importlib.util.spec_from_file_location(
            "apple_music_helper_voice", path
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    except Exception:
        return None


_voice = _load_voice_module()


# Shared auto-play-next logic (autoplay.py, copied in by build.py).
# If it is missing, the auto-play shortcut says so and nothing else
# in the add-on is affected.
def _load_autoplay_module():
    try:
        import autoplay as _autoplay_module
        return _autoplay_module
    except Exception:
        pass
    try:
        import importlib.util
        import os

        path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "autoplay.py"
        )
        spec = importlib.util.spec_from_file_location(
            "apple_music_helper_autoplay", path
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    except Exception:
        return None


_autoplay = _load_autoplay_module()


def _load_shared(name):
    """Load a shared logic file (copied into appModules by build.py), or None."""
    try:
        import importlib.util
        import os

        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), name + ".py")
        spec = importlib.util.spec_from_file_location("apple_music_helper_" + name, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    except Exception:
        return None


# Share a playlist by text message (sharing.py). If it is missing, the
# share shortcut says so and nothing else in the add-on is affected.
_sharing = _load_shared("sharing")

# Remember where Ashley left off in a playlist (bookmarks.py). If it is
# missing, the bookmark shortcuts say so and nothing else is affected.
_bookmarks = _load_shared("bookmarks")

# After opening a playlist, wait this long for Apple Music to show its songs.
_PAGE_WAIT_MS = 1200
# Stop looking after this many controls, so a huge page cannot stall NVDA.
_MAX_ROWS_TO_SCAN = 4000


def _settings_file(name):
    """A file in NVDA's settings folder, under appleMusicHelper.

    Outside the add-on folder on purpose: add-on updates never erase
    it, and it is never packed into the add-on that gets shared.
    """
    import os

    try:
        import globalVars
        base = globalVars.appArgs.configPath
    except Exception:
        base = os.path.join(os.environ.get("APPDATA", ""), "nvda")
    return os.path.join(base, "appleMusicHelper", name)


def _read_settings():
    """Apple Music Helper settings from settings.json. Missing or bad file means defaults."""
    import json

    try:
        with open(_settings_file("settings.json"), "r", encoding="utf-8") as handle:
            data = json.loads(handle.read())
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _save_setting(key, value):
    """Save one setting. Returns True if saved. Never raises."""
    import json
    import os

    path = _settings_file("settings.json")
    try:
        data = _read_settings()
        data[key] = value
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(data, indent=2, sort_keys=True) + "\n")
        os.replace(tmp, path)
        return True
    except Exception:
        return False


def _play_from_start_on():
    """True (the default) when NVDA+Alt+G plays a playlist from its first song."""
    return _read_settings().get("play_from_start", True) is not False


def _read_bookmarks():
    try:
        with open(_settings_file("bookmarks.json"), "r", encoding="utf-8") as handle:
            return _bookmarks.parse(handle.read())
    except OSError:
        return {}


def _write_bookmarks(data):
    """Save bookmarks. Returns True if saved. Never raises."""
    import os

    path = _settings_file("bookmarks.json")
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as handle:
            handle.write(_bookmarks.dumps(data))
        os.replace(tmp, path)
        return True
    except Exception:
        return False


def _collect_named(root, limit=_MAX_ROWS_TO_SCAN):
    """Every named control under root (not root itself), in page order, up to limit."""
    found = []
    stack = []
    try:
        stack = list(reversed(getattr(root, "children", []) or []))
    except Exception:
        return found
    seen = 0
    while stack and seen < limit:
        obj = stack.pop()
        seen += 1
        try:
            name = getattr(obj, "name", None)
            if isinstance(name, str) and name.strip():
                found.append(obj)
            children = getattr(obj, "children", []) or []
        except Exception:
            continue
        stack.extend(reversed(children))
    return found


def _friends_path():
    """friends.txt in NVDA's settings folder, under appleMusicHelper.

    Outside the add-on folder on purpose: add-on updates never erase
    it, and it is never packed into the add-on that gets shared.
    """
    import os

    try:
        import globalVars
        base = globalVars.appArgs.configPath
    except Exception:
        base = os.path.join(os.environ.get("APPDATA", ""), "nvda")
    return os.path.join(base, "appleMusicHelper", "friends.txt")


def _read_friends():
    """Return (friends, problems) from friends.txt. A missing file means no friends yet."""
    try:
        with open(_friends_path(), "r", encoding="utf-8-sig") as handle:
            text = handle.read()
    except OSError:
        return [], []
    return _sharing.parse_friends(text)


def _open_uri(uri):
    """Open a link with the program Windows uses for it (Phone Link for sms:)."""
    try:
        import os

        os.startfile(uri)
        return True
    except Exception:
        return False


def _get_clipboard():
    try:
        return api.getClipData() or ""
    except Exception:
        return ""


def _set_clipboard(text):
    try:
        return bool(api.copyToClip(text))
    except Exception:
        return False


# Put on the clipboard before Copy Link, so an old link already there
# is never mistaken for the one Apple Music just copied.
_CLIPBOARD_PLACEHOLDER = "Apple Music Helper is copying your playlist link"

try:
    import core as _core
except Exception:
    _core = None

_MAX_DEPTH = 12
_SEEK_SECONDS = 10
_WATCH_INTERVAL_MS = 2000
_SKIP_ANNOUNCE_DELAY_MS = 900

# The playlist every playlist shortcut works on until Ashley chooses
# another one with the Choose a playlist shortcut.
DEFAULT_PLAYLIST = "Favorite Songs 2"

SHORTCUTS_TEXT = (
    "Hi Ashley, here are your shortcuts. "
    "Library, NVDA plus Control plus L. "
    "Playlists, NVDA plus Control plus P. "
    "Choose a playlist from a list, NVDA plus Alt plus P. "
    "Go to your current playlist, Favorite Songs 2 until you choose another, NVDA plus Control plus F. "
    "Play your current playlist, from the start or from where you left off, NVDA plus Alt plus G. "
    "Turn Play from the start on or off, NVDA plus Alt plus Shift plus G. "
    "Search, NVDA plus Control plus S. "
    "List playlists, NVDA plus Control plus Shift plus L. "
    "What is playing, NVDA plus Control plus W. "
    "Play or Pause, NVDA plus Control plus Space. "
    "Stop, NVDA plus Control plus T. "
    "Next song, NVDA plus Control plus Down Arrow. "
    "Skip this song and hear the next one, NVDA plus Control plus K. "
    "Turn auto play next song on or off, NVDA plus Control plus Shift plus N. "
    "Previous song, NVDA plus Control plus Up Arrow. "
    "Fast forward 10 seconds, NVDA plus Control plus Right Arrow. "
    "Rewind 10 seconds, NVDA plus Control plus Left Arrow. "
    "Add this song to your current playlist, NVDA plus Control plus A. "
    "Download this song, NVDA plus Control plus D. "
    "Download your current playlist, NVDA plus Control plus Shift plus D. "
    "Hear these shortcuts, NVDA plus Control plus H. "
    "Open the Apple Music Helper menu, NVDA plus Alt plus A. "
    "Share your current playlist with a friend by text, NVDA plus Control plus Shift plus E. "
    "Bookmark the song you are on, NVDA plus Control plus Shift plus B. "
    "Go back to your bookmark and keep listening, NVDA plus Alt plus B. "
    "Voice, switch between Christina and NVDA text, NVDA plus Control plus Shift plus V. "
    "Sync Library help, NVDA plus Control plus Shift plus H."
)

DOWNLOAD_NOTE = (
    "Just so you know, downloads stay inside Apple Music for offline "
    "listening, they are not MP3 files you can copy elsewhere."
)


def _find_by_name(obj, wanted, depth=0):
    """First object whose name contains `wanted`, case-insensitive, partial."""
    if obj is None or depth > _MAX_DEPTH:
        return None
    try:
        name = getattr(obj, "name", None)
    except Exception:
        return None
    if isinstance(name, str) and wanted.lower() in name.lower():
        return obj
    try:
        children = getattr(obj, "children", []) or []
    except Exception:
        return None
    for child in children:
        try:
            found = _find_by_name(child, wanted, depth + 1)
        except Exception:
            continue
        if found is not None:
            return found
    return None


def _find_where(obj, predicate, depth=0):
    """First object for which predicate(name) is true. Defensive, like _find_by_name."""
    if obj is None or depth > _MAX_DEPTH:
        return None
    try:
        name = getattr(obj, "name", None)
        if isinstance(name, str) and predicate(name):
            return obj
        children = getattr(obj, "children", []) or []
    except Exception:
        return None
    for child in children:
        try:
            found = _find_where(child, predicate, depth + 1)
        except Exception:
            continue
        if found is not None:
            return found
    return None


def _find_playlist(root, playlist):
    """Find a playlist by name, preferring an exact match.

    "Favorite Songs" is also a partial match for "Favorite Songs 2",
    so look for the exact name first and only then fall back to a
    partial match.
    """
    wanted = playlist.strip().lower()
    exact = _find_where(root, lambda n: n.strip().lower() == wanted)
    if exact is not None:
        return exact
    return _find_by_name(root, playlist)


# The Apple Music Helper menu (NVDA+Alt+A). Each item says
# what it does and its own shortcut, and runs the same script as the
# shortcut. {playlist} becomes the current playlist's name, and
# {auto} becomes "on" or "off".
MENU_ITEMS = [
    # Ashley's everyday commands come first, each with one letter.
    ("What is playing", "NVDA+Control+W", "announceNowPlaying"),
    ("Play or Pause", "NVDA+Control+Space", "playPause"),
    ("Next song", "NVDA+Control+Down Arrow", "nextSong"),
    ("Skip this song and hear the next one", "NVDA+Control+K", "skipSong"),
    ("Fast forward 10 seconds", "NVDA+Control+Right Arrow", "fastForward"),
    ("Rewind 10 seconds", "NVDA+Control+Left Arrow", "rewind"),
    ("Bookmark the song I'm on in {playlist}", "NVDA+Control+Shift+B", "saveBookmark"),
    ("Download this song", "NVDA+Control+D", "downloadFocusedSong"),
    ("Add this song to {playlist}", "NVDA+Control+A", "addFocusedSongToFavoriteSongs2"),
    ("Voice: switch between Christina and NVDA text", "NVDA+Control+Shift+V", "toggleVoice"),
    # Everything else: arrow to it and press Enter.
    ("Choose a playlist from a list", "NVDA+Alt+P", "choosePlaylist"),
    ("Go to {playlist}", "NVDA+Control+F", "goToFavoriteSongs2"),
    ("Play {playlist} {play_mode}", "NVDA+Alt+G", "playFavoriteSongs2FromStart"),
    ("Play from the start of the playlist, now {start_toggle}", "NVDA+Alt+Shift+G", "togglePlayFromStart"),
    ("Go back to my bookmark in {playlist}", "NVDA+Alt+B", "resumeBookmark"),
    ("Say my playlists", "NVDA+Control+Shift+L", "listPlaylists"),
    ("Go to Playlists in the sidebar", "NVDA+Control+P", "jumpToPlaylists"),
    ("Go to Search", "NVDA+Control+S", "jumpToSearch"),
    ("Stop", "NVDA+Control+T", "stop"),
    ("Auto play next song, now {auto}", "NVDA+Control+Shift+N", "toggleAutoPlay"),
    ("Previous song", "NVDA+Control+Up Arrow", "previousSong"),
    ("Download {playlist}", "NVDA+Control+Shift+D", "downloadFavoriteSongs2"),
    ("Share {playlist} with a friend by text", "NVDA+Control+Shift+E", "sharePlaylist"),
    ("Sync Library help", "NVDA+Control+Shift+H", "syncLibraryHint"),
    ("Hear all shortcuts", "NVDA+Control+H", "showShortcuts"),
]

# One-letter menu keys, chosen by Ashley: press NVDA+Alt+A, then the
# letter, and the command runs. Each lettered item is read as
# "N: Next song", so the menu itself teaches the letters.
MENU_LETTERS = {
    "announceNowPlaying": "W",
    "playPause": "P",
    "nextSong": "N",
    "skipSong": "S",
    "fastForward": "F",
    "rewind": "R",
    "saveBookmark": "B",
    "downloadFocusedSong": "D",
    "addFocusedSongToFavoriteSongs2": "A",
    "toggleVoice": "V",
}

# Wait this long after the menu closes before running the command,
# so Apple Music is back in front and its focused song is focused again.
_MENU_RUN_DELAY_MS = 300


def _show_menu(title, labels, on_choice):
    """Pop up an NVDA-accessible menu. Calls on_choice(index) if Ashley picks an item.

    Returns True if the menu was shown. Never raises. Escape closes it
    and nothing runs.
    """
    try:
        import gui
        import wx
    except Exception:
        return False

    def show():
        try:
            menu = wx.Menu()
            ids = []
            for label in labels:
                item = menu.Append(wx.ID_ANY, label)
                ids.append(item.GetId())
            gui.mainFrame.prePopup()
            try:
                chosen = gui.mainFrame.GetPopupMenuSelectionFromUser(menu)
            finally:
                gui.mainFrame.postPopup()
                menu.Destroy()
            if chosen in ids:
                on_choice(ids.index(chosen))
        except Exception:
            _speak("Ashley, I'm sorry, I couldn't open the Apple Music Helper menu.")

    try:
        wx.CallAfter(show)
        return True
    except Exception:
        return False


def _choose_from_list(title, names, on_choice):
    """Show an NVDA-accessible list (a real list box with OK and Cancel).

    Calls on_choice(name) if Ashley picks one. Returns True if the
    list was shown. Never raises.
    """
    try:
        import gui
        import wx
    except Exception:
        return False

    def show():
        try:
            gui.mainFrame.prePopup()
            dialog = wx.SingleChoiceDialog(gui.mainFrame, title, title, names)
            try:
                dialog.SetSelection(0)
                if dialog.ShowModal() == wx.ID_OK:
                    on_choice(dialog.GetStringSelection())
            finally:
                dialog.Destroy()
                gui.mainFrame.postPopup()
        except Exception:
            _speak("Ashley, I'm sorry, I couldn't show the playlist list.")

    try:
        wx.CallAfter(show)
        return True
    except Exception:
        return False


def _speak(text):
    """Speak text exactly once, without ever making NVDA wait.

    Christina's Fish Audio voice runs on a background thread, one
    message at a time. Fetching her audio from the internet and playing
    it took up to 19 seconds on NVDA's main thread before, and NVDA
    could not speak or take keys for that long. Now NVDA keeps working
    while she talks.

    NVDA reads the message itself, once, when Christina is off or has
    no key file, when two messages are already waiting for her, or
    when Fish Audio does not answer within _VOICE_TIMEOUT_SECONDS or
    her audio cannot play. Never both, never Microsoft David.
    """
    if not _christina_ready():
        _nvda_says(text)
        return
    with _voice_lock:
        global _voice_worker
        if _voice_jobs.qsize() >= _VOICE_MAX_WAITING:
            busy = True
        else:
            busy = False
            _voice_jobs.put(text)
            if _voice_worker is None:
                _voice_worker = _start_in_background(_voice_loop)
    if busy:
        _nvda_says(text)


import queue as _queue
import threading as _threading

# Give up on Fish Audio after this long and let NVDA read the message.
_VOICE_TIMEOUT_SECONDS = 6
# If this many messages are already waiting for Christina, NVDA reads
# the new one right away, so she never falls behind what is happening.
_VOICE_MAX_WAITING = 2
# The voice thread stops after this long with nothing to say.
_VOICE_IDLE_SECONDS = 30

_voice_jobs = _queue.Queue()
_voice_lock = _threading.Lock()
_voice_worker = None


def _christina_ready():
    """True when Christina is chosen and her key file is there."""
    try:
        return (
            _voice is not None
            and _voice.get_selected_voice_name() != "none"
            and bool(_voice.key_file_present())
        )
    except Exception:
        return False


def _nvda_says(text):
    """NVDA reads text once. Safe to call from any thread."""
    if _threading.current_thread() is not _threading.main_thread():
        try:
            import queueHandler
            queueHandler.queueFunction(queueHandler.eventQueue, ui.message, text)
            return
        except Exception:
            pass
    try:
        ui.message(text)
    except Exception:
        pass


def _start_in_background(func):
    thread = _threading.Thread(target=func, name="AppleMusicHelperVoice", daemon=True)
    thread.start()
    return thread


def _voice_job(text):
    """Speak one message in Christina's voice, or have NVDA read it. Runs on the voice thread."""
    heard = False
    if _christina_ready():
        try:
            heard = bool(_voice.speak_with_fish_audio(
                text,
                request_func=lambda key, t, ref: _voice._post_tts(
                    key, t, ref, timeout=_VOICE_TIMEOUT_SECONDS
                ),
            ))
        except Exception:
            heard = False
    if not heard:
        _nvda_says(text)


def _voice_loop():
    global _voice_worker
    while True:
        try:
            text = _voice_jobs.get(timeout=_VOICE_IDLE_SECONDS)
        except _queue.Empty:
            with _voice_lock:
                if _voice_jobs.empty():
                    _voice_worker = None
                    return
            continue
        _voice_job(text)


def _drain_voice_jobs():
    """Speak every waiting message now, on this thread. For tests."""
    while True:
        try:
            text = _voice_jobs.get_nowait()
        except _queue.Empty:
            return
        _voice_job(text)


def _activate(obj):
    """Focus an object and try its default action. Return True on success."""
    if obj is None:
        return False
    try:
        obj.setFocus()
    except Exception:
        pass
    try:
        obj.doAction()
        return True
    except Exception:
        return False


def _press_key(name):
    """Send one named key to the focused app via NVDA. Return True if sent."""
    try:
        from keyboardHandler import KeyboardInputGesture
        KeyboardInputGesture.fromName(name).send()
        return True
    except Exception:
        return False


def _beep(fraction):
    """A short beep that rises with progress, for downloads."""
    try:
        from tones import beep
        if fraction is None:
            freq = 600
        else:
            freq = 400 + int(600 * max(0.0, min(1.0, float(fraction))))
        beep(freq, 150)
        return True
    except Exception:
        return False


def _open_context_menu(obj):
    if obj is None:
        return False
    try:
        obj.setFocus()
    except Exception:
        pass
    return _press_key("applications")


# How long to wait for an Apple Music menu or submenu to open after a
# key press, before looking inside it.
_MENU_WAIT_MS = 500


def _open_menu(focused):
    """The menu that holds the focused menu item, or None.

    When a menu opens, focus moves to its first item, so the menu is
    the focused item's parent.
    """
    if focused is None:
        return None
    try:
        return getattr(focused, "parent", None)
    except Exception:
        return None


def _find_in_menu(menu, predicate):
    """Find an item inside one menu only, never the whole window. Two levels deep."""
    if menu is None:
        return None
    try:
        children = getattr(menu, "children", []) or []
    except Exception:
        return None
    for child in children:
        try:
            name = getattr(child, "name", None)
            if isinstance(name, str) and predicate(name):
                return child
        except Exception:
            continue
    for child in children:
        try:
            for grandchild in getattr(child, "children", []) or []:
                name = getattr(grandchild, "name", None)
                if isinstance(name, str) and predicate(name):
                    return grandchild
        except Exception:
            continue
    return None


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


def _format_song(text):
    song, artist = _split_song_name(text)
    if song and artist:
        return song + " by " + artist
    return song or text or ""


def _fix_label(obj):
    """Give an unlabeled / badly-named control a clear name, safely.

    Only renames controls NVDA would read as just "button" or "pane",
    or with no name at all, and only when the parent control gives a
    usable name. Returns the new name, or None if nothing was changed.
    Never raises.
    """
    try:
        name = getattr(obj, "name", None)
        if name not in (None, "", "button", "Button", "pane", "Pane"):
            return None
        parent = getattr(obj, "parent", None)
        parent_name = getattr(parent, "name", "") if parent is not None else ""
        if isinstance(parent_name, str) and parent_name.strip():
            new_name = parent_name.strip() + " button"
        else:
            new_name = "Apple Music button"
        obj.name = new_name
        return new_name
    except Exception:
        return None


class AppModule(appModuleHandler.AppModule):

    def __init__(self, *args, **kwargs):
        self._download_fav2_armed = False
        self._greeted = False
        # The playlist the "current playlist" shortcuts work on.
        self._playlist = DEFAULT_PLAYLIST
        self._auto = _autoplay.AutoAdvance() if _autoplay is not None else None
        self._watch_timer = None
        # Cached player controls, so the watcher does not walk the whole
        # Apple Music window every couple of seconds.
        self._cached_transport = None
        self._cached_remaining = None
        try:
            super().__init__(*args, **kwargs)
        except Exception:
            pass

    def terminate(self):
        self._stop_watching()
        try:
            super().terminate()
        except Exception:
            pass

    def _foreground(self):
        try:
            return api.getForegroundObject()
        except Exception:
            return None

    def _search_root(self):
        return self._foreground()

    def _focused(self):
        try:
            return api.getFocusObject()
        except Exception:
            return None

    # -- greeting, once, when Apple Music is opened / focused ------------
    def event_appModule_gainFocus(self):
        if self._greeted:
            return
        self._greeted = True
        _speak(
            "Hi Ashley, it's good to see you. Apple Music Helper is ready. "
            "Ask me to play Favorite Songs 2, or press NVDA plus Control plus H "
            "to hear your shortcuts."
        )

    # -- overlay: fix unlabeled controls as NVDA meets them -------------
    def event_NVDAObject_init(self, obj):
        # Only rename, never announce, never move focus.
        try:
            _fix_label(obj)
        except Exception:
            pass

    # -- playlists, player state, auto play ------------------------------
    def _playlist_names(self, root):
        """Names in the Playlists sidebar, current playlist first."""
        sidebar = _find_by_name(root, "playlists")
        start = sidebar if sidebar is not None else root
        names = []
        try:
            children = getattr(start, "children", []) or []
        except Exception:
            children = []
        for child in children:
            try:
                name = getattr(child, "name", None)
            except Exception:
                continue
            if isinstance(name, str) and name.strip() and name.strip().lower() != "playlists":
                if name.strip() not in names:
                    names.append(name.strip())
        names.sort(key=lambda n: 0 if n.lower() == self._playlist.lower() else 1)
        return names

    def _read_play_state(self, root):
        """Return (playing, remaining_seconds). Either may be None if not shown.

        playing is True when Apple Music's transport button is named
        Pause, False when it is named Play. Remaining seconds come from
        the "-m:ss" time-left text. Controls found once are remembered
        and only re-read, so a quiet poll does not walk the whole window.
        """
        parse = _autoplay.parse_remaining_seconds if _autoplay is not None else (lambda t: None)

        def transport_state(obj):
            name = (getattr(obj, "name", "") or "").strip().lower()
            if name == "pause":
                return True
            if name == "play":
                return False
            return None

        playing = None
        if self._cached_transport is not None:
            try:
                playing = transport_state(self._cached_transport)
            except Exception:
                playing = None
        if playing is None:
            found = _find_where(root, lambda n: n.strip().lower() in ("pause", "play"))
            self._cached_transport = found
            if found is not None:
                try:
                    playing = transport_state(found)
                except Exception:
                    playing = None

        remaining = None
        if self._cached_remaining is not None:
            try:
                remaining = parse(getattr(self._cached_remaining, "name", None))
            except Exception:
                remaining = None
        if remaining is None:
            found = _find_where(root, lambda n: parse(n) is not None)
            self._cached_remaining = found
            if found is not None:
                try:
                    remaining = parse(getattr(found, "name", None))
                except Exception:
                    remaining = None
        return playing, remaining

    def _current_title(self, root):
        try:
            title = getattr(root, "name", "") or ""
        except Exception:
            title = ""
        if title and "apple music" not in title.lower():
            return title.strip()
        for label in ("now playing", "now playing bar", "playback"):
            found = _find_by_name(root, label)
            if found is not None:
                name = getattr(found, "name", "") or ""
                if name.strip():
                    return name.strip()
        return ""

    def _press_next_quietly(self):
        """Press Next without speaking. Used by skip and the watcher."""
        root = self._search_root()
        found = _find_where(root, lambda n: n.strip().lower() == "next")
        if found is not None and _activate(found):
            return True
        return _press_key("mediaNextTrack")

    def _start_watching(self):
        if self._auto is None or _core is None:
            return False
        self._auto.enable()
        self._schedule_watch()
        return True

    def _stop_watching(self):
        if self._auto is not None:
            self._auto.disable()
        timer = self._watch_timer
        self._watch_timer = None
        if timer is not None:
            try:
                timer.Stop()
            except Exception:
                pass

    def _schedule_watch(self):
        if self._auto is None or not self._auto.enabled or _core is None:
            return
        try:
            self._watch_timer = _core.callLater(_WATCH_INTERVAL_MS, self._watch_tick)
        except Exception:
            self._watch_timer = None

    def _watch_tick(self):
        """One look at Apple Music for the auto play watcher. Never raises."""
        self._watch_timer = None
        try:
            if self._auto is None or not self._auto.enabled:
                return
            root = self._search_root()
            playing, remaining = self._read_play_state(root)
            title = self._current_title(root)
            for action in self._auto.update(title, playing, remaining):
                if action[0] == "announce":
                    _speak("Ashley, now playing " + _format_song(action[1]) + ".")
                elif action[0] == "next":
                    self._press_next_quietly()
                elif action[0] == "warn_unreadable":
                    _speak(
                        "Ashley, I can't see how much time is left in the song, so I "
                        "can't tell when a song ends from when you pause it. "
                        "I won't press next by myself. Apple Music still moves on "
                        "to the next song in a playlist on its own."
                    )
        except Exception:
            pass
        finally:
            self._schedule_watch()

    # -- helpers ---------------------------------------------------------
    def _read_position(self, slider):
        try:
            value = getattr(slider, "value", None)
        except Exception:
            value = None
        if isinstance(value, str) and value.strip():
            return value.strip()
        if isinstance(value, (int, float)):
            return str(value)
        try:
            name = getattr(slider, "name", "") or ""
        except Exception:
            name = ""
        return name.strip()

    def _seek(self, delta_seconds, direction):
        """Fast forward / rewind by _SEEK_SECONDS, speaking the new position if readable."""
        try:
            root = self._search_root()
            slider = None
            for label in ("seek", "slider", "progress", "scrub"):
                slider = _find_by_name(root, label)
                if slider is not None:
                    break
            key = "right" if delta_seconds > 0 else "left"
            if slider is not None:
                try:
                    slider.setFocus()
                except Exception:
                    pass
            # Apple Music moves a few seconds per arrow press, so two
            # presses are the best-effort step for 10 seconds. This is
            # documented in the README; the exact step may vary.
            _press_key(key)
            _press_key(key)
            position = self._read_position(slider) if slider is not None else ""
            verb = "fast forwarding" if delta_seconds > 0 else "rewinding"
            if position:
                _speak(f"Okay Ashley, {verb} 10 seconds for you. Now at {position}.")
            else:
                _speak(
                    f"Okay Ashley, I did {verb} 10 seconds for you, "
                    "but I couldn't read the new position."
                )
        except Exception:
            verb = "fast forward" if delta_seconds > 0 else "rewind"
            _speak(f"Ashley, I'm sorry, I couldn't {verb} that for you.")

    def _transport(self, button_name, media_key, spoken):
        """Try a named transport button, then the standard media key."""
        try:
            root = self._search_root()
            found = _find_by_name(root, button_name)
            if found is not None and _activate(found):
                _speak(spoken)
                return True
            if _press_key(media_key):
                _speak(spoken)
                return True
            _speak("Ashley, I'm sorry, I couldn't do that one for you. Try it in Apple Music.")
            return False
        except Exception:
            _speak("Ashley, I'm sorry, I couldn't do that one for you.")
            return False

    def _focused_song_name(self):
        focused = self._focused()
        if focused is not None:
            name = getattr(focused, "name", "") or ""
            if isinstance(name, str) and name.strip():
                return name.strip()
        root = self._search_root()
        title = getattr(root, "name", "") or "" if root is not None else ""
        if isinstance(title, str) and title.strip() and "apple music" not in title.lower():
            return title.strip()
        return ""

    # -- navigation ------------------------------------------------------
    @script(
        description="Announce the song that is now playing, with its artist if shown.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+w",
    )
    def script_announceNowPlaying(self, gesture):
        try:
            root = self._search_root()
            title = ""
            try:
                title = getattr(root, "name", "") or ""
            except Exception:
                title = ""
            if title and "apple music" not in title.lower():
                _speak("Ashley, you're listening to " + title + " right now.")
                return
            for label in ("now playing", "now playing bar", "playback"):
                found = _find_by_name(root, label)
                if found is not None:
                    name = getattr(found, "name", "") or label
                    _speak("Ashley, you're listening to " + name + " right now.")
                    return
            if title:
                _speak("Ashley, you're listening to " + title + " right now.")
            else:
                _speak("Ashley, I couldn't find what is playing right now.")
        except Exception:
            _speak("Ashley, I couldn't find what is playing right now.")

    @script(
        description="Jump to the search box in Apple Music.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+s",
    )
    def script_jumpToSearch(self, gesture):
        try:
            root = self._search_root()
            for label in ("search", "search music", "search apple music"):
                found = _find_by_name(root, label)
                if found is not None:
                    try:
                        found.setFocus()
                        _speak("Okay Ashley, you're in the search box now, go ahead and type what you're looking for.")
                        return
                    except Exception:
                        continue
            _speak("Ashley, I'm sorry, I couldn't find the search box.")
        except Exception:
            _speak("Ashley, I'm sorry, I couldn't find the search box.")

    @script(
        description="Jump to Playlists in the sidebar.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+p",
    )
    def script_jumpToPlaylists(self, gesture):
        try:
            root = self._search_root()
            found = _find_by_name(root, "playlists")
            if found is not None:
                try:
                    found.setFocus()
                    _speak("Got it, Ashley, you're in Playlists now.")
                    return
                except Exception:
                    pass
            _speak("Ashley, I'm sorry, I couldn't find Playlists in the sidebar.")
        except Exception:
            _speak("Ashley, I'm sorry, I couldn't find Playlists in the sidebar.")

    @script(
        description="List the playlists found in the sidebar, saying your current playlist first.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+shift+l",
    )
    def script_listPlaylists(self, gesture):
        try:
            names = self._playlist_names(self._search_root())
            if not names:
                _speak("Ashley, I couldn't find any playlists. Can you check that Sync Library is turned on?")
                return
            _speak("Ashley, here are your playlists: " + ", ".join(names) + ".")
        except Exception:
            _speak("Ashley, I'm sorry, I couldn't list your playlists.")

    @script(
        description="Choose a playlist from a list. It becomes your current playlist and opens.",
        category="Apple Music Helper",
        gesture="kb:NVDA+alt+p",
    )
    def script_choosePlaylist(self, gesture):
        try:
            names = self._playlist_names(self._search_root())
            if not names:
                _speak("Ashley, I couldn't find any playlists. Can you check that Sync Library is turned on?")
                return
            shown = _choose_from_list("Choose a playlist", names, self._playlist_chosen)
            if not shown:
                _speak("Ashley, I'm sorry, I couldn't show the list of playlists.")
        except Exception:
            _speak("Ashley, I'm sorry, I couldn't show the list of playlists.")

    def _playlist_chosen(self, name):
        """Called when Ashley picks a playlist from the list."""
        if not isinstance(name, str) or not name.strip():
            return
        self._playlist = name.strip()
        self.script_goToFavoriteSongs2(None)

    @script(
        description="Go to your current playlist. It is Favorite Songs 2 until you choose another.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+f",
    )
    def script_goToFavoriteSongs2(self, gesture):
        playlist = self._playlist
        try:
            root = self._search_root()
            found = _find_playlist(root, playlist)
            if found is None:
                _speak(f"Ashley, I'm sorry, I couldn't find {playlist}. Can you check that Sync Library is turned on?")
                return
            if _activate(found):
                _speak(f"Got it, Ashley, opening {playlist} for you.")
            else:
                try:
                    found.setFocus()
                    _speak(f"Got it, Ashley, opening {playlist} for you.")
                except Exception:
                    _speak(f"Ashley, I found {playlist}, but I couldn't open it for you.")
        except Exception:
            _speak(f"Ashley, I'm sorry, I couldn't find {playlist}.")

    @script(
        description="Play your current playlist: from the start, or from where you left off if Play from the start is off.",
        category="Apple Music Helper",
        gesture="kb:NVDA+alt+g",
    )
    def script_playFavoriteSongs2FromStart(self, gesture):
        playlist = self._playlist
        try:
            if not _play_from_start_on():
                entry = None
                if _bookmarks is not None:
                    entry = _bookmarks.recall(_read_bookmarks(), playlist)
                if entry is not None:
                    self.script_resumeBookmark(None)
                    return
                _speak(
                    f"Ashley, you haven't bookmarked a song in {playlist} yet, "
                    "so I'll start it from the beginning."
                )
            self._play_playlist_from_start(playlist)
        except Exception:
            _speak(f"Ashley, I'm sorry, I couldn't play {playlist}.")

    def _play_playlist_from_start(self, playlist):
        try:
            root = self._search_root()
            found = _find_playlist(root, playlist)
            if found is None:
                _speak(f"Ashley, I'm sorry, I couldn't find {playlist}. Can you check that Sync Library is turned on?")
                return
            _activate(found)
            root = self._search_root()
            # Exact "Play" (or "Play <something>"), not a partial match:
            # "play" is also inside "Playlists" and "Now Playing".
            play = _find_where(
                root,
                lambda n: n.strip().lower() == "play" or n.strip().lower().startswith("play "),
            )
            if play is not None and _activate(play):
                _speak(f"Got it, playing {playlist} from the beginning for you, Ashley.")
                return
            _speak(
                f"Ashley, I opened {playlist}, but I couldn't find its Play button. "
                "Press Enter on the first song to play from the beginning."
            )
        except Exception:
            _speak(f"Ashley, I'm sorry, I couldn't play {playlist} from the beginning.")

    @script(
        description="Turn Play from the start on or off. When off, playing a playlist picks up where you left off.",
        category="Apple Music Helper",
        gesture="kb:NVDA+alt+shift+g",
    )
    def script_togglePlayFromStart(self, gesture):
        try:
            turn_on = not _play_from_start_on()
            if not _save_setting("play_from_start", turn_on):
                _speak("Ashley, I'm sorry, I couldn't change that setting just now.")
                return
            if turn_on:
                _speak(
                    "Okay Ashley, Play from the start is on. NVDA plus Alt plus G "
                    "plays your playlist from the first song."
                )
            else:
                _speak(
                    "Okay Ashley, Play from the start is off. NVDA plus Alt plus G "
                    "picks up where you left off, at your bookmark."
                )
        except Exception:
            _speak("Ashley, I'm sorry, I couldn't change that setting just now.")

    @script(
        description="Play or pause. Plays the focused song, or toggles playback.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+space",
    )
    def script_playPause(self, gesture):
        try:
            self._note_pause_if_playing()
            focused = self._focused()
            if focused is not None:
                name = getattr(focused, "name", "") or ""
                if isinstance(name, str) and name.strip():
                    if _activate(focused):
                        _speak("Okay Ashley, playing that for you.")
                        return
            self._transport("pause", "mediaPlayPause", "Okay Ashley, playing or pausing that for you.")
        except Exception:
            _speak("Ashley, I'm sorry, I couldn't play or pause that for you.")

    def _note_pause_if_playing(self):
        """If music is playing now, this press is Ashley pausing it on purpose."""
        if self._auto is None or not self._auto.enabled:
            return
        try:
            playing, _remaining = self._read_play_state(self._search_root())
        except Exception:
            return
        if playing is True:
            self._auto.note_user_stop()

    @script(
        description="Stop playback.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+t",
    )
    def script_stop(self, gesture):
        if self._auto is not None:
            self._auto.note_user_stop()
        self._transport("stop", "mediaStop", "Okay Ashley, I've stopped that for you.")

    @script(
        description="Next song.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+down",
    )
    def script_nextSong(self, gesture):
        self._transport("next", "mediaNextTrack", "Okay Ashley, here's the next song.")

    @script(
        description="Skip the song that is playing and hear what comes next.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+k",
    )
    def script_skipSong(self, gesture):
        try:
            if not self._press_next_quietly():
                _speak("Ashley, I'm sorry, I couldn't skip that song. Try it in Apple Music.")
                return
            # Skipping is Ashley's choice, not a song ending. The flag
            # clears itself the next time music is seen playing.
            if self._auto is not None:
                self._auto.note_user_stop()
            if self._auto is not None and self._auto.enabled:
                # The auto play watcher says what comes next, so say
                # only that the skip happened and do not repeat it.
                _speak("Okay Ashley, skipping that one.")
                return
            _speak("Okay Ashley, skipping that one.")
            if _core is not None:
                _core.callLater(_SKIP_ANNOUNCE_DELAY_MS, self._announce_after_skip)
        except Exception:
            _speak("Ashley, I'm sorry, I couldn't skip that song.")

    def _announce_after_skip(self):
        try:
            title = self._current_title(self._search_root())
            if title:
                _speak("Ashley, now playing " + _format_song(title) + ".")
        except Exception:
            pass

    @script(
        description="Turn auto play next song on or off. When on, it announces each new song and presses next if a song ends and playback stops.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+shift+n",
    )
    def script_toggleAutoPlay(self, gesture):
        try:
            if self._auto is None:
                _speak("Ashley, I'm sorry, auto play isn't available in this add-on right now.")
                return
            if self._auto.enabled:
                self._stop_watching()
                _speak("Okay Ashley, auto play next song is off.")
                return
            if self._start_watching():
                _speak(
                    "Okay Ashley, auto play next song is on. I'll tell you each new song, "
                    "and if a song ends and the music stops, I'll play the next one. "
                    "Press Control plus K to skip a song you don't like."
                )
            else:
                _speak("Ashley, I'm sorry, I couldn't turn auto play on.")
        except Exception:
            _speak("Ashley, I'm sorry, I couldn't turn auto play on.")

    @script(
        description="Previous song.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+up",
    )
    def script_previousSong(self, gesture):
        self._transport("previous", "mediaPrevTrack", "Okay Ashley, going back to the previous song.")

    @script(
        description="Fast forward 10 seconds.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+right",
    )
    def script_fastForward(self, gesture):
        self._seek(_SEEK_SECONDS, "Fast forward")

    @script(
        description="Rewind 10 seconds.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+left",
    )
    def script_rewind(self, gesture):
        self._seek(-_SEEK_SECONDS, "Rewind")

    @script(
        description="Add the focused or playing song to your current playlist.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+a",
    )
    def script_addFocusedSongToFavoriteSongs2(self, gesture):
        """Add the focused song to the current playlist, one menu at a time.

        Apple Music opens its menus a moment after a key press, so each
        step waits before looking. Each step searches only inside the
        menu that just opened, never the whole window: the sidebar has
        a playlist with the same name, and activating that one opens the
        playlist instead of adding the song.
        """
        playlist = self._playlist
        try:
            song = self._focused_song_name()
            if not song:
                _speak("Ashley, I don't see a song focused right now. Move to a song first, then try again.")
                return
            pretty = _format_song(song)
            focused = self._focused()
            if focused is None or not _open_context_menu(focused):
                _speak(
                    f"Ashley, I'm sorry, I couldn't add {pretty} to {playlist}. "
                    "Press the Applications key on the song, choose Add to Playlist, "
                    f"then {playlist}."
                )
                return
            self._later(_MENU_WAIT_MS, lambda: self._add_step_menu(playlist, pretty))
        except Exception:
            _speak(f"Ashley, I'm sorry, I couldn't add this song to {playlist}.")

    def _later(self, ms, func):
        """Run func after ms milliseconds, or right away if NVDA's timer is missing."""
        if _core is not None:
            try:
                _core.callLater(ms, func)
                return
            except Exception:
                pass
        func()

    def _add_step_menu(self, playlist, pretty):
        """Step 2: the song's menu is open. Choose Add to Playlist."""
        try:
            menu = _open_menu(self._focused())
            add = _find_in_menu(
                menu,
                lambda n: n.strip().lower() == "add to playlist"
                or n.strip().lower().startswith("add to playlist"),
            )
            if add is None:
                _speak(
                    "Ashley, the song's menu is open, but I couldn't find Add to Playlist in it. "
                    f"Arrow to Add to Playlist, then choose {playlist} to add {pretty}."
                )
                return
            if not _activate(add):
                # A submenu item that has no default action opens with Right Arrow.
                try:
                    add.setFocus()
                except Exception:
                    pass
                _press_key("rightArrow")
            self._later(_MENU_WAIT_MS, lambda: self._add_step_playlist(playlist, pretty, add))
        except Exception:
            _speak(f"Ashley, I'm sorry, I couldn't add {pretty} to {playlist}.")

    def _add_step_playlist(self, playlist, pretty, add_item):
        """Step 3: the list of playlists is open. Choose the current playlist."""
        try:
            wanted = playlist.strip().lower()
            target = None
            # The playlist list may be the item's own children, or the
            # menu that now has focus. Never the sidebar.
            for place in (add_item, _open_menu(self._focused())):
                if place is None:
                    continue
                target = _find_in_menu(place, lambda n: n.strip().lower() == wanted)
                if target is not None:
                    break
            if target is not None and _activate(target):
                _speak(f"Got it, Ashley, I've added {pretty} to {playlist} for you.")
                return
            _speak(
                "Ashley, the Add to Playlist list is open, but I couldn't find "
                f"{playlist} in it. Arrow to {playlist} and press Enter to add {pretty}."
            )
        except Exception:
            _speak(f"Ashley, I'm sorry, I couldn't add {pretty} to {playlist}.")

    @script(
        description="Download the focused or playing song for offline listening in Apple Music.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+d",
    )
    def script_downloadFocusedSong(self, gesture):
        try:
            song = self._focused_song_name()
            if not song:
                _speak("Ashley, I don't see a song focused right now. Move to a song first, then try again.")
                return
            pretty = _format_song(song)
            _speak(f"Okay Ashley, I'm downloading {pretty} for you. {DOWNLOAD_NOTE}")
            _beep(None)
            root = self._search_root()
            download = _find_by_name(root, "download")
            if download is not None and _activate(download):
                _speak(f"Ashley, all done, I've finished downloading {pretty} for you.")
                return
            focused = self._focused()
            if focused is not None and _open_context_menu(focused):
                root = self._search_root()
                download = _find_by_name(root, "download")
                if download is not None and _activate(download):
                    _speak(f"Ashley, all done, I've finished downloading {pretty} for you.")
                    return
                _speak("Ashley, the menu is open. Choose Download to download " + pretty + ".")
                return
            _speak(
                f"Ashley, I'm sorry, that download didn't work — it was {pretty}. "
                "Want me to try it again?"
            )
        except Exception:
            _speak("Ashley, I'm sorry, that download didn't work. Want me to try it again?")

    @script(
        description="Download your current playlist, the whole thing, for offline listening. One press starts it.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+shift+d",
    )
    def script_downloadFavoriteSongs2(self, gesture):
        playlist = self._playlist
        try:
            # One press starts it: Ashley already chose the whole thing.
            # Announce the total first if Apple Music shows it.
            root = self._search_root()
            found = _find_playlist(root, playlist)
            if found is None:
                _speak(f"Ashley, I'm sorry, I couldn't find {playlist}. Can you check that Sync Library is turned on?")
                return
            try:
                children = getattr(found, "children", []) or []
                count = len([c for c in children if getattr(c, "name", None)])
            except Exception:
                count = 0
            if count:
                _speak(
                    f"Okay Ashley, I'm downloading {playlist} for you — "
                    f"that's the whole playlist, {count} songs. {DOWNLOAD_NOTE}"
                )
            else:
                _speak(
                    f"Okay Ashley, I'm downloading {playlist} for you — "
                    f"that's the whole playlist. Apple Music isn't showing me how many songs are in it right now. {DOWNLOAD_NOTE}"
                )
            _beep(None)
            _activate(found)
            root = self._search_root()
            download = _find_by_name(root, "download")
            if download is not None and _activate(download):
                _speak(f"Ashley, all done — I've finished downloading {playlist} for you.")
                return
            # Progress is not reliably exposed via UIA, so say so plainly.
            progress = _find_by_name(root, "downloading")
            if progress is not None:
                name = getattr(progress, "name", "") or ""
                _speak(f"Ashley, we're downloading {playlist}, and Apple Music says {name}.")
                _beep(0.5)
                return
            _speak(
                f"Ashley, I'm downloading {playlist} for you, and Apple Music "
                "isn't showing me the progress right now, so I'll just let it get on with it."
            )
        except Exception:
            _speak(f"Ashley, I'm sorry, the download failed — {playlist} didn't download. Want me to try it again?")

    # -- share a playlist by text message --------------------------------
    @script(
        description="Share your current playlist with a friend by text message. You choose the friend, then press Send yourself.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+shift+e",
    )
    def script_sharePlaylist(self, gesture):
        playlist = self._playlist
        try:
            if _sharing is None:
                _speak("Ashley, I'm sorry, sharing isn't available in this add-on right now.")
                return
            friends, problems = _read_friends()
            if not friends:
                if problems:
                    _speak(
                        "Ashley, your share list doesn't have a phone number I can use yet. "
                        "Check these lines: " + ", ".join(problems) + ". "
                        "Each line needs a name, a comma, then the phone number."
                    )
                else:
                    _speak(
                        "Ashley, your share list doesn't have any friends in it yet. "
                        "Once your friends are added, I'll show you the list here."
                    )
                return
            if problems:
                _speak(
                    "Ashley, just so you know, I skipped " + ", ".join(problems)
                    + " because I couldn't read a phone number for them."
                )
            names = [name for name, _number in friends]
            numbers = dict(friends)

            def chosen(name):
                # Wait for Apple Music to be back in front before using its menus.
                self._later(
                    _MENU_RUN_DELAY_MS,
                    lambda: self._share_start(playlist, name, numbers.get(name, "")),
                )

            if not _choose_from_list("Share " + playlist + " with", names, chosen):
                _speak("Ashley, I'm sorry, I couldn't show your friends list.")
        except Exception:
            _speak(f"Ashley, I'm sorry, I couldn't share {playlist}.")

    def _share_start(self, playlist, friend, number):
        """Step 1: open the playlist's menu in the sidebar."""
        try:
            found = _find_playlist(self._search_root(), playlist)
            if found is None:
                _speak(f"Ashley, I'm sorry, I couldn't find {playlist} to share. Can you check that Sync Library is turned on?")
                return
            _set_clipboard(_CLIPBOARD_PLACEHOLDER)
            if not _open_context_menu(found):
                _speak(f"Ashley, I'm sorry, I couldn't open the menu for {playlist}.")
                return
            self._later(_MENU_WAIT_MS, lambda: self._share_step_menu(playlist, friend, number))
        except Exception:
            _speak(f"Ashley, I'm sorry, I couldn't share {playlist}.")

    def _share_step_menu(self, playlist, friend, number):
        """Step 2: the playlist's menu is open. Choose Share."""
        try:
            share = _find_in_menu(
                _open_menu(self._focused()),
                lambda n: n.strip().lower().startswith("share"),
            )
            if share is None:
                _speak(
                    f"Ashley, the menu for {playlist} is open, but I couldn't find Share in it. "
                    "Press Escape to close it."
                )
                return
            if not _activate(share):
                try:
                    share.setFocus()
                except Exception:
                    pass
                _press_key("rightArrow")
            self._later(_MENU_WAIT_MS, lambda: self._share_step_copy(playlist, friend, number, share))
        except Exception:
            _speak(f"Ashley, I'm sorry, I couldn't share {playlist}.")

    def _share_step_copy(self, playlist, friend, number, share_item):
        """Step 3: the Share list is open. Choose Copy Link."""
        try:
            copy = None
            for place in (share_item, _open_menu(self._focused())):
                copy = _find_in_menu(place, lambda n: n.strip().lower() == "copy link")
                if copy is not None:
                    break
            if copy is None or not _activate(copy):
                _speak(
                    "Ashley, the Share list is open, but I couldn't find Copy Link in it. "
                    "Press Escape to close it."
                )
                return
            self._later(_MENU_WAIT_MS, lambda: self._share_step_send(playlist, friend, number))
        except Exception:
            _speak(f"Ashley, I'm sorry, I couldn't share {playlist}.")

    def _share_step_send(self, playlist, friend, number):
        """Step 4: the link is on the clipboard. Open a text to the friend."""
        try:
            link = _get_clipboard().strip()
            if not _sharing.is_share_link(link):
                _speak(
                    f"Ashley, I'm sorry, Apple Music didn't give me a link for {playlist}, "
                    "so I didn't open a text."
                )
                return
            uri = _sharing.sms_uri(number, _sharing.message_text(friend, playlist, link))
            if not uri or not _open_uri(uri):
                _speak(
                    f"Ashley, I copied the link to {playlist}, but I couldn't open a text to {friend}. "
                    "Check that your phone is connected in Phone Link."
                )
                return
            _speak(
                f"Okay Ashley, I've started a text to {friend} with the link to {playlist}. "
                "Check it, then press Send. If the message is empty, press Control plus V "
                "to paste the link."
            )
        except Exception:
            _speak(f"Ashley, I'm sorry, I couldn't share {playlist}.")

    # -- bookmark: remember where Ashley left off -------------------------
    @script(
        description="Bookmark the song you are on in your current playlist, so you can come back to it later.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+shift+b",
    )
    def script_saveBookmark(self, gesture):
        playlist = self._playlist
        try:
            if _bookmarks is None:
                _speak("Ashley, I'm sorry, bookmarks aren't available in this add-on right now.")
                return
            # What is playing comes first: that is the song she is on.
            # The focused song is the fallback, when nothing shows as playing.
            song = self._current_title(self._search_root()) or self._focused_song_name()
            if not song:
                _speak(
                    "Ashley, I can't tell which song you're on right now. "
                    "Play a song or move to one, then try again."
                )
                return
            pretty = _format_song(song)
            import datetime
            saved = datetime.datetime.now().isoformat(timespec="seconds")
            data = _bookmarks.remember(_read_bookmarks(), playlist, song, saved)
            if not _write_bookmarks(data):
                _speak(f"Ashley, I'm sorry, I couldn't save your bookmark for {pretty}.")
                return
            _speak(
                f"Got it, Ashley, I've bookmarked {pretty} in {playlist}. "
                "Press NVDA plus Alt plus B to come back to it."
            )
        except Exception:
            _speak("Ashley, I'm sorry, I couldn't save your bookmark.")

    @script(
        description="Go back to the song you bookmarked in your current playlist and play it.",
        category="Apple Music Helper",
        gesture="kb:NVDA+alt+b",
    )
    def script_resumeBookmark(self, gesture):
        playlist = self._playlist
        try:
            if _bookmarks is None:
                _speak("Ashley, I'm sorry, bookmarks aren't available in this add-on right now.")
                return
            entry = _bookmarks.recall(_read_bookmarks(), playlist)
            if entry is None:
                _speak(
                    f"Ashley, you haven't bookmarked a song in {playlist} yet. "
                    "Press NVDA plus Control plus Shift plus B while a song is playing to bookmark it."
                )
                return
            song = entry["song"]
            found = _find_playlist(self._search_root(), playlist)
            if found is None:
                _speak(f"Ashley, I'm sorry, I couldn't find {playlist}. Can you check that Sync Library is turned on?")
                return
            if not _activate(found):
                try:
                    found.setFocus()
                except Exception:
                    pass
            self._later(_PAGE_WAIT_MS, lambda: self._resume_step_play(playlist, song))
        except Exception:
            _speak("Ashley, I'm sorry, I couldn't go back to your bookmark.")

    def _resume_step_play(self, playlist, song):
        """Step 2: the playlist is open. Find the bookmarked song and play it."""
        pretty = _format_song(song)
        try:
            root = self._search_root()
            rows = [
                obj for obj in _collect_named(root)
                # Skip the Now Playing bar: it may show the same song,
                # and pressing it does not play the song in the playlist.
                if "now playing" not in (obj.name or "").lower()
            ]
            index = _bookmarks.pick_row([obj.name for obj in rows], song)
            if index is None:
                _speak(
                    f"Ashley, I opened {playlist}, but I couldn't find {pretty} on the screen. "
                    "Apple Music only shows part of a long playlist at a time, so it may be "
                    "further down. Arrow down the songs until you hear it, then press Enter."
                )
                return
            row = rows[index]
            try:
                row.setFocus()
            except Exception:
                pass
            # Enter on a song row plays it, and the playlist carries on from there.
            if not _press_key("enter"):
                _activate(row)
            _speak(f"Okay Ashley, picking up {playlist} where you left off, with {pretty}.")
        except Exception:
            _speak(f"Ashley, I'm sorry, I couldn't go back to {pretty}.")

    @script(
        description="Hear the full Apple Music Helper shortcut list.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+h",
    )
    def script_showShortcuts(self, gesture):
        _speak(SHORTCUTS_TEXT)

    # -- the Apple Music Helper menu -------------------------------------
    def _menu_labels(self):
        auto = "on" if (self._auto is not None and self._auto.enabled) else "off"
        from_start = _play_from_start_on()
        play_mode = "from the start" if from_start else "from where I left off"
        start_toggle = "on" if from_start else "off"
        labels = []
        for text, shortcut, name in MENU_ITEMS:
            label = text.format(
                playlist=self._playlist, auto=auto,
                play_mode=play_mode, start_toggle=start_toggle,
            ) + " (" + shortcut + ")"
            # In a menu, "&" marks the letter key, so a playlist name
            # with "&" in it must be doubled to show as a plain "&".
            label = label.replace("&", "&&")
            letter = MENU_LETTERS.get(name)
            if letter:
                label = "&" + letter + ": " + label
            labels.append(label)
        return labels

    def _run_menu_item(self, index):
        """Run the command Ashley picked, once Apple Music is back in front."""
        try:
            func = getattr(self, "script_" + MENU_ITEMS[index][2])
        except Exception:
            _speak("Ashley, I'm sorry, I couldn't run that one for you.")
            return
        if _core is not None:
            try:
                _core.callLater(_MENU_RUN_DELAY_MS, lambda: func(None))
                return
            except Exception:
                pass
        func(None)

    @script(
        description="Open the Apple Music Helper menu, with every command and its shortcut.",
        category="Apple Music Helper",
        gesture="kb:NVDA+alt+a",
    )
    def script_showMenu(self, gesture):
        try:
            if not _show_menu("Apple Music Helper", self._menu_labels(), self._run_menu_item):
                _speak("Ashley, I'm sorry, I couldn't open the Apple Music Helper menu.")
        except Exception:
            _speak("Ashley, I'm sorry, I couldn't open the Apple Music Helper menu.")

    @script(
        description="Switch between Christina's Fish Audio voice and NVDA text only.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+shift+v",
    )
    def script_toggleVoice(self, gesture):
        if _voice is None:
            _speak(
                "Ashley, I'm sorry, I can't change the voice in this add-on right now."
            )
            return
        try:
            current = _voice.get_selected_voice_name()
        except Exception:
            current = "christina"
        new_name = "none" if current == "christina" else "christina"
        try:
            saved = _voice.set_selected_voice(new_name)
        except Exception:
            saved = False
        if not saved:
            _speak("Ashley, I'm sorry, I couldn't change the voice just now.")
            return
        if new_name == "christina":
            _speak(
                "Okay Ashley, I've switched to Christina's voice. "
                "She'll talk to you now. If you don't hear her, check that "
                "fish_audio_key.txt is in the add-on folder."
            )
        else:
            _speak(
                "Okay Ashley, I'm back to NVDA text only. Christina's voice is off."
            )

    @script(
        description="Hear the steps to find Sync Library in Settings, General.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+shift+h",
    )
    def script_syncLibraryHint(self, gesture):
        _speak(
            "Sure Ashley, here's how to find Sync Library: press Alt plus M, choose Settings, "
            "choose General, then press Tab until you hear Sync Library, "
            "and press Space to check it. If you can't find it, ask "
            "someone to help, or wait for help, and your playlists "
            "won't show until Sync Library is on."
        )
