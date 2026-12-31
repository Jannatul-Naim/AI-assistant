"""
Text-to-Speech Module
"""

import asyncio
import os
import re
import tempfile
import threading

import edge_tts
import pygame

from utils.logger import get_logger


def speakable(text):
    """Remove what should be seen but not heard: links and formatting."""

    text = re.sub(r"\[([^\]]+)\]\([^)\s]+\)", r"\1", text)
    text = re.sub(r"https?://\S+", "", text)

    return re.sub(r"[*#`]+", "", text).strip()


class SpeechEngine:
    """
    Speaks one text at a time on a single background thread. A new text, or
    stop(), replaces whatever is being prepared or spoken.
    """

    def __init__(self, voice="en-US-GuyNeural", rate="+0%", debug=False):

        self.voice = voice
        self.rate = rate
        self.debug = debug
        self.logger = get_logger("TTS")

        self.changed = threading.Condition()
        self.current = 0        # goes up whenever the text is replaced
        self.text = None
        self.is_speaking = False

        try:
            pygame.mixer.init()
            self.available = True
        except pygame.error as error:
            # No speakers is no reason to refuse to start.
            self.logger.error("No audio output: %s", error)
            self.available = False
            return

        threading.Thread(target=self._loop, daemon=True).start()

    # -----------------------------------------

    def speak(self, text):

        text = speakable(text or "")

        if self.available and text:
            self._replace(text)

    # -----------------------------------------

    def stop(self):

        self._replace(None)

    # -----------------------------------------

    def wait(self, timeout=120):
        """Wait until nothing is being spoken."""

        with self.changed:
            self.changed.wait_for(lambda: not self.is_speaking, timeout)

    # -----------------------------------------

    def _replace(self, text):

        with self.changed:
            self.current += 1
            self.text = text
            self.is_speaking = text is not None
            self.changed.notify_all()

    # -----------------------------------------

    def _loop(self):

        while True:

            with self.changed:
                self.changed.wait_for(lambda: self.text is not None)
                text, self.text = self.text, None
                number = self.current

            try:
                self._say(text, number)
            except Exception as error:
                self.logger.error("Could not speak: %s", error)

            with self.changed:
                if number == self.current:
                    self.is_speaking = False
                    self.changed.notify_all()

    # -----------------------------------------

    def _say(self, text, number):

        handle, filename = tempfile.mkstemp(suffix=".mp3")
        os.close(handle)

        try:
            asyncio.run(self._generate_audio(text, filename))

            if number != self.current:
                return

            pygame.mixer.music.load(filename)
            pygame.mixer.music.play()

            while pygame.mixer.music.get_busy() and number == self.current:
                pygame.time.wait(50)

        finally:
            # Windows cannot delete the file while it is loaded.
            try:
                pygame.mixer.music.stop()
                pygame.mixer.music.unload()
            finally:
                os.remove(filename)

    # -----------------------------------------

    async def _generate_audio(self, text, filename):

        await edge_tts.Communicate(text=text, voice=self.voice, rate=self.rate).save(filename)

    # -----------------------------------------

    def shutdown(self):

        if self.available:
            self.stop()
            pygame.mixer.quit()
