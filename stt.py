"""
Speech-to-text using faster-whisper. Runs fully locally/offline — no API
key needed. Model loads once and is reused across turns.
"""

import numpy as np
from faster_whisper import WhisperModel

from config import WHISPER_MODEL_SIZE, WHISPER_DEVICE, WHISPER_COMPUTE_TYPE

print(f"Loading Whisper model ({WHISPER_MODEL_SIZE})... this happens once.")
_model = WhisperModel(
    WHISPER_MODEL_SIZE, device=WHISPER_DEVICE, compute_type=WHISPER_COMPUTE_TYPE
)
print("Whisper model ready.")


def transcribe(audio: np.ndarray, sample_rate: int) -> str:
    """Transcribe a mono float32 numpy audio array to text (used by the CLI)."""
    segments, _ = _model.transcribe(audio, language="en", beam_size=5)
    text = " ".join(segment.text.strip() for segment in segments)
    return text.strip()


def transcribe_file(file_path: str) -> str:
    """Transcribe an audio file on disk to text (used by the web backend —
    faster-whisper decodes the file itself via PyAV, so any common format
    a browser records, e.g. webm/opus, works directly)."""
    segments, _ = _model.transcribe(file_path, language="en", beam_size=5)
    text = " ".join(segment.text.strip() for segment in segments)
    return text.strip()
