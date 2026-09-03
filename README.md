# AI Assistant

A modular Python-based desktop AI assistant with a GUI, Ollama integration, conversation memory, speech recognition, and text-to-speech.

## Features

* 🤖 AI conversation using Ollama
* 🧠 Persistent conversation memory
* 🎤 Speech-to-text
* 🔊 Text-to-speech
* 🖥️ Desktop GUI
* 🔄 Ollama model selection
* 🗑️ Clear conversation history
* 📝 Logging
* 🧪 Automated tests
* 🧵 Background processing

## Project Structure

```text
AI-assistant/
├── main.py
├── config.py
├── requirements.txt
├── pytest.ini
├── README.md
│
├── ai/
│   ├── assistant.py
│   ├── memory.py
│   └── ollama_client.py
│
├── speech/
│   ├── stt.py
│   └── tts.py
│
├── ui/
│   └── app.py
│
├── utils/
│   └── logger.py
│
├── test/
│   ├── test_memory.py
│   ├── test_ollama.py
│   ├── test_assistant.py
│   └── test_stt.py
│
├── logs/
│   └── assistant.log
│
└── memory/
    └── history.json
```

## Requirements

* Linux / Ubuntu /Windows
* Python 3.12
* Conda / Miniconda
* Ollama
* Tkinter
* PortAudio

### Python Packages

```text
requests
SpeechRecognition
PyAudio
edge-tts
pygame
customtkinter
pytest>=8,<9
```

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/Jannatul-Naim/AI-assistant
cd AI-assistant
```

### 2. Create the Conda environment

```bash
conda create -n ai python=3.12
conda activate ai
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

If PyAudio fails on Ubuntu:

```bash
sudo apt update
sudo apt install portaudio19-dev python3-pyaudio
python -m pip install pyaudio
```

## Ollama Setup

Check Ollama:

```bash
ollama --version
```

Check installed models:

```bash
ollama list
```

The default model is:

```text
llama3:8b
```

Install it if necessary:

```bash
ollama pull llama3:8b
```

Start Ollama:

```bash
ollama serve
```

## Configuration

Main settings are stored in `config.py`.

```python
OLLAMA_HOST = "http://localhost:11434"
DEFAULT_MODEL = "llama3:8b"
OLLAMA_TIMEOUT = 120

MAX_MEMORY_MESSAGES = 20

STT_TIMEOUT = 5
STT_PHRASE_TIME_LIMIT = 15
STT_LANGUAGE = "en-US"

TTS_VOICE = "en-US-GuyNeural"
TTS_RATE = "+0%"
```

## Run

Activate the environment:

```bash
conda activate ai
```

Start Ollama:

```bash
ollama serve
```

In another terminal, run:

```bash
cd AI-assistant
python main.py
```

The desktop GUI should open.

## Testing

Run all tests:

```bash
python -m pytest -v
```

The test suite covers:

* Memory management
* Assistant responses
* Ollama integration
* Speech recognition

Ollama integration tests may be skipped when Ollama is unavailable.

## Memory

Conversation history is stored in:

```text
memory/history.json
```

The memory system supports:

* Saving messages
* Loading history
* Message limits
* Clearing history
* Thread-safe access

## Logging

Application logs are stored in:

```text
logs/assistant.log
```

Logging is configured in:

```text
utils/logger.py
```

## Modules

### `ai/`

Core AI functionality.

* `assistant.py` — Main assistant controller
* `memory.py` — Conversation memory
* `ollama_client.py` — Ollama API client

### `speech/`

Voice input and output.

* `stt.py` — Speech-to-text
* `tts.py` — Text-to-speech

### `ui/`

Desktop interface.

* `app.py` — GUI, chat, model selection, voice input, and controls

### `utils/`

Utility functions.

* `logger.py` — Application logging

## Future Development

Planned possibilities include:

* Long-term memory
* RAG
* Web search
* Tool calling
* System control
* Vision
* Wake word detection
* Voice activity detection
* Multi-language support
* Plugin system
* Task automation
* Robotics integration

## License

This project is intended for personal and educational development.

## Author

**"Naim"**<-chatGPT

AI / Machine Learning / Computer Science Project
