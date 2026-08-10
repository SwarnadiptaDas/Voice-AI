"""
Entry point. Ties everything together into a voice conversation loop:

    mic audio -> faster-whisper (STT) -> LangGraph agent (reasoning + tools)
    -> pyttsx3 (TTS) -> speaker

Run this file directly (in PyCharm: right-click -> Run 'main').
"""

from config import SAMPLE_RATE
from audio_io import record_on_enter
from stt import transcribe
from agent import run_agent
from tts import speak


def main():
    print("=" * 60)
    print("Voice Agent — say 'exit' or 'quit' to stop")
    print("=" * 60)

    thread_id = "cli-session"

    while True:
        audio = record_on_enter()
        if audio.size == 0:
            print("No audio captured, try again.")
            continue

        print("Transcribing...")
        user_text = transcribe(audio, SAMPLE_RATE)
        if not user_text:
            print("Didn't catch that, try again.")
            continue

        print(f"You said: {user_text}")

        if user_text.strip().lower() in {"exit", "quit", "stop"}:
            print("Goodbye!")
            break

        print("Thinking...")
        reply = run_agent(user_text, thread_id=thread_id)
        print(f"Agent: {reply}")

        speak(reply)


if __name__ == "__main__":
    main()
