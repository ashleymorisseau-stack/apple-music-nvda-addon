#!/usr/bin/env python3
"""Tests for addon/appModules/AppleMusic.py.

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
MODULE_PATH = ROOT / "addon" / "appModules" / "AppleMusic.py"

_messages = []
_beeps = []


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


_install_stubs()

spec = importlib.util.spec_from_file_location("AppleMusic", MODULE_PATH)
apple_music = importlib.util.module_from_spec(spec)
spec.loader.exec_module(apple_music)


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
        sys.modules["api"]._foreground = None
        sys.modules["api"]._focus = None

    def test_class_exists(self):
        self.assertTrue(hasattr(apple_music, "AppModule"))
        self.assertTrue(issubclass(apple_music.AppModule, _FakeAppModule))

    def test_seventeen_scripts_registered_with_unique_gestures(self):
        expected = {
            "script_announceNowPlaying": "kb:NVDA+control+w",
            "script_jumpToSearch": "kb:NVDA+control+s",
            "script_jumpToPlaylists": "kb:NVDA+control+p",
            "script_listPlaylists": "kb:NVDA+control+shift+l",
            "script_goToFavoriteSongs2": "kb:NVDA+control+f",
            "script_playFavoriteSongs2FromStart": "kb:NVDA+shift+g",
            "script_playPause": "kb:NVDA+control+space",
            "script_stop": "kb:NVDA+control+t",
            "script_nextSong": "kb:NVDA+control+right",
            "script_previousSong": "kb:NVDA+control+left",
            "script_fastForward": "kb:NVDA+control+shift+right",
            "script_rewind": "kb:NVDA+control+shift+left",
            "script_addFocusedSongToFavoriteSongs2": "kb:NVDA+control+a",
            "script_downloadFocusedSong": "kb:NVDA+control+d",
            "script_downloadFavoriteSongs2": "kb:NVDA+control+shift+d",
            "script_showShortcuts": "kb:NVDA+control+h",
            "script_toggleVoice": "kb:NVDA+control+shift+v",
            "script_syncLibraryHint": "kb:NVDA+control+shift+h",
        }
        self.assertEqual(len(expected), 18)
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

    def test_speak_uses_christina_once_and_not_nvda(self):
        # Fake voice module: Christina speaks, so ui.message must
        # not also speak the same message.
        class _FakeVoice:
            def speak_once(self, text, fallback_func=None, **kwargs):
                return "fish"

            def get_selected_voice_name(self):
                return "christina"

            def set_selected_voice(self, name):
                return True

        original_voice = apple_music._voice
        apple_music._voice = _FakeVoice()
        try:
            fav = FakeObj("Favorite Songs 2")
            sys.modules["api"]._foreground = FakeObj("Apple Music", [fav])
            _make_module().script_goToFavoriteSongs2(None)
            self.assertEqual(_messages, [], "Christina spoke, so NVDA must not repeat it")
        finally:
            apple_music._voice = original_voice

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


if __name__ == "__main__":
    unittest.main()
