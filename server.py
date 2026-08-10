"""
FastAPI backend for the React frontend.

Exposes a single endpoint the browser calls after recording audio:
POST /api/chat  (multipart: 'audio' file + optional 'thread_id' field)
  -> { transcript, reply, audio_base64 }

Run with:  uvicorn server:app --reload --port 8000
"""

import base64
import os
import tempfile

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from agent import run_agent
from stt import transcribe_file
from tts import synthesize_to_wav_bytes

app = FastAPI(title="Voice Agent API")

# Vite's default dev server port. Add your deployed frontend URL here too
# once you host it somewhere.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/chat")
async def chat(audio: UploadFile = File(...), thread_id: str = Form("web-session")):
    suffix = os.path.splitext(audio.filename or "audio.webm")[1] or ".webm"
    fd, tmp_path = tempfile.mkstemp(suffix=suffix)
    os.close(fd)

    try:
        with open(tmp_path, "wb") as f:
            f.write(await audio.read())

        transcript = transcribe_file(tmp_path)
        if not transcript:
            return {"transcript": "", "reply": "", "audio_base64": ""}

        reply = run_agent(transcript, thread_id=thread_id)
        audio_bytes = synthesize_to_wav_bytes(reply)
        audio_b64 = base64.b64encode(audio_bytes).decode("utf-8") if audio_bytes else ""

        return {"transcript": transcript, "reply": reply, "audio_base64": audio_b64}
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
