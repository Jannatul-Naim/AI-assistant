"""
AI Assistant Core
"""

from ai.memory import MemoryManager
from ai.ollama_client import OllamaClient

from config import SYSTEM_PROMPT

from utils.logger import get_logger


class AIAssistant:

    def __init__(
        self,
        ollama_client: OllamaClient,
        memory_manager: MemoryManager,
        system_prompt=SYSTEM_PROMPT,
        debug=False
    ):

        self.ollama = ollama_client

        self.memory = memory_manager

        self.system_prompt = system_prompt

        self.debug = debug

        self.logger = get_logger(
            "Assistant"
        )

    # -----------------------------------------

    def log(self, message):

        if self.debug:
            print(
                f"[ASSISTANT] {message}"
            )

        self.logger.info(message)

    # -----------------------------------------

    def ask(
        self,
        user_message,
        model=None
    ):

        if not isinstance(
            user_message,
            str
        ):

            raise TypeError(
                "User message must be a string."
            )

        user_message = (
            user_message.strip()
        )

        if not user_message:

            return ""

        self.log(
            f"User: {user_message}"
        )

        # Save user message

        self.memory.add(
            "user",
            user_message
        )

        # Build conversation

        messages = [
            {
                "role": "system",
                "content": self.system_prompt
            }
        ]

        messages.extend(
            self.memory.get_recent()
        )

        # Ask Ollama

        response = self.ollama.chat(
            messages=messages,
            model=model
        )

        # Save response

        if response:

            self.memory.add(
                "assistant",
                response
            )

        self.log(
            f"Assistant: {response}"
        )

        return response

    # -----------------------------------------

    def clear_memory(self):

        self.memory.clear()

        return (
            "Conversation memory cleared."
        )

    # -----------------------------------------

    def get_models(self):

        return self.ollama.list_models()

    # -----------------------------------------

    def check_ai_connection(self):

        return (
            self.ollama.check_connection()
        )