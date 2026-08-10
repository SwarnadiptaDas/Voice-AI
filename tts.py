"""
Text-to-speech using pyttsx3 — offline, free, works on Windows/macOS/Linux
out of the box (no model downloads). Swap this module out for Piper TTS
later if you want a more natural-sounding voice for your demo video.
"""

import os
import tempfile

import pyttsx3

_engine = pyttsx3.init()
_engine.setProperty("rate", 175)


def speak(text: str) -> None:
    """Speak out loud on the machine running this code. Used by the CLI
    (main.py). Don't use this from the web server — see synthesize_to_wav_bytes."""
    if not text:
        return
    _engine.say(text)
    _engine.runAndWait()


def synthesize_to_wav_bytes(text: str) -> bytes:
    """Render text to speech and return WAV bytes, for the web backend to
    send back to the browser (instead of playing on the server itself)."""
    if not text:
        return b""

    fd, path = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    try:
        _engine.save_to_file(text, path)
        _engine.runAndWait()
        with open(path, "rb") as f:
            return f.read()
    finally:
        if os.path.exists(path):
            os.remove(path)
