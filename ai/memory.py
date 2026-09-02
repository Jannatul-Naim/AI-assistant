"""
ai/memory.py

Conversation Memory Manager
"""

import json
import os
import threading
import logging


class MemoryManager:

    def __init__(
        self,
        file_path="memory/history.json",
        max_messages=20,
        debug=False
    ):

        self.file_path = file_path
        self.max_messages = max_messages
        self.debug = debug

        self.lock = threading.Lock()

        os.makedirs(
            os.path.dirname(file_path),
            exist_ok=True
        )

        if not os.path.exists(file_path):

            with open(file_path, "w") as f:

                json.dump([], f)

    # ------------------------------------------------

    def log(self, msg):

        if self.debug:
            print(f"[MEMORY] {msg}")

        logging.info(msg)

    # ------------------------------------------------

    def load(self):

        with self.lock:

            try:

                with open(
                    self.file_path,
                    "r",
                    encoding="utf-8"
                ) as f:

                    return json.load(f)

            except Exception:

                return []

    # ------------------------------------------------

    def save(self, history):

        with self.lock:

            history = history[-self.max_messages:]

            with open(
                self.file_path,
                "w",
                encoding="utf-8"
            ) as f:

                json.dump(
                    history,
                    f,
                    indent=4,
                    ensure_ascii=False
                )

    # ------------------------------------------------

    def add(self, role, message):

        history = self.load()

        history.append({

            "role": role,

            "content": message

        })

        self.save(history)

        self.log(f"{role} message saved.")

    # ------------------------------------------------

    def clear(self):

        self.save([])

        self.log("Memory cleared.")

    # ------------------------------------------------

    def get_history(self):

        return self.load()

    # ------------------------------------------------

    def build_prompt(self):

        """
        Convert history into a prompt string
        suitable for Ollama generate().
        """

        history = self.load()

        prompt = ""

        for item in history:

            if item["role"] == "user":

                prompt += f"User: {item['content']}\n"

            else:

                prompt += f"Assistant: {item['content']}\n"

        return prompt