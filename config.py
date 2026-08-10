import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise RuntimeError(
        "GROQ_API_KEY not found. Copy .env to .env and paste your "
        "free key from https://console.groq.com/keys"
    )

# LLM settings
GROQ_MODEL = "llama-3.3-70b-versatile"  # fast + free-tier friendly on Groq

# STT settings (faster-whisper)
WHISPER_MODEL_SIZE = "base"   # tiny/base/small — base is a good speed/accuracy tradeoff on CPU
WHISPER_DEVICE = "cpu"
WHISPER_COMPUTE_TYPE = "int8"

# Audio settings
SAMPLE_RATE = 16000
CHANNELS = 1
