#!/usr/bin/env python3
"""Tests for main_wx.py (wxPython companion app).

Stubs wx if it is not installed, then imports the real main_wx and
checks the button list, Tab order, the controller's log behaviour,
and the NVDA-reading self-check: walk the wx window's controls in
Tab order, assert every control has a non-empty label/name, assert
Tab order matches the intended order, and assert every button press
writes a log line. Uses a fake Windows backend so no real Apple
Music or keystrokes are needed.
Run:  python -m unittest discover -s tests -v
"""
import importlib.util
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "main_wx.py"

# --- wx stub (only if real wxPython is not installed) ----------------------
try:
    import wx  # noqa: F401
    _WX_REAL = True
except Exception:
    _WX_REAL = False
    wx = types.ModuleType("wx")

    class _Control:
        def __init__(self, parent=None, *args, **kwargs):
            self.parent = parent
            self.label = kwargs.get("label", "")
            self.choices = list(kwargs.get("choices", []))
            self._value = kwargs.get("value", "")
            self._text = []
            self._selection = -1
            self.handlers = {}
            self.closed = False
            self.title = kwargs.get("title", "")

        def Bind(self, event, handler=None, id=None, **kwargs):
            self.handlers[event] = handler

        def SetSizer(self, sizer):
            pass

        def Add(self, *args, **kwargs):
            pass

        def SetAcceleratorTable(self, table):
            self.accelerator_table = table

        def Show(self):
            pass

        def Close(self):
            self.closed = True

        def AppendText(self, text):
            self._text.append(text)

        def GetText(self):
            return "".join(self._text)

        def GetValue(self):
            return self._value

        def SetValue(self, value):
            self._value = value

        def GetSelection(self):
            return self._selection

        def SetSelection(self, index):
            self._selection = index

        def GetString(self, index):
            return self.choices[index]

        def Set(self, choices):
            self.choices = list(choices)

        def GetLabel(self):
            return self.label

    for _name in ("App", "Frame", "Panel", "BoxSizer", "Button", "TextCtrl",
                  "StaticText", "ListBox", "AcceleratorEntry", "AcceleratorTable"):
        setattr(wx, _name, _Control)
    wx.EVT_BUTTON = "EVT_BUTTON"
    wx.EVT_MENU = "EVT_MENU"
    wx.ACCEL_ALT = 1
    wx.ACCEL_CTRL = 2
    wx.ACCEL_SHIFT = 4
    wx.WXK_RIGHT = 1001
    wx.WXK_LEFT = 1002
    wx.WXK_SPACE = 1003
    wx.TE_MULTILINE = 1
    wx.TE_READONLY = 2
    wx.ALL = 1
    wx.EXPAND = 2
    wx.VERTICAL = 3
    sys.modules["wx"] = wx

spec = importlib.util.spec_from_file_location("main_wx", MODULE_PATH)
main_wx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(main_wx)


class FakeBackend:
    """Fake Windows backend: records calls, returns canned results."""

    def __init__(self, running=True, focus_ok=True, found=None, media_ok=True,
                 open_ok=True, seek_ok=True, add_ok=True, download_ok=True,
                 now_playing=True, song_count=609):
        self.running = running
        self.focus_ok = focus_ok
        self.found = set(found or [])
        self.media_ok = media_ok
        self.open_ok = open_ok
        self.seek_ok = seek_ok
        self.add_ok = add_ok
        self.download_ok = download_ok
        self.now_playing = now_playing
        self.song_count = song_count
        self.calls = []
        self.search_results = [
            {"name": "One Track Mind", "artist": "Naïka"},
            {"name": "Imagine", "artist": "John Legend"},
        ]

    def is_running(self):
        self.calls.append("is_running")
        return self.running

    def focus(self):
        self.calls.append("focus")
        return self.focus_ok

    def open_app(self):
        self.calls.append("open_app")
        return self.open_ok

    def find_and_activate(self, wanted):
        self.calls.append(f"find_and_activate:{wanted}")
        return wanted in self.found

    def send_media_key(self, vk_code):
        self.calls.append(f"send_media_key:{vk_code}")
        return self.media_ok

    def send_arrow_key(self, vk_code):
        self.calls.append(f"send_arrow_key:{vk_code}")
        return self.media_ok

    def get_now_playing(self):
        self.calls.append("get_now_playing")
        if self.now_playing:
            return {"name": "One Track Mind", "artist": "Naïka"}
        return None

    def get_playlist_info(self, playlist_name):
        self.calls.append(f"get_playlist_info:{playlist_name}")
        if self.song_count:
            return {"song_count": self.song_count, "total_gb": 4.3}
        return None

    def play_from_start(self, playlist_name):
        self.calls.append(f"play_from_start:{playlist_name}")
        return playlist_name in self.found

    def stop_playback(self):
        self.calls.append("stop_playback")
        return self.media_ok

    def seek_by(self, delta_seconds):
        self.calls.append(f"seek_by:{delta_seconds}")
        if self.seek_ok:
            return (True, "0:10")
        return (False, None)

    def search(self, query):
        self.calls.append(f"search:{query}")
        return list(self.search_results)

    def add_to_playlist(self, song, playlist_name):
        self.calls.append(f"add_to_playlist:{song}:{playlist_name}")
        return self.add_ok

    def download_song(self, song, progress_callback=None):
        self.calls.append(f"download_song:{song}")
        return self.download_ok

    def download_playlist(self, playlist_name, progress_callback=None):
        self.calls.append(f"download_playlist:{playlist_name}")
        if progress_callback is not None:
            # Simulated progress: start, halfway, done.
            progress_callback(120, 609, 2.1, 4.3, 10)
            progress_callback(300, 609, 2.1, 4.3, 5)
            progress_callback(609, 609, 4.3, 4.3, 0)
        return self.download_ok


EXPECTED_TAB_ORDER = [
    "library", "playlists", "favorites2", "play_favorites2_start", "search",
    "text:Song name to add to Favorite Songs 2, type the song name, or paste it",
    "search_song",
    "list:Search results, song name, by artist. Arrow through the results",
    "add_song",
    "play_pause", "stop", "next", "previous", "fast_forward", "rewind", "now_playing",
    "download_favorites2", "download_song",
    "shortcuts", "voice", "quit", "open",
    "log:Log, read-only",
]


class TestButtons(unittest.TestCase):
    def test_twenty_buttons(self):
        self.assertEqual(len(main_wx.BUTTONS), 20)

    def test_button_keys_labels_shortcuts_unique(self):
        keys = [b["key"] for b in main_wx.BUTTONS]
        labels = [b["label"] for b in main_wx.BUTTONS]
        shortcuts = [b["shortcut"] for b in main_wx.BUTTONS]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(len(labels), len(set(labels)))
        self.assertEqual(len(shortcuts), len(set(shortcuts)))
        for button in main_wx.BUTTONS:
            self.assertIn(button["shortcut"], button["label"])
            self.assertNotIn("click here", button["label"].lower())
            self.assertNotIn("right here", button["label"].lower())

    def test_expected_buttons_in_tab_order(self):
        self.assertEqual(
            [b["key"] for b in main_wx.BUTTONS],
            ["library", "playlists", "favorites2", "play_favorites2_start", "search",
             "search_song", "add_song", "play_pause", "stop", "next", "previous",
             "fast_forward", "rewind", "now_playing", "download_song",
             "download_favorites2", "shortcuts", "voice", "quit", "open"],
        )

    def test_main_frame_defined_when_wx_available(self):
        self.assertTrue(hasattr(main_wx, "MainFrame"))


class TestNVDAReading(unittest.TestCase):
    """Self-check: walk the wx window's controls in Tab order."""

    def _make_frame(self):
        backend = FakeBackend(found={"Library", "Playlists", "Favorite Songs 2", "Search", "Now Playing"})
        # voice_module=False: no real Fish Audio voice in frame
        # tests, so a Voice-button press cannot write a
        # voice_choice.txt file into the project folder.
        controller = main_wx.AppleMusicController(backend=backend, voice_module=False)
        frame = main_wx.MainFrame(controller=controller)
        return frame, controller, backend

    def test_greeting_on_open(self):
        frame, _, _ = self._make_frame()
        text = frame.log_box.GetText()
        self.assertIn("Hi Ashley, it's good to see you", text)
        self.assertIn("press Alt+F", text)

    def test_tab_order_matches_intended_order(self):
        frame, _, _ = self._make_frame()
        actual = []
        for entry in frame.tab_order:
            if entry["kind"] == "button":
                actual.append(entry["key"])
            else:
                actual.append(f"{entry['kind']}:{entry['label']}")
        self.assertEqual(actual, EXPECTED_TAB_ORDER)

    def test_every_control_has_non_empty_label(self):
        frame, _, _ = self._make_frame()
        self.assertTrue(frame.tab_order)
        for entry in frame.tab_order:
            self.assertTrue(entry.get("label"), f"unlabeled control: {entry}")

    def test_every_button_press_writes_a_log_line(self):
        frame, controller, _ = self._make_frame()
        for button in main_wx.BUTTONS:
            before = len(controller.log_lines)
            # Use the frame's own button handler where it exists.
            handler = frame._button_handler(button["key"])
            if button["key"] == "search_song":
                frame.search_text.SetValue("One Track Mind")
                frame._on_search_song(None)
            elif button["key"] == "add_song":
                frame.search_text.SetValue("One Track Mind")
                frame._on_search_song(None)
                frame.results_list.SetSelection(0)
                frame._on_add_song(None)
            elif button["key"] == "download_song":
                frame._on_download_song(None)
            elif button["key"] == "quit":
                handler(None)
            else:
                handler(None)
            self.assertGreater(len(controller.log_lines), before,
                               f"button {button['key']} wrote no log line")
            self.assertTrue(any("Ashley" in line for line in controller.log_lines[before:]),
                            f"button {button['key']} log did not address Ashley")

    def test_results_list_reads_song_name_by_artist(self):
        frame, _, _ = self._make_frame()
        frame.search_text.SetValue("One Track Mind")
        frame._on_search_song(None)
        self.assertEqual(frame.results_list.choices[0], "One Track Mind by Naïka")
        self.assertEqual(frame.results_list.choices[1], "Imagine by John Legend")


class TestController(unittest.TestCase):
    def test_go_to_favorite_songs_2_success(self):
        backend = FakeBackend(found={"Favorite Songs 2"})
        controller = main_wx.AppleMusicController(backend=backend)
        self.assertTrue(controller.go_to_favorite_songs_2())
        self.assertIn("Got it, Ashley, opening Favorite Songs 2 for you.", controller.log_lines)

    def test_play_favorite_songs_2_from_start(self):
        backend = FakeBackend(found={"Favorite Songs 2"})
        controller = main_wx.AppleMusicController(backend=backend)
        self.assertTrue(controller.play_favorite_songs_2_from_start())
        self.assertIn("Got it, playing Favorite Songs 2 from the beginning for you, Ashley.", controller.log_lines)

    def test_stop_and_fast_forward_and_rewind(self):
        backend = FakeBackend()
        controller = main_wx.AppleMusicController(backend=backend)
        self.assertTrue(controller.stop())
        self.assertIn("Okay Ashley, I've stopped that for you.", controller.log_lines)
        self.assertTrue(controller.fast_forward())
        self.assertTrue(any("fast forwarding 10 seconds" in line for line in controller.log_lines))
        self.assertTrue(controller.rewind())
        self.assertTrue(any("rewinding 10 seconds" in line for line in controller.log_lines))

    def test_play_pause_when_not_running_logs_and_sends_nothing(self):
        backend = FakeBackend(running=False)
        controller = main_wx.AppleMusicController(backend=backend)
        self.assertFalse(controller.play_pause())
        self.assertTrue(any("isn't running" in line for line in controller.log_lines))
        self.assertFalse(any("send_media_key" in c for c in backend.calls))

    def test_search_does_not_auto_add(self):
        backend = FakeBackend()
        controller = main_wx.AppleMusicController(backend=backend)
        results = controller.search_songs("One Track Mind")
        self.assertEqual(len(results), 2)
        self.assertFalse(any("Added" in line for line in controller.log_lines))
        self.assertFalse(controller.add_song_to_favorites2(None))
        self.assertTrue(any("choose a song" in line for line in controller.log_lines))
        self.assertTrue(controller.add_song_to_favorites2(results[0]))
        self.assertIn("Got it, Ashley, I've added One Track Mind by Naïka to Favorite Songs 2 for you.", controller.log_lines)

    def test_download_whole_playlist_is_main_flow(self):
        beeps = []
        backend = FakeBackend()
        controller = main_wx.AppleMusicController(backend=backend, beep_func=lambda f, d: beeps.append(f))
        self.assertTrue(controller.download_favorite_songs_2())
        text = " ".join(controller.log_lines)
        self.assertIn("Okay Ashley, I'm downloading Favorite Songs 2 for you — that's the whole playlist, 609 songs.", text)
        self.assertIn("Ashley, we're halfway there — 300 of 609 songs, 2.1 of 4.3 gigabytes, about 5 minutes left.", text)
        self.assertIn("Ashley, all done — I've finished downloading Favorite Songs 2 for you.", text)
        self.assertTrue(beeps, "download progress must beep")
        self.assertEqual(beeps, sorted(beeps), "beeps must rise with progress")

    def test_download_progress_is_throttled_not_repeated(self):
        controller = main_wx.AppleMusicController(backend=FakeBackend(), beep_func=lambda f, d: None)
        for done in (10, 20, 30, 40, 50):
            controller._download_progress(done, 609, 0.1, 4.3, 10)
        # Small steps must not each produce a log line.
        progress_lines = [line for line in controller.log_lines if "downloading Favorite Songs 2" in line and "we're" in line]
        self.assertLessEqual(len(progress_lines), 2)

    def test_download_this_song_is_secondary_and_names_song(self):
        backend = FakeBackend()
        controller = main_wx.AppleMusicController(backend=backend)
        self.assertTrue(controller.download_this_song({"name": "One Track Mind", "artist": "Naïka"}))
        text = " ".join(controller.log_lines)
        self.assertIn("Okay Ashley, I'm downloading One Track Mind by Naïka for you.", text)
        self.assertIn("Ashley, all done, I've finished downloading One Track Mind by Naïka for you.", text)

    def test_download_failure_addresses_ashley_by_name(self):
        backend = FakeBackend(download_ok=False)
        controller = main_wx.AppleMusicController(backend=backend)
        self.assertFalse(controller.download_this_song({"name": "One Track Mind", "artist": "Naïka"}))
        self.assertTrue(any("Ashley, I'm sorry, that download didn't work — it was One Track Mind by Naïka" in line for line in controller.log_lines))

    def test_show_shortcuts(self):
        controller = main_wx.AppleMusicController(backend=FakeBackend())
        text = controller.show_shortcuts()
        self.assertIn("Hi Ashley, here are your shortcuts", text)
        for word in ("Library", "Playlists", "Favorite Songs 2", "Stop", "Download"):
            self.assertIn(word, text)

    def test_run_action_unknown_key(self):
        controller = main_wx.AppleMusicController(backend=FakeBackend())
        self.assertFalse(controller.run_action("nope"))
        self.assertTrue(any("don't know that action" in line for line in controller.log_lines))


class FakeVoice:
    """Fake Christina voice: records what it was asked to speak."""

    def __init__(self, name="christina", key_present=True):
        self.name = name
        self._key_present = key_present
        self.spoken = []

    def get_selected_voice_name(self):
        return self.name

    def set_selected_voice(self, name):
        self.name = name
        return True

    def key_file_present(self):
        return self._key_present

    def speak_with_fish_audio(self, text):
        self.spoken.append(text)
        return True


class TestVoice(unittest.TestCase):
    def test_log_speaks_once_in_christina_and_keeps_log_line(self):
        fake = FakeVoice()
        controller = main_wx.AppleMusicController(
            backend=FakeBackend(), voice_module=fake
        )
        controller.log("Hi Ashley, it's good to see you.")
        self.assertEqual(fake.spoken, ["Hi Ashley, it's good to see you."])
        self.assertIn("Hi Ashley, it's good to see you.", controller.log_lines)

    def test_toggle_voice_switches_christina_off_and_on(self):
        fake = FakeVoice()
        controller = main_wx.AppleMusicController(
            backend=FakeBackend(), voice_module=fake
        )
        self.assertTrue(controller.toggle_voice())
        self.assertEqual(fake.name, "none")
        self.assertTrue(any("NVDA text only" in line for line in controller.log_lines))
        self.assertTrue(controller.toggle_voice())
        self.assertEqual(fake.name, "christina")
        self.assertTrue(any("Christina" in line for line in controller.log_lines))

    def test_voice_status_says_key_missing_plainly(self):
        fake = FakeVoice(key_present=False)
        controller = main_wx.AppleMusicController(
            backend=FakeBackend(), voice_module=fake
        )
        self.assertIn("fish_audio_key.txt", controller.voice_status_text())

    def test_no_microsoft_david_in_wx_app(self):
        text = Path(__file__).resolve().parents[1].joinpath("main_wx.py").read_text(
            encoding="utf-8"
        )
        for term in ("system.speech", "sapi", "spvoice", "david"):
            for line in text.splitlines():
                if term in line.lower():
                    self.assertIn(
                        "never", line.lower(),
                        f"{term} mentioned without 'never': {line}",
                    )


if __name__ == "__main__":
    unittest.main()
