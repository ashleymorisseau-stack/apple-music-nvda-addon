# Apple Music Helper — NVDA add-on + wxPython companion app

For Ashley, who uses NVDA on her PC. Apple Music for Windows is
AppleMusic.exe. This project has two parts that work together:

1. **NVDA add-on** (`addon/`, built as `apple-music-helper-1.0.0.nvda-addon`)
   — shortcuts that work inside Apple Music.
2. **wxPython companion app** (`main_wx.py`) — a quick-navigation
   window with big clearly-labelled buttons in Tab order, plus a
   read-only log NVDA reads. It does **not** replace the add-on.

Public repository: https://github.com/ashleymorisseau-stack/apple-music-nvda-addon
Do **not** claim it works on Ashley's
PC — no in-app hearing on her PC has been confirmed.

## The one shortcut list

The same letter means the same job in both places, wherever NVDA
or Apple Music do not already use that key.

| Job | wx app | NVDA add-on |
|---|---|---|
| Go to Library | Alt+L | NVDA+Ctrl+L |
| Go to Playlists | Alt+P | NVDA+Ctrl+P |
| Go to Favorite Songs 2 | Alt+F | NVDA+Ctrl+F |
| Play Favorite Songs 2 (from the start, or from the bookmark if Play from the start is off) | Alt+G | NVDA+Alt+G |
| Turn Play from the start on or off | — | NVDA+Alt+Shift+G |
| Choose a playlist from a list | — | NVDA+Alt+P |
| Apple Music Helper menu | — | NVDA+Alt+A |
| Go to Search | Alt+S | NVDA+Ctrl+S |
| List playlists | — (use Go to Playlists) | NVDA+Ctrl+Shift+L |
| Search for a song to add | Alt+E | — (use Search) |
| Add this song to Favorite Songs 2 | Alt+A | NVDA+Ctrl+A |
| What's Playing | Alt+W | NVDA+Ctrl+W |
| Play / Pause | Alt+Space | NVDA+Ctrl+Space |
| Stop | Alt+T | NVDA+Ctrl+T |
| Next Song | Alt+N, or Ctrl+Right | NVDA+Ctrl+Down Arrow |
| Previous Song | Alt+B, or Ctrl+Left | NVDA+Ctrl+Up Arrow |
| Fast Forward 10 seconds | Alt+Right, or Ctrl+Shift+Right | NVDA+Ctrl+Right Arrow |
| Rewind 10 seconds | Alt+Left, or Ctrl+Shift+Left | NVDA+Ctrl+Left Arrow |
| Download this song | Alt+D | NVDA+Ctrl+D |
| Download Favorite Songs 2 (whole playlist) | Alt+Shift+D | NVDA+Ctrl+Shift+D |
| Hear these shortcuts | Alt+H | NVDA+Ctrl+H |
| Voice: switch between Christina and NVDA text | Alt+V | NVDA+Ctrl+Shift+V |
| Sync Library help | — (in the add-on) | NVDA+Ctrl+Shift+H |
| Quit the wx app | Alt+Q | — |
| Open Apple Music | Alt+O | — |

### Known shortcut clashes (not hidden)

- **NVDA+Ctrl+S (Search)** is also NVDA's Select Synthesizer / Speech
  settings shortcut. Inside Apple Music the add-on wins; outside
  Apple Music it still opens NVDA's settings.
- **NVDA+Ctrl+F (Favorite Songs 2)** is also NVDA's Find shortcut in
  browse mode. Inside Apple Music the add-on wins.
- **The menu, Choose a playlist and Play the playlist use NVDA+Alt**
  (A, P and G). Other add-ons' global plugins get keys before an app
  module does: NVDA Extension Global Plugin uses NVDA+Ctrl+Shift+M and
  NVDA+Ctrl+Shift+P, and Role Play Audio uses NVDA+Shift+G, so the old
  keys never reached Apple Music Helper.
- **Play / Pause uses NVDA+Ctrl+Space**, not NVDA+Ctrl+P, because
  Ctrl+P is Playlists.
- **List playlists uses NVDA+Ctrl+Shift+L**, because Ctrl+L is Library.
- **NVDA+Ctrl+A, Ctrl+Right / Ctrl+Left** can clash with select-all
  and word navigation in a text box. They work when Apple Music's
  song list is in focus, not while typing.
- **NVDA+Ctrl+V (without Shift) is NVDA's Voice settings.** The
  add-on's voice switch is NVDA+Ctrl+Shift+V, with Shift, so it
  does not clash with NVDA's own voice settings.
- **Fast Forward / Rewind:** Apple Music moves only a few seconds
  per arrow press, so both parts press the arrow twice, as a best
  effort for about 10 seconds, and say the new position if it can
  be read. The exact step may vary.
- **Apple Music's own shortcuts:** Ctrl+Right / Ctrl+Left are
  Apple Music's Next / Previous, which is why the wx app uses them
  for the same job.

## Voice — Christina

Ashley heard Christina's Fish Audio voice first, in the sample
`christina-greeting-sample.mp3` (about 6 seconds, in the project
folder), and said to wire it in. So Christina is the helper's
voice, wired in (`voice.py`, Fish Audio model
`03f3d46500014d31b9c87eea2bbe460e`, title "Christina").

- When `fish_audio_key.txt` is in the same folder, every
  conversational message is spoken once in Christina's voice:
  the greeting, play, download progress, and errors addressed
  to Ashley by name.
- When the key file is missing, or Fish Audio does not answer,
  the same message is spoken once by NVDA (in the add-on) or
  left as log text (in the wx app). It is never spoken twice.
- **Never Microsoft David. Never System.Speech, never SAPI,
  never any Windows voice.** There is no Windows-voice code
  anywhere in this project.
- To hear Christina, put the Fish Audio API key in a plain text
  file called `fish_audio_key.txt`, one line, just the key, in
  each folder that needs it:
  1. the folder with `main_wx.py`, for the wx app, and
  2. the add-on's `appModules` folder on her PC, for the NVDA
     add-on (after installing it, that folder is inside NVDA's
     add-ons folder, under `appleMusicHelper/appModules/`).
  That file is never pushed to GitHub, and the key is never
  printed or logged.
- To switch Christina off again, press the Voice button in the
  wx app (Alt+V) or NVDA+Ctrl+Shift+V in Apple Music, or write
  `none` in `voice_choice.txt` in the same folder. Press it
  again to switch Christina back on. The choice is saved in
  `voice_choice.txt`, one line: `christina` or `none`.

## Install

### NVDA add-on

1. Find `apple-music-helper-1.0.0.nvda-addon` on your PC.
2. Press Enter on it.
3. NVDA asks if you want to install it — choose Yes.
4. Restart NVDA when NVDA asks.
5. Open Apple Music. The add-on only works while Apple Music is
   the active window.

### wxPython companion app

Install wxPython once on the PC:

```
pip install wxPython
```

Then double-click `main_wx.py`. Tab through the buttons and press
Enter, or press the Alt shortcut on a button. Focus stays on the
button you pressed. The log is at the end — Tab to it to hear what
happened.

Greeting on open, in the log: "Hi Ashley, it's good to see you.
Ask me to play Favorite Songs 2, or press Alt+F."

## What it says — exact message examples

Everything is conversational, by name, in full sentences. No
code-like labels such as "Download complete: 609".

- "Hi Ashley, it's good to see you. Ask me to play Favorite Songs 2, or press Alt+F."
- "Got it, playing Favorite Songs 2 from the beginning for you, Ashley."
- "Got it, Ashley, I've added One Track Mind by Naïka to Favorite Songs 2 for you."
- "Okay Ashley, I'm downloading Favorite Songs 2 for you — that's the whole playlist, 609 songs."
- "Ashley, we're halfway there — 300 songs done, about 5 minutes left."
- "Ashley, all done — I've finished downloading Favorite Songs 2 for you."
- "Ashley, I'm sorry, that download didn't work — it was One Track Mind by Naïka. Want me to try it again?"
- "Ashley, I'm sorry, I couldn't find Favorite Songs 2. Can you check that Sync Library is turned on?"
- "Okay Ashley, I found 2 songs for One Track Mind. Arrow through the results, then choose the one you want."
- "Ashley, choose a song from the search results first. I won't add the first result by itself."

Progress updates are only spoken/logged at sensible intervals
(first report, then every quarter, then done), and the wording
varies by milestone ("we're just getting started", "we're getting
there", "we're halfway there", "we're almost there"), so a download
does not repeat the same long sentence over and over.

## Download flow

**Whole playlist is the main flow.** "Download Favorite Songs 2"
(Alt+Shift+D in the wx app, NVDA+Ctrl+Shift+D in the add-on)
downloads the whole playlist with **one press**. It announces the
total first if Apple Music shows it ("that's the whole playlist,
609 songs"), then starts. It does **not** ask again — Ashley
already chose the whole thing.

"Download this song" (Alt+D / NVDA+Ctrl+D) is secondary. It says
the exact song name and artist first, then downloads that one song.

**Progress beeps:** while a whole-playlist download runs, a beep
sounds that rises as it progresses (about 400 Hz at the start,
rising to about 1000 Hz at the end, in the wx app via `winsound`,
in the add-on via NVDA `tones.beep`). Progress is spoken/logged
in plain words: what is downloading, how many songs done out of
how many total, how many gigabytes downloaded out of the total
size, and how long is left. **Nothing is invented:** if Apple
Music does not expose a song count, a size, or a time left, the
app says so plainly — "the song count is not shown",
"the size is not shown", "time left is not shown" — instead of
guessing.

**Errors** are addressed to Ashley by name, for example:
"Ashley, I'm sorry, the download failed — Favorite Songs 2 didn't
download. Want me to try it again?" and "Ashley, there was an
error downloading One Track Mind by Naïka."

**Important limit:** Apple Music downloads are for offline
listening inside Apple Music. They are **not** MP3 files she can
copy elsewhere. Both parts trigger Apple Music's own Download,
and say so the first time a download starts.

**No download starts without her pressing the button** for that
specific song / playlist. Nothing downloads automatically.

## Add a song to Favorite Songs 2

wx app: type or paste the song name in the "Song name to add to
Favorite Songs 2" box, press "Search for song (Alt+E)", arrow
through the results list — each item reads "song name, by artist"
— then press "Add this song to Favorite Songs 2 (Alt+A)".
**Nothing is added unless she chooses it from the results.**
The first result is never auto-added.

NVDA add-on: focus or play a song, then NVDA+Ctrl+A. It opens
the song's menu, chooses Add to Playlist, then Favorite Songs 2,
and says what it added — or says plainly what to do by hand if
it cannot.

## Tab order (wx app)

Top to bottom: Go to Library, Go to Playlists, Go to Favorite
Songs 2, Play Favorite Songs 2 from the Start, Go to Search,
song-name text box, Search for song, search results list,
Add this song, Play / Pause, Stop, Next Song, Previous Song,
Fast Forward 10 Seconds, Rewind 10 Seconds, What's Playing,
Download Favorite Songs 2, Download this song, Shortcuts,
Voice (switch between Christina and NVDA text), Quit,
Open Apple Music, Log (read-only). No control is reachable
only by mouse.

## NVDA accessibility checklist

Checked here (Linux, with fake NVDA / wx objects — see tests):

- [x] Every wx control has a clear spoken label; no unlabeled
      buttons, text boxes, lists, or checkboxes. Every button
      label says exactly what it does, including its shortcut.
- [x] Tab order is logical, top to bottom, Library first; the
      test walks the window's controls in Tab order and asserts
      the order and every label.
- [x] Focus stays on the button pressed; the log is read-only
      and Tab-reachable at the end; focus is never lost on a
      blank pane.
- [x] The song-results list is a real list NVDA can arrow
      through, each item reading "song name, by artist".
- [x] No colour-only, icon-only, or position-only information.
      No "click here" / "right here" wording. No control that
      only works by routing the mouse.
- [x] Every NVDA script speaks a short conversational result
      via `ui.message`, including failures.
- [x] The add-on never announces focus changes, and never takes
      focus away unless Ashley pressed a jump button.
- [x] Label overlay: controls NVDA would read as just "button"
      or "pane", or with no name, are given a name from their
      parent control (for example "Now Playing button"). Only
      controls with no usable name are renamed.
- [x] Every button press in the wx app writes a log line; the
      test presses every button and checks.
- [x] Christina's Fish Audio voice is wired in (she heard the
      sample and said to wire it in). Every message is spoken
      once in her voice when her key file is present, otherwise
      once by NVDA / as log text. Never Microsoft David, never
      System.Speech, never the same message twice. The Voice
      button (Alt+V) and NVDA+Ctrl+Shift+V switch her off and on.

Still needs Ashley to try on her PC (NVDA's actual announcements
can only be confirmed there):

- [ ] What NVDA actually says for each Apple Music control, and
      whether any control is still read as just "button" or "pane".
- [ ] Whether Favorite Songs 2 appears in the sidebar, and
      whether Sync Library can be found in Settings > General.
- [ ] Whether Play Favorite Songs 2 from the Start plays from
      the first song, and whether Fast Forward / Rewind move
      about 10 seconds.
- [ ] Whether downloads start, beep, report progress, and finish
      in Apple Music, and what Apple Music shows while they run.
- [ ] Whether Christina's voice speaks on her PC, and what
      happens when her key file is missing (NVDA should read
      the same message once, and never Microsoft David).
- [ ] Whether the greeting, shortcuts list, and log are read
      clearly by NVDA on her PC.

## Known limits

- Version 1 cannot force Sync Library on, and cannot see her PC.
- Apple Music may name its controls differently in a new version.
  If a shortcut says it cannot find something, tell Muse what
  NVDA actually said, and the add-on can be fixed.
- Search / add / download via UIA are best-effort: Apple Music
  does not reliably expose search results, a song count, a size,
  or download progress via UIA. When a value is not exposed, the
  app says so instead of inventing it.
- Fast Forward / Rewind are best-effort, about 10 seconds per
  press, as described above.
- No in-app hearing on Ashley's PC has been confirmed yet.

## Build and test

```
python build.py
python -m unittest discover -s tests -v
```

`build.py` (stdlib only) validates `addon/manifest.ini`,
py-compiles the Python, and zips `addon/` into
`apple-music-helper-1.0.0.nvda-addon` in the project root.

## Files

- `voice.py` — Christina's Fish Audio voice (shared by both parts; build.py copies it into `addon/appModules/voice.py`)
- `christina-greeting-sample.mp3` — hear-first sample of Christina (about 6 seconds); listen before turning her on
- `addon/manifest.ini` — add-on name `appleMusicHelper`, version 1.0.0
- `addon/appModules/applemusic.py` — NVDA AppModule, 22 scripts. The file name must be all lowercase: NVDA looks for `applemusic` when AppleMusic.exe is in front.
- `addon/doc/en/readme.md` — NVDA-readable add-on readme
- `main_wx.py` — wxPython companion app, 20 buttons
- `build.py` — build script
- `tests/test_addon.py`, `tests/test_main_wx.py`, `tests/test_voice.py` — tests
