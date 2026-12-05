#!/usr/bin/env python3
"""Tests for voice.py (Christina's Fish Audio voice).

Christina is wired in after Ashley heard the sample and said to
wire it in. Tests use a temporary folder for the key / choice
files and fake request / play functions, so they never need a
real key or network.
Run:  python -m unittest discover -s tests -v
"""
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "voice.py"

spec = importlib.util.spec_from_file_location("apple_music_voice", MODULE_PATH)
voice = importlib.util.module_from_spec(spec)
spec.loader.exec_module(voice)


class TestChristinaWiredIn(unittest.TestCase):
    def test_christina_model_id_and_title(self):
        self.assertEqual(
            voice.VOICES["christina"]["reference_id"],
            "03f3d46500014d31b9c87eea2bbe460e",
        )
        self.assertEqual(voice.VOICES["christina"]["title"], "Christina")

    def test_default_voice_is_christina(self):
        self.assertEqual(voice.DEFAULT_VOICE_NAME, "christina")
        with tempfile.TemporaryDirectory() as tmp:
            # No choice file at all: Christina is the default.
            self.assertEqual(
                voice.get_selected_voice_name(
                    choice_file=str(Path(tmp) / "voice_choice.txt")
                ),
                "christina",
            )

    def test_choice_file_can_turn_christina_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            choice = str(Path(tmp) / "voice_choice.txt")
            self.assertTrue(voice.set_selected_voice("none", choice_file=choice))
            self.assertEqual(voice.get_selected_voice_name(choice_file=choice), "none")
            self.assertTrue(voice.set_selected_voice("christina", choice_file=choice))
            self.assertEqual(
                voice.get_selected_voice_name(choice_file=choice), "christina"
            )

    def test_unknown_choice_name_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            choice = str(Path(tmp) / "voice_choice.txt")
            self.assertFalse(voice.set_selected_voice("david", choice_file=choice))
            self.assertFalse(voice.set_selected_voice("microsoft", choice_file=choice))
            self.assertEqual(
                voice.get_selected_voice_name(choice_file=choice), "christina"
            )

    def test_no_microsoft_david_anywhere_in_voice_code(self):
        text = MODULE_PATH.read_text(encoding="utf-8")
        # David must not be a voice choice.
        self.assertNotIn("david", voice.VOICES)
        # No Windows-voice mechanism: the words System.Speech,
        # SAPI, SpVoice and David may only appear in a "never" rule.
        for term in ("system.speech", "sapi", "spvoice", "david"):
            for line in text.splitlines():
                if term in line.lower():
                    self.assertIn(
                        "never", line.lower(),
                        f"{term} mentioned without 'never': {line}",
                    )

    def test_sample_file_exists(self):
        sample = ROOT / "christina-greeting-sample.mp3"
        self.assertTrue(sample.is_file(), "hear-first sample is missing")
        self.assertGreater(sample.stat().st_size, 1000)


class TestSpeakWithFishAudio(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.key_file = str(Path(self.tmp.name) / "fish_audio_key.txt")
        self.choice_file = str(Path(self.tmp.name) / "voice_choice.txt")
        Path(self.key_file).write_text("fake-key-for-tests\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def _request(self, key, text, reference_id):
        self.assertEqual(key, "fake-key-for-tests")
        self.assertEqual(reference_id, "03f3d46500014d31b9c87eea2bbe460e")
        return b"fake-audio-bytes"

    def test_speaks_christina_when_key_present(self):
        played = []
        self.assertTrue(
            voice.speak_with_fish_audio(
                "Hi Ashley",
                key_file=self.key_file,
                choice_file=self.choice_file,
                request_func=self._request,
                play_func=lambda audio: played.append(audio) or True,
            )
        )
        self.assertEqual(played, [b"fake-audio-bytes"])

    def test_silent_when_key_file_missing(self):
        requested = []
        played = []
        self.assertFalse(
            voice.speak_with_fish_audio(
                "Hi Ashley",
                key_file=str(Path(self.tmp.name) / "no-such-key.txt"),
                choice_file=self.choice_file,
                request_func=lambda k, t, r: requested.append(t) or b"audio",
                play_func=lambda audio: played.append(audio) or True,
            )
        )
        self.assertEqual(requested, [], "must not call Fish Audio without a key")
        self.assertEqual(played, [])

    def test_silent_when_christina_turned_off(self):
        voice.set_selected_voice("none", choice_file=self.choice_file)
        requested = []
        self.assertFalse(
            voice.speak_with_fish_audio(
                "Hi Ashley",
                key_file=self.key_file,
                choice_file=self.choice_file,
                request_func=lambda k, t, r: requested.append(t) or b"audio",
                play_func=lambda audio: True,
            )
        )
        self.assertEqual(requested, [])

    def test_false_when_fish_audio_does_not_answer(self):
        self.assertFalse(
            voice.speak_with_fish_audio(
                "Hi Ashley",
                key_file=self.key_file,
                choice_file=self.choice_file,
                request_func=lambda k, t, r: None,
                play_func=lambda audio: True,
            )
        )

    def test_false_when_nothing_can_play(self):
        self.assertFalse(
            voice.speak_with_fish_audio(
                "Hi Ashley",
                key_file=self.key_file,
                choice_file=self.choice_file,
                request_func=self._request,
                play_func=lambda audio: False,
            )
        )

    def test_speak_once_uses_fish_audio_and_not_the_fallback(self):
        fallback = []
        result = voice.speak_once(
            "Hi Ashley",
            fallback_func=lambda t: fallback.append(t),
            key_file=self.key_file,
            choice_file=self.choice_file,
            request_func=self._request,
            play_func=lambda audio: True,
        )
        self.assertEqual(result, "fish")
        self.assertEqual(fallback, [], "must not speak the same message twice")

    def test_speak_once_falls_back_once_when_voice_fails(self):
        fallback = []
        result = voice.speak_once(
            "Hi Ashley",
            fallback_func=lambda t: fallback.append(t),
            key_file=self.key_file,
            choice_file=self.choice_file,
            request_func=lambda k, t, r: None,
            play_func=lambda audio: True,
        )
        self.assertEqual(result, "nvda")
        self.assertEqual(fallback, ["Hi Ashley"])


if __name__ == "__main__":
    unittest.main()
