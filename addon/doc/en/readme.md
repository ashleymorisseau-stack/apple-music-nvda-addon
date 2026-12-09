# Apple Music Helper

Apple Music Helper makes Apple Music for Windows easier to use with NVDA.

## Install

1. Find the file apple-music-helper-1.0.0.nvda-addon on your PC.
2. Press Enter on it.
3. NVDA will ask if you want to install the add-on. Choose Yes.
4. Restart NVDA when NVDA asks.
5. Open Apple Music. The add-on only works while Apple Music is the active window. When Apple Music opens, you will hear: "Hi Ashley, it's good to see you. Apple Music Helper is ready. Ask me to play Favorite Songs 2, or press NVDA plus Control plus H to hear your shortcuts."

To remove it later, open NVDA, go to Tools, then Add-on Store, find Apple Music Helper, and remove it.

## Shortcuts — the full list

The same letter means the same job in this add-on and in the wxPython companion app, wherever NVDA or Apple Music do not already use that key. Known clashes are listed below, not hidden.

- Library: NVDA plus Control plus L
- Playlists: NVDA plus Control plus P
- Go to Favorite Songs 2: NVDA plus Control plus F
- Play Favorite Songs 2, from the start or from where you left off: NVDA plus Alt plus G
- Turn Play from the start on or off: NVDA plus Alt plus Shift plus G
- Choose a playlist from a list: NVDA plus Alt plus P
- Open the Apple Music Helper menu: NVDA plus Alt plus A
- Search: NVDA plus Control plus S
- List playlists: NVDA plus Control plus Shift plus L
- What is playing: NVDA plus Control plus W
- Play or Pause: NVDA plus Control plus Space
- Stop: NVDA plus Control plus T
- Next song: NVDA plus Control plus Right Arrow
- Previous song: NVDA plus Control plus Left Arrow
- Fast forward 10 seconds: NVDA plus Control plus Shift plus Right Arrow
- Rewind 10 seconds: NVDA plus Control plus Shift plus Left Arrow
- Add this song to Favorite Songs 2: NVDA plus Control plus A
- Download this song: NVDA plus Control plus D
- Download Favorite Songs 2, the whole playlist: NVDA plus Control plus Shift plus D
- Hear these shortcuts: NVDA plus Control plus H
- Voice, switch between Christina and NVDA text: NVDA plus Control plus Shift plus V
- Sync Library help: NVDA plus Control plus Shift plus H

## Voice — Christina

Christina's Fish Audio voice is wired in. You heard her sample
first, and said to wire it in. When the Fish Audio key file is
in the add-on folder, Christina speaks every message once. When
it is missing, NVDA reads the same message once instead. It is
never spoken twice, and it is never Microsoft David.

To hear Christina, put the Fish Audio API key in a plain text
file called fish_audio_key.txt, one line, just the key, in the
add-on's appModules folder on your PC. To switch her off again,
press NVDA plus Control plus Shift plus V. Press it again to
switch her back on.

## What it says — examples

Everything is spoken to you by name, in full sentences:

- "Hi Ashley, it's good to see you. Apple Music Helper is ready."
- "Got it, playing Favorite Songs 2 from the beginning for you, Ashley."
- "Got it, Ashley, I've added One Track Mind by Naïka to Favorite Songs 2 for you."
- "Okay Ashley, I'm downloading Favorite Songs 2 for you — that's the whole playlist, 609 songs."
- "Ashley, we're halfway there — 300 songs done, about 5 minutes left."
- "Ashley, all done — I've finished downloading Favorite Songs 2 for you."
- "Ashley, I'm sorry, that download didn't work — it was One Track Mind by Naïka. Want me to try it again?"
- "Ashley, I'm sorry, I couldn't find Favorite Songs 2. Can you check that Sync Library is turned on?"

## Known shortcut clashes

- NVDA plus Control plus S (Search) is also NVDA's Select Synthesizer / Speech settings shortcut. Inside Apple Music, this add-on wins and you get Search. Outside Apple Music, NVDA plus Control plus S still opens NVDA's settings.
- NVDA plus Control plus F (Favorite Songs 2) is also NVDA's Find shortcut in browse mode. Inside Apple Music, this add-on wins and you get Favorite Songs 2.
- The menu (NVDA plus Alt plus A), Choose a playlist (NVDA plus Alt plus P) and Play the playlist (NVDA plus Alt plus G) use NVDA plus Alt, because other add-ons take their first keys before Apple Music Helper sees them: NVDA Extension Global Plugin uses NVDA plus Control plus Shift plus M and P, and Role Play Audio uses NVDA plus Shift plus G.
- Play or Pause uses NVDA plus Control plus Space, not NVDA plus Control plus P, because Control plus P is Playlists.
- List playlists uses NVDA plus Control plus Shift plus L, because Control plus L is Library.
- NVDA plus Control plus A (Add this song) and NVDA plus Control plus Right / Left Arrow (Next / Previous) can clash with select-all and word navigation in a text box. They work when Apple Music's song list is in focus, not while you are typing.
- Fast Forward and Rewind use NVDA plus Control plus Shift plus Right / Left Arrow. Apple Music moves only a few seconds per arrow press, so the add-on presses the arrow twice, as a best effort for about 10 seconds, and says the new position if it can read it. The exact step may vary.

## Downloads

- Download Favorite Songs 2 downloads the whole playlist, with one press. It announces the total first if Apple Music shows it, then starts. It does not ask again.
- Download this song downloads the song that is focused or playing. It says the song name and artist first.
- Downloads stay inside Apple Music for offline listening. They are not MP3 files you can copy elsewhere.
- While a whole-playlist download runs, you will hear a beep that rises as it progresses, and progress only at sensible intervals, in different words, for example "Ashley, we're halfway there — 300 songs done, about 5 minutes left." If Apple Music does not show a song count, a size, or a time left, the add-on says so plainly instead of guessing.

## Sync Library

If your playlists do not show up, Sync Library is probably off. This add-on cannot turn it on for you. To find it:

1. In Apple Music, press Alt plus M, choose Settings.
2. Choose General.
3. Press Tab until you hear Sync Library, and press Space to check it.

If you cannot find it by tabbing, ask someone to help, or wait for help. Your playlists will not show until Sync Library is on.

## Label fixes

If Apple Music shows a button NVDA just reads as "button", or a pane with no name, the add-on gives it a name from its parent control, for example "Now Playing button". It only renames controls with no usable name. It never announces focus changes, and never takes focus away from where you are working unless you pressed a jump button.

## Known limits

- Version 1 cannot force Sync Library on, and cannot see your PC.
- Apple Music may name its controls differently in a new version. If a shortcut says it cannot find something, tell Muse what NVDA actually said, and the add-on can be fixed.
- The add-on works inside Apple Music only. The separate wxPython companion window, main_wx.py, is a quick-navigation window that sits next to Apple Music; it does not replace this add-on.
- No in-app hearing on Ashley's PC has been confirmed yet. Everything here was tested on Linux with fake NVDA objects, not in Apple Music on her PC.
