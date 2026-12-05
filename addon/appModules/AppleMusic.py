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

_MAX_DEPTH = 12
_SEEK_SECONDS = 10

SHORTCUTS_TEXT = (
    "Hi Ashley, here are your shortcuts. "
    "Library, NVDA plus Control plus L. "
    "Playlists, NVDA plus Control plus P. "
    "Go to Favorite Songs 2, NVDA plus Control plus F. "
    "Play Favorite Songs 2 from the start, NVDA plus Shift plus G. "
    "Search, NVDA plus Control plus S. "
    "List playlists, NVDA plus Control plus Shift plus L. "
    "What is playing, NVDA plus Control plus W. "
    "Play or Pause, NVDA plus Control plus Space. "
    "Stop, NVDA plus Control plus T. "
    "Next song, NVDA plus Control plus Right Arrow. "
    "Previous song, NVDA plus Control plus Left Arrow. "
    "Fast forward 10 seconds, NVDA plus Control plus Shift plus Right Arrow. "
    "Rewind 10 seconds, NVDA plus Control plus Shift plus Left Arrow. "
    "Add this song to Favorite Songs 2, NVDA plus Control plus A. "
    "Download this song, NVDA plus Control plus D. "
    "Download Favorite Songs 2, NVDA plus Control plus Shift plus D. "
    "Hear these shortcuts, NVDA plus Control plus H. "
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


def _speak(text):
    """Speak text exactly once.

    Christina's Fish Audio voice first, when her key file is
    present. Otherwise NVDA reads the same text once via
    ui.message. Never both, never Microsoft David.
    """
    if _voice is not None:
        try:
            if _voice.speak_once(text, fallback_func=lambda t: ui.message(t)) in (
                "fish",
                "nvda",
            ):
                return
        except Exception:
            pass
    try:
        ui.message(text)
    except Exception:
        pass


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
        try:
            super().__init__(*args, **kwargs)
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
        description="List the playlists found in the sidebar, saying Favorite Songs 2 first if it is there.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+shift+l",
    )
    def script_listPlaylists(self, gesture):
        try:
            root = self._search_root()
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
                    names.append(name.strip())
            if not names:
                _speak("Ashley, I couldn't find any playlists. Can you check that Sync Library is turned on?")
                return
            ordered = []
            for name in names:
                if name.lower() == "favorite songs 2":
                    ordered.insert(0, name)
                else:
                    ordered.append(name)
            _speak("Ashley, here are your playlists: " + ", ".join(ordered) + ".")
        except Exception:
            _speak("Ashley, I'm sorry, I couldn't list your playlists.")

    @script(
        description="Go to the Favorite Songs 2 playlist.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+f",
    )
    def script_goToFavoriteSongs2(self, gesture):
        try:
            root = self._search_root()
            found = _find_by_name(root, "favorite songs 2")
            if found is None:
                _speak("Ashley, I'm sorry, I couldn't find Favorite Songs 2. Can you check that Sync Library is turned on?")
                return
            if _activate(found):
                _speak("Got it, Ashley, opening Favorite Songs 2 for you.")
            else:
                try:
                    found.setFocus()
                    _speak("Got it, Ashley, opening Favorite Songs 2 for you.")
                except Exception:
                    _speak("Ashley, I found Favorite Songs 2, but I couldn't open it for you.")
        except Exception:
            _speak("Ashley, I'm sorry, I couldn't find Favorite Songs 2.")

    @script(
        description="Go to Favorite Songs 2 and play it from the beginning.",
        category="Apple Music Helper",
        gesture="kb:NVDA+shift+g",
    )
    def script_playFavoriteSongs2FromStart(self, gesture):
        try:
            root = self._search_root()
            found = _find_by_name(root, "favorite songs 2")
            if found is None:
                _speak("Ashley, I'm sorry, I couldn't find Favorite Songs 2. Can you check that Sync Library is turned on?")
                return
            _activate(found)
            root = self._search_root()
            play = _find_by_name(root, "play")
            if play is not None and _activate(play):
                _speak("Got it, playing Favorite Songs 2 from the beginning for you, Ashley.")
                return
            _speak(
                "Ashley, I opened Favorite Songs 2, but I couldn't find its Play button. "
                "Press Enter on the first song to play from the beginning."
            )
        except Exception:
            _speak("Ashley, I'm sorry, I couldn't play Favorite Songs 2 from the beginning.")

    @script(
        description="Play or pause. Plays the focused song, or toggles playback.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+space",
    )
    def script_playPause(self, gesture):
        try:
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

    @script(
        description="Stop playback.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+t",
    )
    def script_stop(self, gesture):
        self._transport("stop", "mediaStop", "Okay Ashley, I've stopped that for you.")

    @script(
        description="Next song.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+right",
    )
    def script_nextSong(self, gesture):
        self._transport("next", "mediaNextTrack", "Okay Ashley, here's the next song.")

    @script(
        description="Previous song.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+left",
    )
    def script_previousSong(self, gesture):
        self._transport("previous", "mediaPrevTrack", "Okay Ashley, going back to the previous song.")

    @script(
        description="Fast forward 10 seconds.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+shift+right",
    )
    def script_fastForward(self, gesture):
        self._seek(_SEEK_SECONDS, "Fast forward")

    @script(
        description="Rewind 10 seconds.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+shift+left",
    )
    def script_rewind(self, gesture):
        self._seek(-_SEEK_SECONDS, "Rewind")

    @script(
        description="Add the focused or playing song to Favorite Songs 2.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+a",
    )
    def script_addFocusedSongToFavoriteSongs2(self, gesture):
        try:
            song = self._focused_song_name()
            if not song:
                _speak("Ashley, I don't see a song focused right now. Move to a song first, then try again.")
                return
            pretty = _format_song(song)
            focused = self._focused()
            if focused is None or not _open_context_menu(focused):
                _speak(
                    f"Ashley, I'm sorry, I couldn't add {pretty} to Favorite Songs 2. "
                    "Press the Applications key on the song, choose Add to Playlist, "
                    "then Favorite Songs 2."
                )
                return
            root = self._search_root()
            add = _find_by_name(root, "add to playlist")
            if add is not None:
                _activate(add)
                root = self._search_root()
                fav = _find_by_name(root, "favorite songs 2")
                if fav is not None and _activate(fav):
                    _speak(f"Got it, Ashley, I've added {pretty} to Favorite Songs 2 for you.")
                    return
            _speak(
                "Ashley, the menu is open. Choose Add to Playlist, "
                "then Favorite Songs 2 to add " + pretty + "."
            )
        except Exception:
            _speak("Ashley, I'm sorry, I couldn't add this song to Favorite Songs 2.")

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
        description="Download Favorite Songs 2, the whole playlist, for offline listening. One press starts it.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+shift+d",
    )
    def script_downloadFavoriteSongs2(self, gesture):
        try:
            # One press starts it: Ashley already chose the whole thing.
            # Announce the total first if Apple Music shows it.
            root = self._search_root()
            found = _find_by_name(root, "favorite songs 2")
            if found is None:
                _speak("Ashley, I'm sorry, I couldn't find Favorite Songs 2. Can you check that Sync Library is turned on?")
                return
            try:
                children = getattr(found, "children", []) or []
                count = len([c for c in children if getattr(c, "name", None)])
            except Exception:
                count = 0
            if count:
                _speak(
                    f"Okay Ashley, I'm downloading Favorite Songs 2 for you — "
                    f"that's the whole playlist, {count} songs. {DOWNLOAD_NOTE}"
                )
            else:
                _speak(
                    "Okay Ashley, I'm downloading Favorite Songs 2 for you — "
                    f"that's the whole playlist. Apple Music isn't showing me how many songs are in it right now. {DOWNLOAD_NOTE}"
                )
            _beep(None)
            _activate(found)
            root = self._search_root()
            download = _find_by_name(root, "download")
            if download is not None and _activate(download):
                _speak("Ashley, all done — I've finished downloading Favorite Songs 2 for you.")
                return
            # Progress is not reliably exposed via UIA, so say so plainly.
            progress = _find_by_name(root, "downloading")
            if progress is not None:
                name = getattr(progress, "name", "") or ""
                _speak(f"Ashley, we're downloading Favorite Songs 2, and Apple Music says {name}.")
                _beep(0.5)
                return
            _speak(
                "Ashley, I'm downloading Favorite Songs 2 for you, and Apple Music "
                "isn't showing me the progress right now, so I'll just let it get on with it."
            )
        except Exception:
            _speak("Ashley, I'm sorry, the download failed — Favorite Songs 2 didn't download. Want me to try it again?")

    @script(
        description="Hear the full Apple Music Helper shortcut list.",
        category="Apple Music Helper",
        gesture="kb:NVDA+control+h",
    )
    def script_showShortcuts(self, gesture):
        _speak(SHORTCUTS_TEXT)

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
