"""
AI Desktop Assistant
Main Entry Point
"""

import sys
import traceback

from config import (
    DEBUG,
    MEMORY_FILE,
    MAX_MEMORY_MESSAGES,
    OLLAMA_HOST,
    DEFAULT_MODEL,
    OLLAMA_TIMEOUT,
    STT_LANGUAGE,
    TTS_VOICE,
    TTS_RATE
)

from utils.logger import (
    setup_logger,
    get_logger
)

from ai.memory import (
    MemoryManager
)

from ai.ollama_client import (
    OllamaClient
)

from ai.assistant import (
    AIAssistant
)

from speech.stt import (
    SpeechRecognizer
)

from speech.tts import (
    SpeechEngine
)


setup_logger(
    DEBUG
)

logger = get_logger(
    "Main"
)


# -----------------------------------------


def handle_exception(
    exc_type,
    exc_value,
    exc_traceback
):

    if issubclass(
        exc_type,
        KeyboardInterrupt
    ):

        sys.__excepthook__(
            exc_type,
            exc_value,
            exc_traceback
        )

        return

    logger.error(
        "".join(
            traceback.format_exception(
                exc_type,
                exc_value,
                exc_traceback
            )
        )
    )

    print(
        "\nUnexpected error occurred."
    )


sys.excepthook = (
    handle_exception
)


# -----------------------------------------


def splash():

    print("=" * 50)

    print(
        "      AI DESKTOP ASSISTANT"
    )

    print("=" * 50)

    print(
        "Initializing..."
    )

    print()


# -----------------------------------------


def main():

    splash()

    logger.info(
        "Starting AI Assistant"
    )

    # -----------------------------
    # Memory
    # -----------------------------

    memory = MemoryManager(
        file_path=MEMORY_FILE,
        max_messages=MAX_MEMORY_MESSAGES,
        debug=DEBUG
    )

    # -----------------------------
    # Ollama
    # -----------------------------

    ollama = OllamaClient(
        host=OLLAMA_HOST,
        model=DEFAULT_MODEL,
        timeout=OLLAMA_TIMEOUT,
        debug=DEBUG
    )

    # -----------------------------
    # AI Core
    # -----------------------------

    assistant = AIAssistant(
        ollama_client=ollama,
        memory_manager=memory,
        debug=DEBUG
    )

    # -----------------------------
    # Speech Recognition
    # -----------------------------

    stt = SpeechRecognizer(
        language=STT_LANGUAGE,
        debug=DEBUG
    )

    # -----------------------------
    # Speech Output
    # -----------------------------

    tts = SpeechEngine(
        voice=TTS_VOICE,
        rate=TTS_RATE,
        debug=DEBUG
    )

    # -----------------------------
    # GUI
    # -----------------------------

    from ui.app import (
        AssistantGUI
    )

    app = AssistantGUI(
        assistant=assistant,
        stt=stt,
        tts=tts,
        debug=DEBUG
    )

    logger.info(
        "Launching GUI"
    )

    app.run()


# -----------------------------------------


if __name__ == "__main__":

    main()