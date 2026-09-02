"""
Conversation Memory Manager
"""

import json
import threading
from pathlib import Path

from utils.logger import get_logger


class MemoryManager:

    def __init__(
        self,
        file_path,
        max_messages=20,
        debug=False
    ):

        self.file_path = Path(file_path)

        self.max_messages = max_messages

        self.debug = debug

        self.lock = threading.RLock()

        self.logger = get_logger("Memory")

        self.file_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self._initialize_file()

    # -----------------------------------------

    def _initialize_file(self):

        with self.lock:

            if not self.file_path.exists():

                self._write([])

    # -----------------------------------------

    def log(self, message):

        if self.debug:
            print(f"[MEMORY] {message}")

        self.logger.info(message)

    # -----------------------------------------

    def _read(self):

        try:

            with open(
                self.file_path,
                "r",
                encoding="utf-8"
            ) as file:

                data = json.load(file)

                if isinstance(data, list):
                    return data

                return []

        except (
            json.JSONDecodeError,
            FileNotFoundError
        ):

            return []

        except Exception as error:

            self.logger.exception(
                "Memory read error: %s",
                error
            )

            return []

    # -----------------------------------------

    def _write(self, history):

        history = history[-self.max_messages:]

        temp_file = self.file_path.with_suffix(
            ".tmp"
        )

        with open(
            temp_file,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                history,
                file,
                indent=2,
                ensure_ascii=False
            )

        temp_file.replace(
            self.file_path
        )

    # -----------------------------------------

    def load(self):

        with self.lock:

            return self._read()

    # -----------------------------------------

    def save(self, history):

        with self.lock:

            self._write(history)

    # -----------------------------------------

    def add(self, role, content):

        if role not in ("user", "assistant", "system"):

            raise ValueError(
                f"Invalid role: {role}"
            )

        if not isinstance(content, str):

            raise TypeError(
                "Message content must be a string."
            )

        content = content.strip()

        if not content:
            return

        with self.lock:

            history = self._read()

            history.append(
                {
                    "role": role,
                    "content": content
                }
            )

            self._write(history)

        self.log(
            f"Saved {role} message."
        )

    # -----------------------------------------

    def clear(self):

        with self.lock:

            self._write([])

        self.log("Memory cleared.")

    # -----------------------------------------

    def get_history(self):

        return self.load()

    # -----------------------------------------

    def get_recent(self, limit=None):

        with self.lock:

            history = self._read()

            if limit is None:
                limit = self.max_messages

            return history[-limit:]