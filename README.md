# Voice Agent (Agentic AI) — Starter Project

A voice assistant that listens to your speech, reasons about whether it needs
to use a tool (web search, calculator, current time), calls that tool if
needed, and speaks back a response — with memory of the conversation.

There are **two ways to run it**:

- **CLI** (`main.py`) — talk to it directly in the terminal, push-to-talk.
- **Web app** (`server.py` + `frontend/`) — a FastAPI backend + React
  frontend with a live "console" UI: a level-meter orb that reacts to your
  real mic input, and a session log of the conversation.

Pipeline: **Mic → faster-whisper (STT) → LangGraph agent + Groq LLM (reasoning
+ tool calls) → pyttsx3 (TTS) → Speaker/Browser**

Everything here is free: Groq's API has a free tier, faster-whisper and
pyttsx3 run fully offline/local, and DuckDuckGo search needs no API key.

---

## 1. Can I build this in PyCharm?

Yes — this is a plain Python project, nothing PyCharm-incompatible. Steps:

1. Open PyCharm → `File > Open` → select this `voice-agent-project` folder.
2. Set up a virtual environment: `File > Settings > Project > Python
   Interpreter > Add Interpreter > Add Local Interpreter > Virtualenv`.
3. Open the PyCharm terminal (bottom tab) and run:
   ```
   pip install -r requirements.txt
   ```
4. Copy `.env.example` to `.env` and paste in your free Groq API key
   (see step 2 below).
5. Right-click `main.py` → **Run 'main'**.

One PyCharm-specific gotcha: run everything through the PyCharm **terminal**
or the Run configuration's console, not the "Python Console" tool window —
mic input via `sounddevice` needs a real console/terminal, not the
interactive console.

If your mic isn't detected, run this in the terminal to list devices:
```python
import sounddevice as sd; print(sd.query_devices())
```

---

## 2. Get your free Groq API key

1. Go to https://console.groq.com/keys
2. Sign up (free), create an API key.
3. Paste it into your `.env` file as `GROQ_API_KEY=...`

Groq's free tier is generous and very fast (their inference hardware is
built for low latency — good talking point in interviews about *why* you
picked it for a voice agent).

---

## 3. Project structure

```
voice-agent-project/
├── main.py           # CLI entry point — push-to-talk conversation loop
├── server.py         # FastAPI backend for the web app
├── audio_io.py       # push-to-talk mic recording (CLI only)
├── stt.py            # faster-whisper speech-to-text
├── agent.py          # LangGraph ReAct agent (reasoning + tool calls + memory)
├── tools.py          # tools the agent can call: web_search, calculator, time
├── tts.py            # pyttsx3 text-to-speech (speaker playback + WAV bytes for the web app)
├── config.py         # settings, loads API key from .env
├── requirements.txt
├── .env.example
└── frontend/          # React (Vite) web console
    ├── src/App.jsx     # UI + mic capture + calls to the backend
    ├── src/App.css     # styling
    └── .env.example    # points the frontend at the backend URL
```

## 4. Option A — run the CLI

Run `main.py`. Press Enter, speak, press Enter again to stop recording.
The agent transcribes what you said, decides if it needs a tool, and
replies out loud. Try:

- "What time is it?" → uses the `get_current_time` tool
- "What's 234 times 18?" → uses the `calculator` tool
- "What's the latest news on SpaceX?" → uses the `web_search` tool
- "What did I just ask you?" → tests conversation memory

Say "exit" or "quit" to end the session.

## 4b. Option B — run the web app (backend + React frontend)

You need **two terminals** running at the same time — one for the backend,
one for the frontend.

**Terminal 1 — backend** (from the project root, same venv as before):
```
pip install -r requirements.txt
uvicorn server:app --reload --port 8000
```
Leave this running. It exposes `POST /api/chat` at `http://localhost:8000`.

**Terminal 2 — frontend**:
```
cd frontend
npm install
cp .env.example .env
npm run dev
```
Open the URL it prints (usually `http://localhost:5173`). Click the orb,
allow microphone access, speak, click again to stop. The orb reacts to your
actual mic volume in real time; when the agent replies, the same orb turns
cyan and reacts to the reply audio as it plays back. Every turn is logged
below with a timestamp.

If the frontend can't reach the backend, check the error banner in the UI —
it tells you the exact URL it tried and the underlying error.

---

## 5. Next steps to make this resume/interview-strong

This is a working v1. To make it genuinely impressive for AI/ML + Agentic
AI interviews, add these (roughly in order of impact):

1. **Real-time streaming instead of push-to-talk/click-to-record.** Rebuild
   the audio layer with [Pipecat](https://github.com/pipecat-ai/pipecat)
   (open-source, free) — it handles streaming STT/TTS and, critically,
   **interruption handling / barge-in**, which is what makes a voice agent
   feel real. This is the single biggest "wow" upgrade, and the React
   frontend here is already built to swap its transport layer for a
   WebSocket/WebRTC one later without a full rewrite.
2. **Voice Activity Detection (VAD)** — swap push-to-talk for automatic
   turn detection using [Silero VAD](https://github.com/snakers4/silero-vad)
   (free, local).
3. **Long-term memory** — add a vector store (Chroma or FAISS, both free)
   so the agent remembers facts across sessions, not just within one.
4. **Latency logging** — log STT time / LLM time / TTS time per turn and
   put a table of numbers in your README. Interviewers love concrete
   numbers over vague claims.
5. **Better TTS voice** — swap `pyttsx3` for
   [Piper TTS](https://github.com/rhasspy/piper) (free, local, much more
   natural-sounding) for your demo video.
6. **A concrete use case** — right now this is a general assistant. Give it
   a specific job (e.g. "AI Interview Coach that interrupts if you ramble
   and scores your answers") so it reads as a *product*, not a tech demo.
7. **Architecture diagram + demo video** in your README/portfolio — this is
   often what actually gets a recruiter to click through, more than the
   code itself.

## 6. Talking points for interviews

- Why Groq for the LLM: extremely low inference latency, which matters a
  lot in voice (every extra second of silence feels broken).
- Why LangGraph over a plain function-calling loop: explicit state graph,
  easier to extend to multi-step tool chains and add memory/checkpointing.
- Why faster-whisper over the OpenAI Whisper API: runs locally, free, no
  per-request cost, decent latency on CPU with the `base` model.
- What you'd change for production: streaming STT (not wait-for-silence),
  Pipecat/LiveKit for real-time transport, proper VAD, and observability
  (tracing tool calls, latency per stage).
