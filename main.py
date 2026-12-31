"""
AI Desktop Assistant
Main Entry Point
"""

import sys
import traceback

import config

from utils.logger import (
    setup_logger,
    get_logger
)

from ai.assistant import AIAssistant
from ai.memory import MemoryManager
from ai.ollama_client import OllamaClient
from ai.toolset import build_tools

from services.busy import BusyMode
from services.contacts import ContactBook
from services.email_client import EmailClient
from services.reminders import Reminders
from services.webpage import WebSearch
from services.whatsapp import WhatsApp

from speech.stt import SpeechRecognizer
from speech.tts import SpeechEngine
from speech.wake import WakeWord


setup_logger()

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

    logger.info("Starting AI Assistant")

    # ----------------- Services -----------------

    contacts = ContactBook(config.CONTACTS_FILE, config.DEFAULT_COUNTRY_CODE)

    email = EmailClient(
        address=config.EMAIL_ADDRESS,
        password=config.EMAIL_PASSWORD,
        imap_host=config.IMAP_HOST,
        smtp_host=config.SMTP_HOST,
        smtp_port=config.SMTP_PORT
    )

    busy = BusyMode(config.OWNER_NAME)

    whatsapp = WhatsApp(
        session_file=config.WHATSAPP_SESSION,
        contacts=contacts,
        busy=busy,
        country_code=config.DEFAULT_COUNTRY_CODE
    )

    # The GUI connects itself to on_due, on_wake and on_error.
    reminders = Reminders(config.REMINDERS_FILE, on_due=print)

    wake = WakeWord(
        model_dir=config.WAKE_MODEL_DIR,
        threshold=config.WAKE_THRESHOLD,
        on_wake=print,
        on_error=print
    )

    # ----------------- AI -----------------

    memory = MemoryManager(
        file_path=config.MEMORY_FILE,
        max_messages=config.MAX_MEMORY_MESSAGES,
        debug=config.DEBUG
    )

    ollama = OllamaClient(
        host=config.OLLAMA_HOST,
        model=config.DEFAULT_MODEL,
        timeout=config.OLLAMA_TIMEOUT,
        context=config.OLLAMA_CONTEXT,
        debug=config.DEBUG
    )

    assistant = AIAssistant(
        ollama_client=ollama,
        memory_manager=memory,
        tools=build_tools(email, whatsapp, contacts, busy, reminders, WebSearch()),
        debug=config.DEBUG
    )

    # ----------------- Speech -----------------

    stt = SpeechRecognizer(language=config.STT_LANGUAGE, debug=config.DEBUG)

    tts = SpeechEngine(
        voice=config.TTS_VOICE,
        rate=config.TTS_RATE,
        debug=config.DEBUG
    )

    # ----------------- GUI -----------------

    from ui.app import AssistantGUI

    app = AssistantGUI(
        assistant=assistant,
        stt=stt,
        tts=tts,
        wake=wake,
        whatsapp=whatsapp,
        busy=busy,
        reminders=reminders,
        debug=config.DEBUG
    )

    logger.info("Launching GUI")

    app.run()


# -----------------------------------------


if __name__ == "__main__":

    main()
