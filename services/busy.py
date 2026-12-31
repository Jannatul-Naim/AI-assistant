"""
Busy Mode: answers WhatsApp for the user and keeps things quiet
"""

import re
import threading
import time


URGENT = re.compile(r"\burgent\b", re.IGNORECASE)


class BusyMode:

    def __init__(self, owner_name):

        self.owner_name = owner_name
        self.lock = threading.Lock()
        self.active = False
        self.reason = ""
        self.since = 0
        self.answered = set()
        self.missed = []

    # -----------------------------------------

    def start(self, reason=""):

        with self.lock:

            if not self.active:
                self.since = time.time()
                self.answered = set()
                self.missed = []

            self.active = True
            self.reason = " ".join(reason.split()).rstrip(".")

        return self.reply_text()

    # -----------------------------------------

    def stop(self):
        """End busy mode and return the messages that came in."""

        with self.lock:
            self.active = False
            missed, self.missed = self.missed, []

        return missed

    # -----------------------------------------

    def reply_text(self):

        reason = f" ({self.reason})" if self.reason else ""

        return (
            f"Hi, this is {self.owner_name}'s assistant with an automatic reply. "
            f"{self.owner_name} is busy right now{reason} and will see your message "
            "later. If it can't wait, reply with the word URGENT."
        )

    # -----------------------------------------

    def handle(self, message):
        """
        Look at a new WhatsApp message.
        Returns (reply or None, whether to alert the user now).
        """

        with self.lock:

            if not self.active:
                return None, not message.is_group

            if message.from_me:
                # The user is talking to this person, so stay out of it.
                self.answered.add(message.chat_id)
                return None, False

            self.missed.append(message)

            # Never answer groups, or old messages delivered after a reconnect.
            if message.is_group or message.timestamp < self.since:
                return None, False

            urgent = bool(URGENT.search(message.text))

            if message.chat_id in self.answered:
                return None, urgent

            # One reply per person, so two bots can never answer each other
            # forever.
            self.answered.add(message.chat_id)

            return self.reply_text(), urgent

    # -----------------------------------------

    def reply_failed(self, message):

        with self.lock:
            self.answered.discard(message.chat_id)
