"""
Reminders
"""

import datetime
import threading

from ai.tools import ToolError
from services.storage import read_list, write_list


class Reminders:

    def __init__(self, file_path, on_due):

        self.file_path = file_path
        self.on_due = on_due
        self.lock = threading.Lock()
        self.stopped = threading.Event()

    # -----------------------------------------

    def add(self, text, minutes=None, at=None):

        now = datetime.datetime.now()

        try:
            if at:
                due = datetime.datetime.fromisoformat(str(at)).replace(tzinfo=None)
            else:
                due = now + datetime.timedelta(minutes=float(minutes))
        except (TypeError, ValueError, OverflowError) as error:
            raise ToolError(
                "Give the minutes from now, or a time like 2026-01-31 15:00."
            ) from error

        if due < now:
            raise ToolError("That time is already past.")

        with self.lock:
            items = read_list(self.file_path)
            items.append({"text": text, "due": due.isoformat(timespec="seconds")})
            write_list(self.file_path, items)

        return f"Reminder set for {due:%A %d %B, %H:%M}: {text}"

    # -----------------------------------------

    def pending(self):

        with self.lock:
            return sorted(read_list(self.file_path), key=lambda item: item["due"])

    # -----------------------------------------

    def cancel(self, text):

        with self.lock:

            items = read_list(self.file_path)
            keep = [i for i in items if text.casefold() not in i["text"].casefold()]

            if len(keep) == len(items):
                raise ToolError(f"There is no reminder about {text}.")

            write_list(self.file_path, keep)

        return f"Cancelled {len(items) - len(keep)} reminder(s)."

    # -----------------------------------------

    def take_due(self):
        """Remove and return the reminders whose time has come."""

        now = datetime.datetime.now().isoformat(timespec="seconds")

        with self.lock:

            items = read_list(self.file_path)
            due = [item for item in items if item["due"] <= now]

            if due:
                write_list(self.file_path, [i for i in items if i["due"] > now])

        return due

    # -----------------------------------------

    def start(self):

        threading.Thread(target=self._loop, daemon=True).start()

    def stop(self):

        self.stopped.set()

    def _loop(self):

        while not self.stopped.wait(1):
            for item in self.take_due():
                self.on_due(item["text"])
