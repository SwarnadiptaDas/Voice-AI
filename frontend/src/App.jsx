import { useEffect, useRef, useState, useCallback } from "react";
import "./App.css";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";
const THREAD_ID = "web-session";

// Per-bar weighting so the level meter reads as a natural signal, not a
// uniform block, once the real mic/playback level drives it.
const BAR_WEIGHTS = [0.55, 0.8, 1, 0.9, 0.65, 0.85, 0.6];

function formatClockTime(date) {
  return date.toLocaleTimeString("en-GB", { hour12: false });
}

function formatElapsed(ms) {
  const totalSeconds = Math.floor(ms / 1000);
  const h = String(Math.floor(totalSeconds / 3600)).padStart(2, "0");
  const m = String(Math.floor((totalSeconds % 3600) / 60)).padStart(2, "0");
  const s = String(totalSeconds % 60).padStart(2, "0");
  return `${h}:${m}:${s}`;
}

export default function App() {
  const [status, setStatus] = useState("idle"); // idle | recording | processing | speaking
  const [log, setLog] = useState([]);
  const [level, setLevel] = useState(0);
  const [errorMsg, setErrorMsg] = useState(null);
  const [elapsed, setElapsed] = useState(0);

  const sessionStartRef = useRef(Date.now());
  const mediaRecorderRef = useRef(null);
  const chunksRef = useRef([]);
  const streamRef = useRef(null);

  const audioCtxRef = useRef(null);
  const analyserRef = useRef(null);
  const rafRef = useRef(null);
  const audioElRef = useRef(null);
  const mediaSourceNodeRef = useRef(null); // createMediaElementSource — can only be made once

  // session elapsed-time ticker
  useEffect(() => {
    const id = setInterval(() => {
      setElapsed(Date.now() - sessionStartRef.current);
    }, 1000);
    return () => clearInterval(id);
  }, []);

  const ensureAudioContext = useCallback(() => {
    if (!audioCtxRef.current) {
      const Ctx = window.AudioContext || window.webkitAudioContext;
      audioCtxRef.current = new Ctx();
    }
    if (!analyserRef.current) {
      const analyser = audioCtxRef.current.createAnalyser();
      analyser.fftSize = 64;
      analyserRef.current = analyser;
    }
    return audioCtxRef.current;
  }, []);

  const stopLevelMeter = useCallback(() => {
    if (rafRef.current) {
      cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
    }
    setLevel(0);
  }, []);

  const startLevelMeter = useCallback(() => {
    const analyser = analyserRef.current;
    if (!analyser) return;
    const data = new Uint8Array(analyser.frequencyBinCount);

    const tick = () => {
      analyser.getByteFrequencyData(data);
      const avg = data.reduce((sum, v) => sum + v, 0) / data.length;
      setLevel(Math.min(1, avg / 130));
      rafRef.current = requestAnimationFrame(tick);
    };
    tick();
  }, []);

  const appendLog = useCallback((role, text) => {
    setLog((prev) => [
      ...prev,
      { id: `${Date.now()}-${Math.random()}`, role, text, time: formatClockTime(new Date()) },
    ]);
  }, []);

  const playReply = useCallback(
    (base64Audio) => {
      if (!base64Audio) {
        setStatus("idle");
        return;
      }
      const ctx = ensureAudioContext();
      const audioEl = audioElRef.current;
      audioEl.src = `data:audio/wav;base64,${base64Audio}`;

      // A MediaElementSource can only be created once per <audio> element —
      // create it lazily on first use and reuse it for every later reply.
      if (!mediaSourceNodeRef.current) {
        const source = ctx.createMediaElementSource(audioEl);
        source.connect(analyserRef.current);
        analyserRef.current.connect(ctx.destination);
        mediaSourceNodeRef.current = source;
      }

      setStatus("speaking");
      startLevelMeter();
      audioEl.play().catch(() => {
        setErrorMsg("Playback was blocked — click the console once and try again.");
        setStatus("idle");
        stopLevelMeter();
      });
    },
    [ensureAudioContext, startLevelMeter, stopLevelMeter]
  );

  const sendToBackend = useCallback(
    async (blob) => {
      setStatus("processing");
      try {
        const form = new FormData();
        form.append("audio", blob, "speech.webm");
        form.append("thread_id", THREAD_ID);

        const res = await fetch(`${API_URL}/api/chat`, { method: "POST", body: form });
        if (!res.ok) throw new Error(`Server responded ${res.status}`);
        const data = await res.json();

        if (!data.transcript) {
          appendLog("system", "Didn't catch that — signal too quiet or unclear.");
          setStatus("idle");
          return;
        }

        appendLog("user", data.transcript);
        appendLog("agent", data.reply);
        playReply(data.audio_base64);
      } catch (err) {
        setErrorMsg(`Couldn't reach the agent backend (${err.message}). Is server.py running on ${API_URL}?`);
        setStatus("idle");
      }
    },
    [appendLog, playReply]
  );

  const startRecording = useCallback(async () => {
    setErrorMsg(null);
    ensureAudioContext();
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;

      const source = audioCtxRef.current.createMediaStreamSource(stream);
      source.connect(analyserRef.current); // level meter only — not routed to speakers

      const recorder = new MediaRecorder(stream);
      chunksRef.current = [];
      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };
      recorder.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: "audio/webm" });
        stream.getTracks().forEach((t) => t.stop());
        stopLevelMeter();
        sendToBackend(blob);
      };

      mediaRecorderRef.current = recorder;
      recorder.start();
      setStatus("recording");
      startLevelMeter();
    } catch (err) {
      setErrorMsg("Microphone access was denied or unavailable.");
    }
  }, [ensureAudioContext, startLevelMeter, stopLevelMeter, sendToBackend]);

  const stopRecording = useCallback(() => {
    mediaRecorderRef.current?.stop();
  }, []);

  const handleOrbClick = () => {
    if (status === "idle") startRecording();
    else if (status === "recording") stopRecording();
  };

  useEffect(() => {
    const audioEl = audioElRef.current;
    const onEnded = () => {
      stopLevelMeter();
      setStatus("idle");
    };
    audioEl.addEventListener("ended", onEnded);
    return () => audioEl.removeEventListener("ended", onEnded);
  }, [stopLevelMeter]);

  const statusLabel = {
    idle: "STANDBY — press the signal to talk",
    recording: "RECEIVING — click again to stop",
    processing: "PROCESSING —",
    speaking: "TRANSMITTING —",
  }[status];

  return (
    <div className="console">
      <header className="console__header">
        <div className="console__brand">
          <span className="console__brand-mark" aria-hidden="true" />
          VOICE AGENT
        </div>
        <div className="console__ticker">
          <span className={`console__dot console__dot--${status}`} aria-hidden="true" />
          {status === "idle" ? "LIVE" : status.toUpperCase()} · {formatElapsed(elapsed)}
        </div>
      </header>

      <main className="console__stage">
        <button
          type="button"
          className={`orb orb--${status}`}
          onClick={handleOrbClick}
          disabled={status === "processing" || status === "speaking"}
          aria-label={status === "recording" ? "Stop recording" : "Start recording"}
        >
          <span className="orb__ring" />
          <span className="orb__ring orb__ring--2" />

          {(status === "recording" || status === "speaking") && (
            <span className="orb__bars" aria-hidden="true">
              {BAR_WEIGHTS.map((w, i) => (
                <span
                  key={i}
                  className="orb__bar"
                  style={{ transform: `scaleY(${0.12 + level * w})` }}
                />
              ))}
            </span>
          )}

          {status === "processing" && (
            <span className="orb__dots" aria-hidden="true">
              <span className="orb__dot" />
              <span className="orb__dot" />
              <span className="orb__dot" />
            </span>
          )}

          {status === "idle" && <span className="orb__mic" aria-hidden="true" />}
        </button>

        <p className="console__status">{statusLabel}</p>

        {errorMsg && <p className="console__error">{errorMsg}</p>}
      </main>

      <section className="console__log" aria-live="polite">
        <div className="console__log-header">SESSION LOG</div>
        {log.length === 0 ? (
          <p className="console__log-empty">Nothing logged yet — press the signal above to begin.</p>
        ) : (
          <ul className="console__log-list">
            {log.map((entry) => (
              <li key={entry.id} className={`console__log-entry console__log-entry--${entry.role}`}>
                <span className="console__log-time">{entry.time}</span>
                <span className="console__log-role">
                  {entry.role === "user" ? "USER" : entry.role === "agent" ? "AGENT" : "SYSTEM"}
                </span>
                <span className="console__log-text">{entry.text}</span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <audio ref={audioElRef} style={{ display: "none" }} />
    </div>
  );
}
