"""
AI Assistant Core
"""

import datetime
import json
import threading

from ai.ollama_client import OllamaError, ToolsNotSupported
from ai.tools import ToolSession

from config import SYSTEM_PROMPT

from utils.logger import get_logger


# Stops a confused model from calling tools forever.
MAX_STEPS = 8


def _deny(action):
    return False


def _ignore(text):
    pass


class AIAssistant:

    def __init__(
        self,
        ollama_client,
        memory_manager,
        tools=(),
        system_prompt=SYSTEM_PROMPT,
        debug=False
    ):

        self.ollama = ollama_client
        self.memory = memory_manager
        self.tools = list(tools)
        self.system_prompt = system_prompt
        self.debug = debug
        self.lock = threading.Lock()
        self.logger = get_logger("Assistant")

    # -----------------------------------------

    def ask(self, user_message, model=None, approve=_deny, notify=_ignore):
        """
        Answer a message, using tools when needed.

        approve(action) must return True before a guarded action is done.
        notify(text) receives short notes for the user about the setup.
        Raises OllamaError when the AI cannot answer.
        """

        if not isinstance(user_message, str):
            raise TypeError("User message must be a string.")

        user_message = user_message.strip()

        if not user_message:
            return ""

        with self.lock:

            response = self._run(user_message, model, approve, notify)

            # Saved only after success, so failures never become "memories".
            self.memory.add("user", user_message)
            self.memory.add("assistant", response)

        return response

    # -----------------------------------------

    def _run(self, user_message, model, approve, notify):

        now = datetime.datetime.now().strftime("%A %d %B %Y, %H:%M")

        messages = [
            {"role": "system", "content": self.system_prompt},
            *self.memory.get_recent(),
            # The time is here and not in the system prompt, because a changed
            # system prompt makes the model read all its instructions again.
            {"role": "user", "content": f"[It is now {now}]\n{user_message}"},
        ]

        session = ToolSession(self.tools, approve)
        schemas = [tool.schema() for tool in self.tools]

        for _ in range(MAX_STEPS):

            try:
                reply = self.ollama.chat(messages, model=model, tools=schemas)

            except ToolsNotSupported as error:
                notify(str(error))
                schemas = []
                messages[0]["content"] += (
                    "\nYou have no tools right now, so you cannot send, search, "
                    "open or check anything. Say so if asked."
                )
                reply = self.ollama.chat(messages, model=model)

            except OllamaError as error:
                if not session.done:
                    raise
                # Something was already sent or changed. Say so, or the user
                # would think it failed and do it a second time.
                return f"This was done: {'; '.join(session.done)}. But then: {error}"

            calls = reply.get("tool_calls") or []

            if not calls:
                text = (reply.get("content") or "").strip()
                return text or "Sorry, I have no answer to that."

            messages.append(reply)

            for call in calls:

                function = call.get("function", {})
                name = function.get("name", "")

                messages.append({
                    "role": "tool",
                    "tool_name": name,
                    "content": session.call(
                        name,
                        self._arguments(function.get("arguments"))
                    ),
                })

        return "I tried several steps but could not finish that. Please try rephrasing it."

    # -----------------------------------------

    @staticmethod
    def _arguments(arguments):

        if isinstance(arguments, str):
            try:
                return json.loads(arguments)
            except ValueError:
                return None

        return arguments or {}

    # -----------------------------------------

    def clear_memory(self):

        self.memory.clear()

        return "Conversation memory cleared."

    # -----------------------------------------

    def get_models(self):

        return self.ollama.list_models()

    # -----------------------------------------

    def check_ai_connection(self):

        return self.ollama.check_connection()
