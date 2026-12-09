#!/usr/bin/env python3
"""Tests for addon/appModules/applemusic.py.

Stubs the NVDA modules (appModuleHandler, scriptHandler, ui, api,
controlTypes, keyboardHandler, tones) in sys.modules, then imports
the real app module and checks the AppModule class, its registered
scripts, the find-by-name helper, the label overlay, and that every
script speaks a conversational result, including failures.
Run:  python -m unittest discover -s tests -v
"""
import importlib.util
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "addon" / "appModules" / "applemusic.py"

_messages = []
_beeps = []
_timers = []


def _stub_script(description="", category="", gesture=""):
    def decorator(func):
        func._script_description = description
        func._script_category = category
        func._script_gesture = gesture
        return func
    return decorator


class _FakeAppModule:
    pass


def _install_stubs():
    app_module_handler = types.ModuleType("appModuleHandler")
    app_module_handler.AppModule = _FakeAppModule
    sys.modules["appModuleHandler"] = app_module_handler

    script_handler = types.ModuleType("scriptHandler")
    script_handler.script = _stub_script
    sys.modules["scriptHandler"] = script_handler

    ui = types.ModuleType("ui")
    ui.message = lambda text: _messages.append(text)
    ui.messages = _messages
    sys.modules["ui"] = ui

    api = types.ModuleType("api")
    api._foreground = None
    api._focus = None
    api.getForegroundObject = lambda: api._foreground
    api.getFocusObject = lambda: api._focus
    sys.modules["api"] = api

    sys.modules["controlTypes"] = types.ModuleType("controlTypes")

    keyboard_handler = types.ModuleType("keyboardHandler")

    class _Gesture:
        sent_names = []

        @staticmethod
        def fromName(name):
            gesture = _Gesture()
            gesture.name = name
            _Gesture.sent_names.append(name)
            return gesture

        def send(self):
            self.sent = True

    keyboard_handler.KeyboardInputGesture = _Gesture
    sys.modules["keyboardHandler"] = keyboard_handler

    tones = types.ModuleType("tones")
    tones.beep = lambda freq, duration: _beeps.append((freq, duration))
    sys.modules["tones"] = tones

    core = types.ModuleType("core")

    class _Timer:
        def __init__(self, ms, func):
            self.ms = ms
            self.func = func
            self.stopped = False

        def Stop(self):
            self.stopped = True

    def _call_later(ms, func, *args, **kwargs):
        timer = _Timer(ms, func)
        _timers.append(timer)
        return timer

    core.callLater = _call_later
    sys.modules["core"] = core


_install_stubs()

spec = importlib.util.spec_from_file_location("AppleMusic", MODULE_PATH)
apple_music = importlib.util.module_from_spec(spec)
spec.loader.exec_module(apple_music)

# Every test uses a throwaway settings folder, never Ashley's real
# %APPDATA%\nvda\appleMusicHelper folder.
import atexit
import tempfile

_SETTINGS_TMP = tempfile.TemporaryDirectory()
atexit.register(_SETTINGS_TMP.cleanup)


def _tmp_settings_file(name, _base=_SETTINGS_TMP.name):
    return str(Path(_base) / "appleMusicHelper" / name)


apple_music._settings_file = _tmp_settings_file

# Never call Fish Audio or play audio in tests: no voice unless a test
# sets a fake one, and voice jobs only run when a test drains them.
apple_music._voice = None
_REAL_START_IN_BACKGROUND = apple_music._start_in_background
apple_music._start_in_background = lambda func: None


class _FakeChristina:
    """Fake voice: records what Christina was asked to say."""

    def __init__(self, heard=True, chosen="christina", key=True):
        self.heard = heard
        self.chosen = chosen
        self.key = key
        self.spoken = []

    def get_selected_voice_name(self):
        return self.chosen

    def set_selected_voice(self, name):
        self.chosen = name
        return True

    def key_file_present(self):
        return self.key

    def _post_tts(self, key, text, ref, timeout=30):
        return b"audio"

    def speak_with_fish_audio(self, text, request_func=None, **kwargs):
        self.spoken.append(text)
        return self.heard


class FakeObj:
    def __init__(self, name, children=None, value=None, parent=None):
        self.name = name
        self.children = children or []
        self.value = value
        self.parent = parent
        self.focused = False
        self.action_called = False

    def setFocus(self):
        self.focused = True

    def doAction(self):
        self.action_called = True


def _make_module():
    return apple_music.AppModule()


class TestAppModule(unittest.TestCase):
    def setUp(self):
        _messages.clear()
        _beeps.clear()
        _timers.clear()
        sys.modules["keyboardHandler"].KeyboardInputGesture.sent_names.clear()
        sys.modules["api"]._foreground = None
        sys.modules["api"]._focus = None

    def test_class_exists(self):
        self.assertTrue(hasattr(apple_music, "AppModule"))
        self.assertTrue(issubclass(apple_music.AppModule, _FakeAppModule))

    def test_twenty_one_scripts_registered_with_unique_gestures(self):
        expected = {
            "script_announceNowPlaying": "kb:NVDA+control+w",
            "script_jumpToSearch": "kb:NVDA+control+s",
            "script_jumpToPlaylists": "kb:NVDA+control+p",
            "script_listPlaylists": "kb:NVDA+control+shift+l",
            "script_choosePlaylist": "kb:NVDA+alt+p",
            "script_goToFavoriteSongs2": "kb:NVDA+control+f",
            "script_playFavoriteSongs2FromStart": "kb:NVDA+alt+g",
            "script_playPause": "kb:NVDA+control+space",
            "script_stop": "kb:NVDA+control+t",
            "script_nextSong": "kb:NVDA+control+down",
            "script_skipSong": "kb:NVDA+control+k",
            "script_toggleAutoPlay": "kb:NVDA+control+shift+n",
            "script_previousSong": "kb:NVDA+control+up",
            "script_fastForward": "kb:NVDA+control+right",
            "script_rewind": "kb:NVDA+control+left",
            "script_addFocusedSongToFavoriteSongs2": "kb:NVDA+control+a",
            "script_downloadFocusedSong": "kb:NVDA+control+d",
            "script_downloadFavoriteSongs2": "kb:NVDA+control+shift+d",
            "script_showShortcuts": "kb:NVDA+control+h",
            "script_toggleVoice": "kb:NVDA+control+shift+v",
            "script_syncLibraryHint": "kb:NVDA+control+shift+h",
            "script_showMenu": "kb:NVDA+alt+a",
            "script_saveBookmark": "kb:NVDA+control+shift+b",
            "script_resumeBookmark": "kb:NVDA+alt+b",
            "script_togglePlayFromStart": "kb:NVDA+alt+shift+g",
        }
        self.assertEqual(len(expected), 25)
        gestures = []
        for name, gesture in expected.items():
            func = getattr(apple_music.AppModule, name, None)
            self.assertIsNotNone(func, f"missing script {name}")
            self.assertEqual(getattr(func, "_script_gesture", None), gesture)
            self.assertTrue(getattr(func, "_script_description", ""))
            self.assertEqual(getattr(func, "_script_category", ""), "Apple Music Helper")
            gestures.append(gesture)
        self.assertEqual(len(gestures), len(set(gestures)), "gestures must be unique")

    def test_every_script_speaks_conversationally_by_name(self):
        # Spot-check: every script below must leave at least one message
        # that addresses Ashley by name.
        module = _make_module()
        sys.modules["api"]._foreground = FakeObj("Apple Music", [FakeObj("Playlists")])
        sys.modules["api"]._focus = None
        for name in (
            "script_announceNowPlaying", "script_jumpToSearch", "script_jumpToPlaylists",
            "script_listPlaylists", "script_goToFavoriteSongs2", "script_playPause",
            "script_stop", "script_nextSong", "script_previousSong",
            "script_fastForward", "script_rewind", "script_addFocusedSongToFavoriteSongs2",
            "script_downloadFocusedSong", "script_downloadFavoriteSongs2",
            "script_showShortcuts", "script_syncLibraryHint",
            "script_choosePlaylist", "script_skipSong", "script_toggleAutoPlay",
        ):
            _messages.clear()
            getattr(module, name)(None)
            self.assertTrue(_messages, f"{name} spoke nothing")
            self.assertTrue(
                any("Ashley" in m for m in _messages),
                f"{name} did not address Ashley by name: {_messages}",
            )

    def test_greeting_spoken_once_on_gain_focus(self):
        module = _make_module()
        module.event_appModule_gainFocus()
        self.assertTrue(any("Hi Ashley" in m for m in _messages))
        _messages.clear()
        module.event_appModule_gainFocus()
        self.assertEqual(_messages, [], "greeting must only be spoken once")

    def test_find_by_name_partial_case_insensitive(self):
        leaf = FakeObj("Favorite Songs 2")
        middle = FakeObj("Playlists", [leaf])
        root = FakeObj("Apple Music", [middle])
        self.assertIs(apple_music._find_by_name(root, "favorite songs 2"), leaf)
        self.assertIs(apple_music._find_by_name(root, "FAVORITE"), leaf)
        self.assertIs(apple_music._find_by_name(root, "playlists"), middle)
        self.assertIsNone(apple_music._find_by_name(root, "does not exist"))

    def test_label_overlay_renames_unlabeled_button(self):
        parent = FakeObj("Now Playing")
        obj = FakeObj("button", parent=parent)
        self.assertEqual(apple_music._fix_label(obj), "Now Playing button")
        self.assertEqual(obj.name, "Now Playing button")
        named = FakeObj("Play")
        self.assertIsNone(apple_music._fix_label(named))

    def test_go_to_favorite_songs_2_success(self):
        fav = FakeObj("Favorite Songs 2")
        sys.modules["api"]._foreground = FakeObj("Apple Music", [fav])
        _make_module().script_goToFavoriteSongs2(None)
        self.assertTrue(fav.focused)
        self.assertTrue(any("Got it" in m and "Favorite Songs 2" in m for m in _messages))

    def test_go_to_favorite_songs_2_not_found(self):
        sys.modules["api"]._foreground = FakeObj("Apple Music", [FakeObj("Playlists")])
        _make_module().script_goToFavoriteSongs2(None)
        self.assertTrue(any("couldn't find Favorite Songs 2" in m for m in _messages))
        self.assertTrue(any("Sync Library" in m for m in _messages))

    def test_play_favorite_songs_2_from_start(self):
        fav = FakeObj("Favorite Songs 2")
        play = FakeObj("Play")
        sys.modules["api"]._foreground = FakeObj("Apple Music", [fav, play])
        _make_module().script_playFavoriteSongs2FromStart(None)
        self.assertTrue(any("playing Favorite Songs 2 from the beginning" in m for m in _messages))

    def test_list_playlists_says_favorite_songs_2_first(self):
        playlists = FakeObj(
            "Playlists",
            [FakeObj("Albanian Lex"), FakeObj("Favorite Songs 2"), FakeObj("Favorite Songs")],
        )
        sys.modules["api"]._foreground = FakeObj("Apple Music", [playlists])
        _make_module().script_listPlaylists(None)
        self.assertTrue(_messages)
        text = _messages[-1]
        self.assertIn("Favorite Songs 2", text)
        self.assertLess(text.index("Favorite Songs 2"), text.index("Albanian Lex"))

    def test_play_pause_uses_focused_song(self):
        song = FakeObj("One Track Mind - Naika")
        sys.modules["api"]._focus = song
        _make_module().script_playPause(None)
        self.assertTrue(song.action_called)
        self.assertTrue(any("playing that for you" in m for m in _messages))

    def test_fast_forward_reads_position(self):
        slider = FakeObj("Seek slider", value="0:10")
        sys.modules["api"]._foreground = FakeObj("Apple Music", [slider])
        _make_module().script_fastForward(None)
        self.assertTrue(any("fast forwarding 10 seconds" in m for m in _messages))
        self.assertTrue(any("0:10" in m for m in _messages))

    def test_add_focused_song_with_no_focus(self):
        sys.modules["api"]._focus = None
        sys.modules["api"]._foreground = FakeObj("Apple Music")
        _make_module().script_addFocusedSongToFavoriteSongs2(None)
        self.assertTrue(any("don't see a song focused" in m for m in _messages))

    def test_download_favorite_songs_2_single_press_starts(self):
        fav = FakeObj("Favorite Songs 2", [FakeObj("One Track Mind"), FakeObj("Imagine")])
        download = FakeObj("Download")
        sys.modules["api"]._foreground = FakeObj("Apple Music", [fav, download])
        _make_module().script_downloadFavoriteSongs2(None)
        # One press starts it: total announced first, then finished.
        self.assertTrue(any("downloading Favorite Songs 2 for you" in m for m in _messages))
        self.assertTrue(any("whole playlist, 2 songs" in m for m in _messages))
        self.assertTrue(any("finished downloading Favorite Songs 2" in m for m in _messages))

    def test_download_focused_song_names_song_first(self):
        song = FakeObj("One Track Mind - Naika")
        download = FakeObj("Download")
        sys.modules["api"]._focus = song
        sys.modules["api"]._foreground = FakeObj("Apple Music", [download])
        _make_module().script_downloadFocusedSong(None)
        self.assertTrue(any("downloading One Track Mind by Naika" in m for m in _messages))
        self.assertTrue(any("finished downloading One Track Mind by Naika" in m for m in _messages))

    def test_show_shortcuts_lists_all_jobs(self):
        _make_module().script_showShortcuts(None)
        text = " ".join(_messages)
        for word in ("Library", "Playlists", "Favorite Songs 2", "Search", "Stop", "Download"):
            self.assertIn(word, text)

    def _with_voice(self, fake):
        original_voice = apple_music._voice
        apple_music._voice = fake
        self.addCleanup(setattr, apple_music, "_voice", original_voice)
        # Leave no message behind for the next test.
        self.addCleanup(apple_music._drain_voice_jobs)

    def test_speak_never_makes_nvda_wait_for_christina(self):
        fake = _FakeChristina()
        self._with_voice(fake)
        fav = FakeObj("Favorite Songs 2")
        sys.modules["api"]._foreground = FakeObj("Apple Music", [fav])
        _make_module().script_goToFavoriteSongs2(None)
        # The script returned before Christina was asked anything.
        self.assertEqual(fake.spoken, [])
        self.assertEqual(_messages, [])
        apple_music._drain_voice_jobs()
        self.assertEqual(fake.spoken, ["Got it, Ashley, opening Favorite Songs 2 for you."])
        self.assertEqual(_messages, [], "Christina spoke, so NVDA must not repeat it")

    def test_nvda_reads_it_once_when_christina_fails(self):
        fake = _FakeChristina(heard=False)
        self._with_voice(fake)
        apple_music._speak("Ashley, hello.")
        apple_music._drain_voice_jobs()
        self.assertEqual(fake.spoken, ["Ashley, hello."])
        self.assertEqual(_messages, ["Ashley, hello."])

    def test_nvda_reads_right_away_when_christina_is_off_or_has_no_key(self):
        for fake in (_FakeChristina(chosen="none"), _FakeChristina(key=False)):
            _messages.clear()
            self._with_voice(fake)
            apple_music._speak("Ashley, hello.")
            self.assertEqual(_messages, ["Ashley, hello."], "no waiting for the voice thread")
            apple_music._drain_voice_jobs()
            self.assertEqual(fake.spoken, [])
            self.assertEqual(_messages, ["Ashley, hello."], "read once, not twice")

    def test_backlog_goes_to_nvda_so_christina_never_falls_behind(self):
        fake = _FakeChristina()
        self._with_voice(fake)
        for n in range(1, 5):
            apple_music._speak(f"Ashley, message {n}.")
        self.assertEqual(_messages, ["Ashley, message 3.", "Ashley, message 4."])
        apple_music._drain_voice_jobs()
        self.assertEqual(fake.spoken, ["Ashley, message 1.", "Ashley, message 2."])

    def test_christina_switched_off_while_waiting_means_nvda_reads_it(self):
        fake = _FakeChristina()
        self._with_voice(fake)
        apple_music._speak("Ashley, hello.")
        fake.chosen = "none"
        apple_music._drain_voice_jobs()
        self.assertEqual(fake.spoken, [])
        self.assertEqual(_messages, ["Ashley, hello."])

    def test_real_voice_thread_speaks_in_order_then_stops(self):
        import threading
        import time

        fake = _FakeChristina()
        gate = threading.Event()
        original_speak = fake.speak_with_fish_audio

        def slow_speak(text, **kwargs):
            gate.wait(2)  # Christina is "talking"
            return original_speak(text, **kwargs)

        fake.speak_with_fish_audio = slow_speak
        self._with_voice(fake)
        self.addCleanup(setattr, apple_music, "_start_in_background", apple_music._start_in_background)
        self.addCleanup(setattr, apple_music, "_VOICE_IDLE_SECONDS", apple_music._VOICE_IDLE_SECONDS)
        apple_music._start_in_background = _REAL_START_IN_BACKGROUND
        apple_music._VOICE_IDLE_SECONDS = 0.05

        started = time.monotonic()
        apple_music._speak("Ashley, one.")
        apple_music._speak("Ashley, two.")
        self.assertLess(time.monotonic() - started, 0.5, "_speak must return while she talks")
        worker = apple_music._voice_worker
        self.assertIsNotNone(worker)
        gate.set()
        worker.join(3)
        self.assertFalse(worker.is_alive(), "the voice thread stops when idle")
        self.assertIsNone(apple_music._voice_worker)
        self.assertEqual(fake.spoken, ["Ashley, one.", "Ashley, two."])
        self.assertEqual(_messages, [])

    def test_toggle_voice_switches_christina_off_and_on(self):
        class _FakeVoice:
            def __init__(self):
                self.name = "christina"

            def speak_once(self, text, fallback_func=None, **kwargs):
                if fallback_func is not None:
                    fallback_func(text)
                return "nvda"

            def get_selected_voice_name(self):
                return self.name

            def set_selected_voice(self, name):
                self.name = name
                return True

        fake = _FakeVoice()
        original_voice = apple_music._voice
        apple_music._voice = fake
        try:
            module = _make_module()
            module.script_toggleVoice(None)
            self.assertEqual(fake.name, "none")
            self.assertTrue(any("NVDA text only" in m for m in _messages))
            _messages.clear()
            module.script_toggleVoice(None)
            self.assertEqual(fake.name, "christina")
            self.assertTrue(any("Christina" in m for m in _messages))
        finally:
            apple_music._voice = original_voice

    def test_no_microsoft_david_in_addon(self):
        text = MODULE_PATH.read_text(encoding="utf-8")
        for term in ("system.speech", "sapi", "spvoice", "david"):
            for line in text.splitlines():
                if term in line.lower():
                    self.assertIn(
                        "never", line.lower(),
                        f"{term} mentioned without 'never': {line}",
                    )

    def test_sync_library_hint_speaks_steps(self):
        _make_module().script_syncLibraryHint(None)
        self.assertTrue(_messages)
        self.assertIn("Sync Library", _messages[-1])
        self.assertIn("General", _messages[-1])


class TestChosenPlaylist(unittest.TestCase):
    """Choose a playlist from a list, then every playlist shortcut uses it."""

    def setUp(self):
        _messages.clear()
        _timers.clear()
        self._original_choose = apple_music._choose_from_list
        self.albanian = FakeObj("Albanian Lex")
        self.fav2 = FakeObj("Favorite Songs 2")
        self.sidebar = FakeObj("Playlists", [self.albanian, self.fav2])
        self.play = FakeObj("Play")
        self.download = FakeObj("Download")
        sys.modules["api"]._foreground = FakeObj(
            "Apple Music", [self.sidebar, self.play, self.download]
        )
        sys.modules["api"]._focus = None

    def tearDown(self):
        apple_music._choose_from_list = self._original_choose

    def _choose(self, name):
        shown = {}

        def fake_choose(title, names, on_choice):
            shown["title"] = title
            shown["names"] = list(names)
            on_choice(name)
            return True

        apple_music._choose_from_list = fake_choose
        module = _make_module()
        module.script_choosePlaylist(None)
        return module, shown

    def test_playlists_shown_in_a_list_with_current_one_first(self):
        _module, shown = self._choose("Albanian Lex")
        self.assertEqual(shown["names"], ["Favorite Songs 2", "Albanian Lex"])

    def test_choosing_sets_current_playlist_and_opens_it(self):
        module, _shown = self._choose("Albanian Lex")
        self.assertEqual(module._playlist, "Albanian Lex")
        self.assertTrue(self.albanian.action_called)
        self.assertTrue(any("opening Albanian Lex" in m and "Ashley" in m for m in _messages))

    def test_play_from_start_uses_chosen_playlist(self):
        module, _shown = self._choose("Albanian Lex")
        _messages.clear()
        module.script_playFavoriteSongs2FromStart(None)
        self.assertTrue(self.play.action_called)
        self.assertTrue(any("playing Albanian Lex from the beginning" in m for m in _messages))
        self.assertFalse(any("Favorite Songs 2" in m for m in _messages))

    def test_download_uses_chosen_playlist(self):
        module, _shown = self._choose("Albanian Lex")
        _messages.clear()
        module.script_downloadFavoriteSongs2(None)
        self.assertTrue(any("downloading Albanian Lex for you" in m for m in _messages))
        self.assertTrue(any("finished downloading Albanian Lex" in m for m in _messages))

    def test_add_song_uses_chosen_playlist(self):
        module, _shown = self._choose("Albanian Lex")
        _messages.clear()
        _timers.clear()
        song = FakeObj("One Track Mind - Naika")
        sys.modules["api"]._focus = song
        module.script_addFocusedSongToFavoriteSongs2(None)
        # The song's menu opens; focus moves to its first item.
        sub_albanian = FakeObj("Albanian Lex")
        add = FakeObj("Add to Playlist", [FakeObj("Favorite Songs 2"), sub_albanian])
        menu = FakeObj("Context", [FakeObj("Play Next"), add])
        sys.modules["api"]._focus = FakeObj("Play Next", parent=menu)
        _timers[0].func()
        _timers[1].func()
        self.assertTrue(sub_albanian.action_called)
        self.assertTrue(any("added One Track Mind by Naika to Albanian Lex" in m for m in _messages))

    def test_cancelled_list_changes_nothing(self):
        apple_music._choose_from_list = lambda title, names, on_choice: True
        module = _make_module()
        module.script_choosePlaylist(None)
        self.assertEqual(module._playlist, "Favorite Songs 2")

    def test_list_cannot_be_shown_says_so(self):
        apple_music._choose_from_list = lambda title, names, on_choice: False
        _make_module().script_choosePlaylist(None)
        self.assertTrue(any("couldn't show the list" in m and "Ashley" in m for m in _messages))

    def test_exact_name_beats_partial_match(self):
        longer = FakeObj("Favorite Songs 2")
        shorter = FakeObj("Favorite Songs")
        root = FakeObj("Apple Music", [longer, shorter])
        self.assertIs(apple_music._find_playlist(root, "Favorite Songs"), shorter)
        self.assertIs(apple_music._find_playlist(root, "favorite songs 2"), longer)
        self.assertIs(apple_music._find_playlist(root, "Favorite"), longer)


class TestAddToPlaylist(unittest.TestCase):
    """Add a song: open its menu, choose Add to Playlist, then the playlist."""

    def setUp(self):
        _messages.clear()
        _timers.clear()
        sys.modules["keyboardHandler"].KeyboardInputGesture.sent_names.clear()
        # The sidebar has a playlist with the same name. It must never
        # be the one activated: that opens the playlist instead.
        self.sidebar_fav = FakeObj("Favorite Songs 2")
        sys.modules["api"]._foreground = FakeObj(
            "Apple Music", [FakeObj("Playlists", [self.sidebar_fav])]
        )
        self.song = FakeObj("One Track Mind - Naika")
        sys.modules["api"]._focus = self.song

    def _menu(self, add_children=None, add_name="Add to Playlist"):
        self.add = FakeObj(add_name, add_children or [])
        self.menu = FakeObj("Context", [FakeObj("Play Next"), self.add, FakeObj("Share")])
        return FakeObj("Play Next", parent=self.menu)

    def test_waits_for_each_menu_and_adds_from_the_menu_not_the_sidebar(self):
        menu_fav = FakeObj("Favorite Songs 2")
        module = _make_module()
        module.script_addFocusedSongToFavoriteSongs2(None)
        self.assertIn("applications", sys.modules["keyboardHandler"].KeyboardInputGesture.sent_names)
        self.assertEqual(_messages, [], "nothing is said before the menu has had time to open")
        self.assertEqual(len(_timers), 1)
        sys.modules["api"]._focus = self._menu([FakeObj("Favorite Songs"), menu_fav])
        _timers[0].func()
        self.assertTrue(self.add.action_called)
        self.assertEqual(len(_timers), 2, "waits again for the playlist list to open")
        _timers[1].func()
        self.assertTrue(menu_fav.action_called)
        self.assertFalse(self.sidebar_fav.action_called, "must not open the sidebar playlist")
        self.assertEqual(
            _messages, ["Got it, Ashley, I've added One Track Mind by Naika to Favorite Songs 2 for you."]
        )

    def test_exact_name_only_so_favorite_songs_does_not_match(self):
        wrong = FakeObj("Favorite Songs")
        module = _make_module()
        module.script_addFocusedSongToFavoriteSongs2(None)
        sys.modules["api"]._focus = self._menu([wrong])
        _timers[0].func()
        _timers[1].func()
        self.assertFalse(wrong.action_called)
        self.assertTrue(any("couldn't find Favorite Songs 2 in it" in m for m in _messages))

    def test_finds_playlist_in_submenu_that_took_focus(self):
        module = _make_module()
        module.script_addFocusedSongToFavoriteSongs2(None)
        sys.modules["api"]._focus = self._menu([])
        _timers[0].func()
        target = FakeObj("Favorite Songs 2")
        submenu = FakeObj("Add to Playlist", [FakeObj("New Playlist"), target])
        sys.modules["api"]._focus = FakeObj("New Playlist", parent=submenu)
        _timers[1].func()
        self.assertTrue(target.action_called)
        self.assertTrue(any("I've added One Track Mind by Naika" in m for m in _messages))

    def test_menu_without_add_to_playlist_says_what_to_do(self):
        module = _make_module()
        module.script_addFocusedSongToFavoriteSongs2(None)
        sys.modules["api"]._focus = self._menu(add_name="Copy Link")
        _timers[0].func()
        self.assertEqual(len(_timers), 1, "stops instead of guessing")
        self.assertTrue(any("couldn't find Add to Playlist" in m and "Ashley" in m for m in _messages))

    def test_menu_that_never_opened_changes_nothing(self):
        module = _make_module()
        module.script_addFocusedSongToFavoriteSongs2(None)
        # Focus is still on the song: no menu opened.
        _timers[0].func()
        self.assertFalse(self.sidebar_fav.action_called)
        self.assertTrue(any("couldn't find Add to Playlist" in m for m in _messages))


class TestMenu(unittest.TestCase):
    """The Apple Music Helper menu: every command, each with its shortcut."""

    def setUp(self):
        _messages.clear()
        _timers.clear()
        self._original_show = apple_music._show_menu
        sys.modules["api"]._foreground = FakeObj("Apple Music")
        sys.modules["api"]._focus = None

    def tearDown(self):
        apple_music._show_menu = self._original_show

    @staticmethod
    def _gesture_for(shortcut):
        keys = (
            shortcut.replace("Right Arrow", "right").replace("Left Arrow", "left")
            .replace("Up Arrow", "up").replace("Down Arrow", "down")
        )
        parts = keys.split("+")
        return "kb:" + "+".join(["NVDA"] + [p.lower() for p in parts[1:]])

    def test_every_item_runs_a_real_script_and_shows_its_real_shortcut(self):
        for text, shortcut, name in apple_music.MENU_ITEMS:
            func = getattr(apple_music.AppModule, "script_" + name, None)
            self.assertIsNotNone(func, f"menu item {text!r} has no script")
            self.assertEqual(
                func._script_gesture, self._gesture_for(shortcut),
                f"menu item {text!r} shows the wrong shortcut",
            )

    def test_menu_has_every_command_except_itself(self):
        in_menu = {"script_" + name for _t, _s, name in apple_music.MENU_ITEMS}
        all_scripts = {
            n for n in dir(apple_music.AppModule)
            if n.startswith("script_") and callable(getattr(apple_music.AppModule, n))
        }
        self.assertEqual(all_scripts - in_menu, {"script_showMenu"})

    def _open(self, module, pick=None):
        shown = {}

        def fake_show(title, labels, on_choice):
            shown["title"] = title
            shown["labels"] = list(labels)
            if pick is not None:
                on_choice(pick)
            return True

        apple_music._show_menu = fake_show
        module.script_showMenu(None)
        return shown

    def test_menu_is_called_apple_music_helper_and_labels_name_shortcuts(self):
        shown = self._open(_make_module())
        self.assertEqual(shown["title"], "Apple Music Helper")
        self.assertIn("&S: Skip this song and hear the next one (NVDA+Control+K)", shown["labels"])
        self.assertIn("Go to Favorite Songs 2 (NVDA+Control+F)", shown["labels"])
        self.assertIn("Auto play next song, now off (NVDA+Control+Shift+N)", shown["labels"])

    def test_ashleys_letters(self):
        self.assertEqual(apple_music.MENU_LETTERS, {
            "announceNowPlaying": "W", "playPause": "P", "nextSong": "N",
            "skipSong": "S", "fastForward": "F", "rewind": "R",
            "saveBookmark": "B", "downloadFocusedSong": "D",
            "addFocusedSongToFavoriteSongs2": "A", "toggleVoice": "V",
        })

    def test_letters_are_unique_and_belong_to_menu_items(self):
        letters = list(apple_music.MENU_LETTERS.values())
        self.assertEqual(len(letters), len(set(letters)), "two commands share a letter")
        names = {name for _t, _s, name in apple_music.MENU_ITEMS}
        for name in apple_music.MENU_LETTERS:
            self.assertIn(name, names)

    def test_lettered_items_come_first_and_read_as_letter_then_command(self):
        shown = self._open(_make_module())
        count = len(apple_music.MENU_LETTERS)
        for label in shown["labels"][:count]:
            self.assertRegex(label, r"^&[A-Z]: ")
        for label in shown["labels"][count:]:
            self.assertNotRegex(label, r"^&[A-Z]: ")
        self.assertEqual(shown["labels"][0], "&W: What is playing (NVDA+Control+W)")
        self.assertIn("&A: Add this song to Favorite Songs 2 (NVDA+Control+A)", shown["labels"])

    def test_ampersand_in_playlist_name_is_not_a_letter_key(self):
        module = _make_module()
        module._playlist = "Rock & Roll"
        shown = self._open(module)
        self.assertIn("Go to Rock && Roll (NVDA+Control+F)", shown["labels"])

    def test_picking_a_lettered_item_runs_that_command(self):
        index = [n for _t, _s, n in apple_music.MENU_ITEMS].index("toggleVoice")
        module = _make_module()
        called = []
        module.script_toggleVoice = lambda gesture: called.append(gesture)
        self._open(module, pick=index)
        _timers[0].func()
        self.assertEqual(called, [None])

    def test_labels_follow_chosen_playlist_and_auto_play(self):
        module = _make_module()
        module._playlist = "Albanian Lex"
        module.script_toggleAutoPlay(None)
        shown = self._open(module)
        self.assertIn("Play Albanian Lex from the start (NVDA+Alt+G)", shown["labels"])
        self.assertIn("Auto play next song, now on (NVDA+Control+Shift+N)", shown["labels"])

    def test_choosing_an_item_runs_it_after_apple_music_is_back(self):
        index = [n for _t, _s, n in apple_music.MENU_ITEMS].index("showShortcuts")
        module = _make_module()
        self._open(module, pick=index)
        self.assertEqual(_messages, [], "nothing runs while the menu is still closing")
        self.assertEqual(len(_timers), 1)
        _timers[0].func()
        self.assertTrue(any("here are your shortcuts" in m for m in _messages))

    def test_menu_that_cannot_open_says_so(self):
        apple_music._show_menu = lambda title, labels, on_choice: False
        _make_module().script_showMenu(None)
        self.assertTrue(any("couldn't open the Apple Music Helper menu" in m for m in _messages))


class TestSkipAndAutoPlay(unittest.TestCase):
    def setUp(self):
        _messages.clear()
        _timers.clear()
        sys.modules["keyboardHandler"].KeyboardInputGesture.sent_names.clear()
        self.next_button = FakeObj("Next")
        self.transport = FakeObj("Pause")
        self.remaining = FakeObj("-0:03")
        self.window = FakeObj(
            "Song A - Artist A", [self.transport, self.remaining, self.next_button]
        )
        sys.modules["api"]._foreground = self.window
        sys.modules["api"]._focus = None

    def _tick(self, module):
        module._watch_tick()

    def test_skip_presses_next_then_announces_new_song(self):
        module = _make_module()
        module.script_skipSong(None)
        self.assertTrue(self.next_button.action_called)
        self.assertTrue(any("skipping that one" in m and "Ashley" in m for m in _messages))
        self.assertEqual(len(_timers), 1, "new song is announced after a short wait")
        self.window.name = "Song B - Artist B"
        _messages.clear()
        _timers[0].func()
        self.assertEqual(_messages, ["Ashley, now playing Song B by Artist B."])

    def test_skip_falls_back_to_media_key(self):
        self.window.children = []
        _make_module().script_skipSong(None)
        self.assertIn(
            "mediaNextTrack", sys.modules["keyboardHandler"].KeyboardInputGesture.sent_names
        )

    def test_skip_with_auto_play_on_does_not_announce_twice(self):
        module = _make_module()
        module.script_toggleAutoPlay(None)
        _timers.clear()
        _messages.clear()
        module.script_skipSong(None)
        self.assertEqual(len(_messages), 1)
        self.assertEqual(_timers, [], "the watcher announces the new song, not the skip")

    def test_toggle_auto_play_on_and_off(self):
        module = _make_module()
        module.script_toggleAutoPlay(None)
        self.assertTrue(module._auto.enabled)
        self.assertTrue(any("auto play next song is on" in m and "Ashley" in m for m in _messages))
        self.assertEqual(len(_timers), 1)
        _messages.clear()
        module.script_toggleAutoPlay(None)
        self.assertFalse(module._auto.enabled)
        self.assertTrue(any("auto play next song is off" in m for m in _messages))
        self.assertTrue(_timers[0].stopped, "turning it off must cancel the timer")

    def test_watcher_presses_next_when_song_ends_and_music_stops(self):
        module = _make_module()
        module.script_toggleAutoPlay(None)
        _messages.clear()
        self._tick(module)  # playing, 3 seconds left
        self.assertFalse(self.next_button.action_called)
        self.transport.name = "Play"  # song ended, playback stopped
        self.remaining.name = "-0:00"
        self._tick(module)
        self.assertFalse(self.next_button.action_called, "needs two stopped looks in a row")
        self._tick(module)
        self.assertTrue(self.next_button.action_called)
        self.assertEqual(_messages, [], "pressing next is silent; the new song is announced")

    def test_watcher_announces_new_song_once(self):
        module = _make_module()
        module.script_toggleAutoPlay(None)
        _messages.clear()
        self._tick(module)
        self.window.name = "Song B - Artist B"
        self._tick(module)
        self._tick(module)
        self.assertEqual(_messages, ["Ashley, now playing Song B by Artist B."])

    def test_watcher_does_not_press_next_after_ashley_stops(self):
        module = _make_module()
        module.script_toggleAutoPlay(None)
        self._tick(module)
        module.script_stop(None)
        self.transport.name = "Play"
        self._tick(module)
        self._tick(module)
        self._tick(module)
        self.assertFalse(self.next_button.action_called)

    def test_watcher_does_not_press_next_on_pause_mid_song(self):
        module = _make_module()
        module.script_toggleAutoPlay(None)
        self.remaining.name = "-2:10"
        self._tick(module)
        self.transport.name = "Play"
        for _ in range(4):
            self._tick(module)
        self.assertFalse(self.next_button.action_called)

    def test_watcher_says_so_when_time_left_is_not_readable(self):
        module = _make_module()
        self.window.children = [self.transport, self.next_button]
        module.script_toggleAutoPlay(None)
        _messages.clear()
        for _ in range(6):
            self._tick(module)
        warnings = [m for m in _messages if "how much time is left" in m]
        self.assertEqual(len(warnings), 1, "warn once, not every time")
        self.transport.name = "Play"
        for _ in range(4):
            self._tick(module)
        self.assertFalse(self.next_button.action_called)

    def test_watcher_keeps_running_and_never_raises(self):
        module = _make_module()
        module.script_toggleAutoPlay(None)
        sys.modules["api"]._foreground = None
        before = len(_timers)
        module._watch_tick()
        self.assertEqual(len(_timers), before + 1, "next look is still scheduled")

    def test_terminate_cancels_timer(self):
        module = _make_module()
        module.script_toggleAutoPlay(None)
        module.terminate()
        self.assertTrue(_timers[-1].stopped)
        self.assertFalse(module._auto.enabled)


class TestBookmark(unittest.TestCase):
    """Bookmark the song Ashley is on, then go back to it later."""

    def setUp(self):
        import tempfile

        _messages.clear()
        _timers.clear()
        sys.modules["keyboardHandler"].KeyboardInputGesture.sent_names.clear()
        # Never touch Ashley's real NVDA settings folder in tests.
        self._tmp = tempfile.TemporaryDirectory()
        self._original_settings_file = apple_music._settings_file
        tmp = self._tmp.name
        apple_music._settings_file = lambda name: str(Path(tmp) / "appleMusicHelper" / name)
        self.fav2 = FakeObj("Favorite Songs 2")
        self.sidebar = FakeObj("Playlists", [self.fav2])
        sys.modules["api"]._focus = None

    def tearDown(self):
        apple_music._settings_file = self._original_settings_file
        self._tmp.cleanup()

    def _window(self, title, rows=()):
        window = FakeObj(title, [self.sidebar, FakeObj("Songs", list(rows))])
        sys.modules["api"]._foreground = window
        return window

    def _run_waits(self):
        while _timers:
            _timers.pop(0).func()

    def test_save_bookmarks_what_is_playing(self):
        self._window("One Track Mind - Naïka")
        module = _make_module()
        module.script_saveBookmark(None)
        self.assertTrue(any(
            "bookmarked One Track Mind by Naïka in Favorite Songs 2" in m and "Ashley" in m
            for m in _messages
        ))
        saved = apple_music._read_bookmarks()
        self.assertEqual(saved["favorite songs 2"]["song"], "One Track Mind - Naïka")

    def test_save_with_nothing_playing_says_so_and_saves_nothing(self):
        self._window("Apple Music")
        _make_module().script_saveBookmark(None)
        self.assertTrue(any("can't tell which song you're on" in m for m in _messages))
        self.assertEqual(apple_music._read_bookmarks(), {})

    def test_resume_with_no_bookmark_says_how_to_make_one(self):
        self._window("Apple Music")
        _make_module().script_resumeBookmark(None)
        self.assertTrue(any("haven't bookmarked a song in Favorite Songs 2" in m for m in _messages))

    def test_resume_opens_playlist_then_plays_the_bookmarked_song(self):
        self._window("One Track Mind - Naïka")
        module = _make_module()
        module.script_saveBookmark(None)
        # Later: something else is playing, and the playlist shows its rows.
        other = FakeObj("Imagine, John Legend")
        wanted = FakeObj("One Track Mind, Naïka, 3:12")
        self._window("Imagine - John Legend", [other, wanted])
        _messages.clear()
        module.script_resumeBookmark(None)
        self.assertTrue(self.fav2.action_called, "opens the playlist first")
        self.assertEqual(_messages, [], "waits for the playlist to open before looking")
        self._run_waits()
        self.assertTrue(wanted.focused)
        self.assertFalse(other.focused)
        self.assertIn("enter", sys.modules["keyboardHandler"].KeyboardInputGesture.sent_names)
        self.assertTrue(any(
            "picking up Favorite Songs 2 where you left off, with One Track Mind by Naïka" in m
            for m in _messages
        ))

    def test_resume_skips_the_now_playing_bar(self):
        self._window("One Track Mind - Naïka")
        module = _make_module()
        module.script_saveBookmark(None)
        bar = FakeObj("Now Playing: One Track Mind - Naïka")
        row = FakeObj("One Track Mind, Naïka")
        self._window("One Track Mind - Naïka", [bar, row])
        module.script_resumeBookmark(None)
        self._run_waits()
        self.assertTrue(row.focused)
        self.assertFalse(bar.focused)

    def test_resume_when_song_is_not_on_screen_says_so_plainly(self):
        self._window("One Track Mind - Naïka")
        module = _make_module()
        module.script_saveBookmark(None)
        self._window("Apple Music", [FakeObj("Imagine, John Legend")])
        _messages.clear()
        module.script_resumeBookmark(None)
        self._run_waits()
        self.assertTrue(any("couldn't find One Track Mind by Naïka on the screen" in m for m in _messages))
        self.assertNotIn("enter", sys.modules["keyboardHandler"].KeyboardInputGesture.sent_names)

    def test_each_playlist_keeps_its_own_bookmark(self):
        albanian = FakeObj("Albanian Lex")
        self.sidebar.children.append(albanian)
        self._window("Song A - Artist A")
        module = _make_module()
        module.script_saveBookmark(None)
        module._playlist = "Albanian Lex"
        self._window("Song B - Artist B")
        module.script_saveBookmark(None)
        saved = apple_music._read_bookmarks()
        self.assertEqual(saved["favorite songs 2"]["song"], "Song A - Artist A")
        self.assertEqual(saved["albanian lex"]["song"], "Song B - Artist B")


class TestPlayFromStartToggle(unittest.TestCase):
    """Play from the start on: NVDA+Alt+G plays from song 1. Off: from the bookmark."""

    def setUp(self):
        import tempfile

        _messages.clear()
        _timers.clear()
        sys.modules["keyboardHandler"].KeyboardInputGesture.sent_names.clear()
        self._tmp = tempfile.TemporaryDirectory()
        self._original_settings_file = apple_music._settings_file
        tmp = self._tmp.name
        apple_music._settings_file = lambda name: str(Path(tmp) / "appleMusicHelper" / name)
        self.fav2 = FakeObj("Favorite Songs 2")
        self.play = FakeObj("Play")
        self.row = FakeObj("One Track Mind, Naïka, 3:12")
        self.window = FakeObj(
            "One Track Mind - Naïka",
            [FakeObj("Playlists", [self.fav2]), self.play, FakeObj("Songs", [self.row])],
        )
        sys.modules["api"]._foreground = self.window
        sys.modules["api"]._focus = None

    def tearDown(self):
        apple_music._settings_file = self._original_settings_file
        self._tmp.cleanup()

    def _run_waits(self):
        while _timers:
            _timers.pop(0).func()

    def test_on_by_default_and_plays_from_the_first_song(self):
        self.assertTrue(apple_music._play_from_start_on())
        _make_module().script_playFavoriteSongs2FromStart(None)
        self.assertTrue(self.play.action_called)
        self.assertTrue(any("playing Favorite Songs 2 from the beginning" in m for m in _messages))

    def test_toggle_switches_off_and_on_and_is_remembered(self):
        module = _make_module()
        module.script_togglePlayFromStart(None)
        self.assertFalse(apple_music._play_from_start_on())
        self.assertTrue(any("Play from the start is off" in m and "Ashley" in m for m in _messages))
        # A new module, like after NVDA restarts, still sees it off.
        self.assertFalse(apple_music._play_from_start_on())
        _messages.clear()
        _make_module().script_togglePlayFromStart(None)
        self.assertTrue(apple_music._play_from_start_on())
        self.assertTrue(any("Play from the start is on" in m for m in _messages))

    def test_off_picks_up_at_the_bookmark(self):
        module = _make_module()
        module.script_saveBookmark(None)
        module.script_togglePlayFromStart(None)
        _messages.clear()
        module.script_playFavoriteSongs2FromStart(None)
        self._run_waits()
        self.assertFalse(self.play.action_called, "must not start from song 1")
        self.assertTrue(self.row.focused)
        self.assertTrue(any("picking up Favorite Songs 2 where you left off" in m for m in _messages))

    def test_off_with_no_bookmark_starts_from_the_beginning_and_says_so(self):
        module = _make_module()
        module.script_togglePlayFromStart(None)
        _messages.clear()
        module.script_playFavoriteSongs2FromStart(None)
        self.assertTrue(self.play.action_called)
        self.assertTrue(any("haven't bookmarked a song in Favorite Songs 2 yet" in m for m in _messages))

    def test_menu_says_which_way_it_is_set(self):
        module = _make_module()
        labels = module._menu_labels()
        self.assertIn("Play Favorite Songs 2 from the start (NVDA+Alt+G)", labels)
        self.assertIn("Play from the start of the playlist, now on (NVDA+Alt+Shift+G)", labels)
        module.script_togglePlayFromStart(None)
        labels = module._menu_labels()
        self.assertIn("Play Favorite Songs 2 from where I left off (NVDA+Alt+G)", labels)
        self.assertIn("Play from the start of the playlist, now off (NVDA+Alt+Shift+G)", labels)


if __name__ == "__main__":
    unittest.main()
