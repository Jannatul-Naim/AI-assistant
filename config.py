from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent

LOG_DIR = BASE_DIR / "logs"
MEMORY_DIR = BASE_DIR / "memory"

LOG_DIR.mkdir(exist_ok=True)
MEMORY_DIR.mkdir(exist_ok=True)


# -------------------------------
# Application
# -------------------------------

DEBUG = True


# -------------------------------
# Ollama
# -------------------------------

OLLAMA_HOST = "http://localhost:11434"

DEFAULT_MODEL = "llama3:8b"

OLLAMA_TIMEOUT = 120


# -------------------------------
# Memory
# -------------------------------

MEMORY_FILE = MEMORY_DIR / "history.json"

MAX_MEMORY_MESSAGES = 20


# -------------------------------
# Speech Recognition
# -------------------------------

STT_TIMEOUT = 5

STT_PHRASE_TIME_LIMIT = 15

STT_LANGUAGE = "en-US"


# -------------------------------
# Text To Speech
# -------------------------------

TTS_VOICE = "en-US-GuyNeural"

TTS_RATE = "+0%"


# -------------------------------
# AI Personality
# -------------------------------

SYSTEM_PROMPT = """
You are a helpful AI desktop assistant.

Rules:
- Be natural and conversational.
- Be concise unless the user asks for details.
- Remember the conversation context provided to you.
- Do not pretend to perform actions you cannot perform.
- For voice responses, avoid unnecessarily long answers.
"""