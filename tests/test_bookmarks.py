#!/usr/bin/env python3
"""Tests for bookmarks.py, the shared remember-where-I-left-off logic."""
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("bookmarks", ROOT / "bookmarks.py")
bookmarks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bookmarks)


class TestStore(unittest.TestCase):
    def test_remember_and_recall_round_trip(self):
        data = bookmarks.remember({}, "Favorite Songs 2", "One Track Mind - Naïka", "2026-12-09T12:00:00")
        again = bookmarks.parse(bookmarks.dumps(data))
        entry = bookmarks.recall(again, "favorite songs 2")
        self.assertEqual(entry["song"], "One Track Mind - Naïka")
        self.assertEqual(entry["playlist"], "Favorite Songs 2")

    def test_one_bookmark_per_playlist_newest_wins(self):
        data = bookmarks.remember({}, "Favorite Songs 2", "Song A")
        data = bookmarks.remember(data, "Albanian Lex", "Song B")
        data = bookmarks.remember(data, "Favorite Songs 2", "Song C")
        self.assertEqual(bookmarks.recall(data, "Favorite Songs 2")["song"], "Song C")
        self.assertEqual(bookmarks.recall(data, "Albanian Lex")["song"], "Song B")

    def test_bad_file_means_no_bookmarks(self):
        for text in ("", "not json", "[]", '{"x": 5}', '{"x": {"playlist": "P", "song": ""}}', None):
            self.assertEqual(bookmarks.parse(text), {}, repr(text))
        self.assertIsNone(bookmarks.recall({}, "Favorite Songs 2"))


class TestMatching(unittest.TestCase):
    def test_song_and_artist_beats_song_only(self):
        rows = ["Imagine Dragons Radio", "Imagine, John Lennon, 3:03", "Imagine, John Legend, 3:12"]
        self.assertEqual(bookmarks.pick_row(rows, "Imagine - John Legend"), 2)

    def test_first_row_wins_a_tie(self):
        rows = ["Favorite Songs 2", "One Track Mind, Naïka", "One Track Mind, Naïka"]
        self.assertEqual(bookmarks.pick_row(rows, "One Track Mind by Naïka"), 1)

    def test_no_match(self):
        self.assertIsNone(bookmarks.pick_row(["Playlists", "Library"], "One Track Mind - Naïka"))
        self.assertIsNone(bookmarks.pick_row([], "One Track Mind"))
        self.assertEqual(bookmarks.match_score("", "One Track Mind"), 0)

    def test_split_song(self):
        self.assertEqual(bookmarks.split_song("A - B"), ("A", "B"))
        self.assertEqual(bookmarks.split_song("A by B"), ("A", "B"))
        self.assertEqual(bookmarks.split_song("A"), ("A", ""))


if __name__ == "__main__":
    unittest.main()
