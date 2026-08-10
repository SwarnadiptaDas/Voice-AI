"""
Simple push-to-talk microphone recorder. Press Enter to start recording,
press Enter again to stop. This is v1 (deliberately simple so it's easy
to get running in PyCharm). Swap for real VAD-based auto turn-taking
(Silero VAD) once the core pipeline works — see README 'Next steps'.
"""

import threading
import numpy as np
import sounddevice as sd

from config import SAMPLE_RATE, CHANNELS


def record_on_enter() -> np.ndarray:
    print("\nPress Enter to start recording...")
    input()
    print("Recording... press Enter again to stop.")

    frames = []
    stop_event = threading.Event()

    def callback(indata, frame_count, time_info, status):
        frames.append(indata.copy())

    stream = sd.InputStream(
        samplerate=SAMPLE_RATE, channels=CHANNELS, dtype="float32", callback=callback
    )
    stream.start()

    def wait_for_enter():
        input()
        stop_event.set()

    t = threading.Thread(target=wait_for_enter, daemon=True)
    t.start()
    stop_event.wait()

    stream.stop()
    stream.close()

    if not frames:
        return np.array([], dtype="float32")

    audio = np.concatenate(frames, axis=0).flatten()
    return audio
