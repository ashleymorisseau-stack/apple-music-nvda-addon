# Next steps (where we stopped, Dec 9 2026, about 1:45 AM)

Read this first to pick up where Ashley and Kiro left off. Every
change so far is in this repo; nothing depends on remembering the chat.

## Done and working in the tests

- Add-on loads: app module is `addon/appModules/applemusic.py` (all lowercase,
  or NVDA never loads it for AppleMusic.exe).
- Manifest fixed (quoted description), installs on NVDA 2026.3.1.
- Christina's Fish Audio voice: key is built into the .nvda-addon package from
  `addon/appModules/fish_audio_key.txt`, which `.gitignore` keeps off GitHub.
- Choose a playlist from a list (NVDA+Ctrl+Shift+P). Go to, play from start,
  add to, download and share all use the chosen playlist (Favorite Songs 2 by default).
- Skip a song and hear the next one (NVDA+Ctrl+K).
- Auto play next song on/off (NVDA+Ctrl+Shift+N).
- Apple Music Helper menu with every command and its shortcut (NVDA+Ctrl+Shift+M).
- Add to playlist (NVDA+Ctrl+A) rewritten: waits for each menu to open and
  searches only inside that menu, never the sidebar.

## In progress: share a playlist by text (NVDA+Ctrl+Shift+E)

- Code is in `applemusic.py` and `sharing.py`. Steps: choose a friend from a
  list, then playlist menu > Share > Copy Link, then open a text in Phone Link
  with `sms:<number>?body=<message>`. Ashley presses Send herself.
- Friends list: `friends.txt` in NVDA's settings folder,
  `%APPDATA%\nvda\appleMusicHelper\friends.txt`, one line per friend:
  `Name, phone number`. Never in the repo, never in the package.
- **Do not add friends until Ashley says so.** She has named the seven friends
  she wants; ask her again rather than storing names here (public repo).
- Contacts: Ashley exported her iPhone contacts to iCloud Drive (Contacts >
  Lists > All Contacts > Export > Save to Files > iCloud Drive). It was still
  uploading. Look in `%USERPROFILE%\iCloudDrive` for a new `.vcf` file.
  Phone Link's own contacts copy is encrypted (AesGcm1); do not try to read it.
- Still to do: `tests/test_sharing.py` and share tests in `tests/test_addon.py`
  (the fake `api` needs `copyToClip` / `getClipData`), then build and install.
- Not confirmed on Ashley's PC: the exact Share / Copy Link menu names in the
  Apple Music Windows app, and whether Phone Link fills in the message body.

## Next feature: bookmarks

Ashley wants quick shortcuts to favorite songs, albums and playlists:
one key to save the focused item, one key to open a bookmark list
(Enter goes to it, Delete removes it), also in the Helper menu, saved
outside the add-on folder so updates keep them. Check NVDA's user guide
for free keys before choosing them.

## Also not done

- Song count for a playlist (`playlistinfo.py` exists, nothing uses it yet).
- wx companion app: only partly updated for the new playlist features.
- Christina's voice blocks NVDA while she fetches and speaks; move it to a
  background thread.

## How to check everything

```
python -m unittest discover -s tests -p "test_a*.py"
python build.py
```
