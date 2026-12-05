"""Apple Music Helper - optional Fish Audio voice.

Christina's Fish Audio voice speaks the helper's conversational
messages (greeting, play, download progress, errors addressed to
Ashley by name). Ashley heard the hear-first sample first:
christina-greeting-sample.mp3 (about 6 seconds) in the project
folder. Then she said, "And you can wire it in there. Yeah." -
that is her confirmation. So Christina IS wired in here, as the
helper's voice:

- Default choice is "christina": when fish_audio_key.txt is
  present in this folder, messages are spoken in Christina's
  voice. No other voice is the default.
- The choice is stored in voice_choice.txt, next to this file,
  one line: "christina" or "none". Writing "none" there turns
  Christina off again. The Voice button in the wx app (Alt+V)
  and the add-on script (NVDA+Ctrl+Shift+V) switch between
  Christina and NVDA text only.
- The API key is NEVER in this file, in the code, or in logs.
  It lives only in fish_audio_key.txt, in this same folder on
  Ashley's PC, one line, just the key. That file is never pushed
  to GitHub. Never print the key, never log the key.
- Fallback is NVDA text / wx log text ONLY. Never Microsoft
  David. Never System.Speech, never SAPI, never any Windows
  voice. There is no Windows-voice code anywhere in this project.
- Never speak the same message twice: speak_once() speaks it
  once in Christina's voice if she is chosen and working,
  otherwise once via the fallback (NVDA ui.message).
  The wx app writes the log line as text (silent) and, if
  Christina is chosen, speaks it once with her voice.

How the key file works on the PC:
  1. In the folder with this file, make a plain text file
     called fish_audio_key.txt.
  2. Put the Fish Audio API key in it, on one line, nothing else.
  3. Save it. The program reads it from this folder only.
  4. If the file is missing, the program says so in text and
     keeps working with NVDA text / log text only.

For the NVDA add-on, this same file is copied into
addon/appModules/voice.py by build.py, so the add-on reads
fish_audio_key.txt and voice_choice.txt from the add-on's
appModules folder on her PC. For the wx app, it reads them
from the folder with main_wx.py.
"""

import json
import os
import tempfile
import urllib.error
import urllib.request

FISH_AUDIO_TTS_URL = "https://api.fish.audio/v1/tts"
FISH_AUDIO_MODEL = "s2.1-pro-free"
KEY_FILENAME = "fish_audio_key.txt"
CHOICE_FILENAME = "voice_choice.txt"

# Christina is the helper's voice, wired in after Ashley heard
# the sample and said to wire it in. VOICES lists the voices
# Ashley may choose from; "none" turns the Fish Audio voice off.
VOICES = {
    "christina": {
        "reference_id": "03f3d46500014d31b9c87eea2bbe460e",
        "title": "Christina",
        "description": "Christina, a Fish Audio voice. Hear-first sample: christina-greeting-sample.mp3.",
    },
}

DEFAULT_VOICE_NAME = "christina"


def _folder():
    return os.path.dirname(os.path.abspath(__file__))


def key_path(key_file=None):
    """Path of the key file in this same folder."""
    if key_file is not None:
        return key_file
    return os.path.join(_folder(), KEY_FILENAME)


def choice_path(choice_file=None):
    """Path of the voice-choice file in this same folder."""
    if choice_file is not None:
        return choice_file
    return os.path.join(_folder(), CHOICE_FILENAME)


def key_file_present(key_file=None):
    """True when a non-empty fish_audio_key.txt exists."""
    try:
        with open(key_path(key_file), "r", encoding="utf-8") as handle:
            return bool(handle.read().strip())
    except OSError:
        return False


def list_voices():
    """Names Ashley may choose, plus 'none' for NVDA text only."""
    return ["none"] + sorted(VOICES)


def get_selected_voice_name(choice_file=None):
    """The chosen voice name, or 'christina' (the wired-in default).

    Reads voice_choice.txt in this folder. Missing or empty
    content means 'christina'. Only an explicit "none" in the
    file turns Christina off - NVDA text only.
    """
    try:
        with open(choice_path(choice_file), "r", encoding="utf-8") as handle:
            name = handle.read().strip().lower()
    except OSError:
        return DEFAULT_VOICE_NAME
    if name == "none":
        return "none"
    if name in VOICES:
        return name
    return DEFAULT_VOICE_NAME


def set_selected_voice(name, choice_file=None):
    """Save the chosen voice name ('christina' or 'none').

    Returns True when saved, False when the name is not a choice.
    """
    if not isinstance(name, str):
        return False
    name = name.strip().lower()
    if name not in VOICES and name != "none":
        return False
    try:
        with open(choice_path(choice_file), "w", encoding="utf-8") as handle:
            handle.write(name + "\n")
    except OSError:
        return False
    return True


def voice_unavailable_reason(key_file=None, choice_file=None):
    """Plain-words reason the Fish Audio voice is off, or ''.

    Never includes the key. Used for the text-only fallback.
    """
    if get_selected_voice_name(choice_file) == "none":
        return (
            "Christina's voice is off: voice_choice.txt says 'none'. "
            "NVDA text still works."
        )
    if not key_file_present(key_file):
        return (
            "Fish Audio voice is off: fish_audio_key.txt is not "
            "in this folder yet. Text for NVDA still works."
        )
    return ""


def _read_key(key_file=None):
    """Read the key from fish_audio_key.txt, or return None.

    The key value itself is never printed or logged.
    """
    try:
        with open(key_path(key_file), "r", encoding="utf-8") as handle:
            key = handle.read().strip()
    except OSError:
        return None
    return key or None


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")


def _post_tts(key, text, reference_id, timeout=30):
    """POST one TTS request with a chosen voice. Returns audio bytes, or None.

    Sends reference_id so Fish Audio uses that voice model.
    Model header is s2.1-pro-free.
    """
    body = {
        "text": text,
        "format": "mp3",
        "chunk_length": 200,
        "normalize": True,
    }
    if reference_id:
        body["reference_id"] = reference_id
    request = urllib.request.Request(
        FISH_AUDIO_TTS_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + key,
            "Content-Type": "application/json",
            "Accept": "application/json",
            "model": FISH_AUDIO_MODEL,
        },
        method="POST",
    )
    opener = urllib.request.build_opener(_NoRedirect())
    try:
        with opener.open(request, timeout=timeout) as response:
            if response.status != 200:
                return None
            content_type = response.headers.get_content_type() or ""
            if "json" in content_type:
                return None
            return response.read()
    except (urllib.error.URLError, RuntimeError, OSError):
        return None


def _play_mp3_windows(path):
    """Play an MP3 file on Windows with the built-in winmm player.

    No extra program is needed. Returns True when it played.
    """
    try:
        import ctypes

        winmm = ctypes.windll.winmm
        alias = "apple_music_helper_voice"
        winmm.mciSendStringW("close " + alias, None, 0, None)
        opened = winmm.mciSendStringW(
            'open "' + path + '" alias ' + alias, None, 0, None
        )
        if opened != 0:
            return False
        try:
            played = winmm.mciSendStringW("play " + alias + " wait", None, 0, None)
            return played == 0
        finally:
            winmm.mciSendStringW("close " + alias, None, 0, None)
    except Exception:
        return False


def _play_mp3_bytes(audio_bytes, play_func=None):
    """Play MP3 audio bytes once. Returns True only when it played.

    play_func is for tests only: a function taking the audio bytes
    and returning True when it played. Otherwise pygame is tried
    first, then the built-in Windows winmm player. When neither
    can play, returns False so the caller falls back to NVDA
    text once - the message is never lost, and never spoken twice.
    """
    if play_func is not None:
        try:
            return bool(play_func(audio_bytes))
        except Exception:
            return False
    tmp = tempfile.NamedTemporaryFile(
        suffix=".mp3", prefix="apple-music-voice-", delete=False
    )
    try:
        tmp.write(audio_bytes)
        tmp.close()
        try:
            import pygame

            pygame.mixer.init()
            pygame.mixer.music.load(tmp.name)
            pygame.mixer.music.play()
            waited = 0.0
            step = 0.1
            while pygame.mixer.music.get_busy() and waited < 30.0:
                pygame.time.wait(int(step * 1000))
                waited += step
            pygame.mixer.music.stop()
            return True
        except Exception:
            pass
        if os.name == "nt":
            return _play_mp3_windows(tmp.name)
        return False
    finally:
        try:
            os.unlink(tmp.name)
        except OSError:
            pass


def speak_with_fish_audio(text, voice_name=None, key_file=None,
                          choice_file=None, request_func=None, play_func=None):
    """Speak text with the chosen Fish Audio voice. Returns bool.

    True only when the voice was actually heard (audio received
    and played). False when no voice is chosen, the key file is
    missing, there is no internet, Fish Audio does not answer, or
    nothing on this computer can play the audio - in which case
    the caller falls back to plain text for NVDA, once.

    voice_name defaults to the saved choice in voice_choice.txt.
    request_func is for tests only: a function taking
    (key, text, reference_id) and returning audio bytes or None,
    so tests never need a real key or network.
    play_func is for tests only: a function taking the audio
    bytes and returning True when it played.
    """
    if voice_name is None:
        voice_name = get_selected_voice_name(choice_file)
    voice = VOICES.get(voice_name) if isinstance(voice_name, str) else None
    if voice is None:
        return False
    key = _read_key(key_file)
    if not key:
        return False
    if request_func is not None:
        audio = request_func(key, text, voice["reference_id"])
    else:
        audio = _post_tts(key, text, voice["reference_id"])
    if not audio:
        return False
    return _play_mp3_bytes(audio, play_func=play_func)


def speak_once(text, fallback_func=None, **kwargs):
    """Speak text exactly once. Returns 'fish', 'nvda', or 'none'.

    Tries the chosen Fish Audio voice first. When it speaks,
    the fallback is NOT called. When the voice is off or fails,
    the fallback (NVDA ui.message in the add-on) is called once.
    When there is no fallback, returns 'none' and the caller
    keeps the text in the wx log instead.
    """
    try:
        if speak_with_fish_audio(text, **kwargs):
            return "fish"
    except Exception:
        pass
    if fallback_func is not None:
        try:
            fallback_func(text)
        except Exception:
            pass
        return "nvda"
    return "none"
