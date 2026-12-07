#!/usr/bin/env python3
"""Tests for autoplay.py, the shared auto-play-next logic."""
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("autoplay", ROOT / "autoplay.py")
autoplay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(autoplay)


class TestParseRemaining(unittest.TestCase):
    def test_time_left_forms(self):
        self.assertEqual(autoplay.parse_remaining_seconds("-0:03"), 3)
        self.assertEqual(autoplay.parse_remaining_seconds("-1:12"), 72)
        self.assertEqual(autoplay.parse_remaining_seconds(" -10:05 "), 605)
        self.assertEqual(autoplay.parse_remaining_seconds("-1:02:03"), 3723)
        self.assertEqual(autoplay.parse_remaining_seconds("\u22121:12"), 72)

    def test_elapsed_time_and_other_text_are_not_time_left(self):
        for text in ("1:12", "0:03", "Play", "", "-", "-abc", "-1:xx", None, 5):
            self.assertIsNone(autoplay.parse_remaining_seconds(text), repr(text))


class TestAutoAdvance(unittest.TestCase):
    def _on(self):
        auto = autoplay.AutoAdvance()
        auto.enable()
        return auto

    def test_does_nothing_when_off(self):
        auto = autoplay.AutoAdvance()
        self.assertEqual(auto.update("Song A", False, 0), [])

    def test_first_song_is_not_announced_but_changes_are(self):
        auto = self._on()
        self.assertEqual(auto.update("Song A", True, 100), [])
        self.assertEqual(auto.update("Song A", True, 90), [])
        self.assertEqual(auto.update("Song B", True, 200), [("announce", "Song B")])

    def test_presses_next_once_after_song_ends_and_music_stops(self):
        auto = self._on()
        auto.update("Song A", True, 3)
        self.assertEqual(auto.update("Song A", False, 0), [])
        self.assertEqual(auto.update("Song A", False, 0), [("next",)])
        # Still stopped (for example, end of the playlist): no second press.
        for _ in range(5):
            self.assertEqual(auto.update("Song A", False, 0), [])

    def test_can_press_next_again_after_music_plays_again(self):
        auto = self._on()
        auto.update("Song A", True, 3)
        auto.update("Song A", False, 0)
        self.assertEqual(auto.update("Song A", False, 0), [("next",)])
        auto.update("Song B", True, 200)
        auto.update("Song B", True, 4)
        auto.update("Song B", False, 0)
        self.assertEqual(auto.update("Song B", False, 0), [("next",)])

    def test_pause_in_the_middle_is_left_alone(self):
        auto = self._on()
        auto.update("Song A", True, 120)
        for _ in range(6):
            self.assertEqual(auto.update("Song A", False, 120), [])

    def test_stop_by_ashley_is_left_alone_until_music_plays_again(self):
        auto = self._on()
        auto.update("Song A", True, 3)
        auto.note_user_stop()
        for _ in range(4):
            self.assertEqual(auto.update("Song A", False, 0), [])

    def test_unknown_play_state_does_nothing(self):
        auto = self._on()
        auto.update("Song A", True, 3)
        for _ in range(4):
            self.assertEqual(auto.update("Song A", None, None), [])

    def test_never_presses_next_when_time_left_is_not_shown_and_warns_once(self):
        auto = self._on()
        actions = []
        for _ in range(10):
            actions += auto.update("Song A", True, None)
        self.assertEqual(actions, [("warn_unreadable",)])
        for _ in range(4):
            self.assertEqual(auto.update("Song A", False, None), [])

    def test_near_end_does_not_carry_over_to_the_next_song(self):
        auto = self._on()
        auto.update("Song A", True, 3)
        auto.update("Song B", True, 200)
        for _ in range(4):
            self.assertEqual(auto.update("Song B", False, 200), [])

    def test_disable_turns_it_off(self):
        auto = self._on()
        auto.disable()
        self.assertFalse(auto.enabled)
        self.assertEqual(auto.update("Song A", True, 3), [])


if __name__ == "__main__":
    unittest.main()
