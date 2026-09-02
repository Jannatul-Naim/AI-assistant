"""
Text-to-Speech Module
"""

import asyncio
import os
import tempfile
import threading

import edge_tts
import pygame

from utils.logger import get_logger


class SpeechEngine:

    def __init__(
        self,
        voice="en-US-GuyNeural",
        rate="+0%",
        debug=False
    ):

        self.voice = voice

        self.rate = rate

        self.debug = debug

        self.is_speaking = False

        self.lock = threading.Lock()

        self.logger = get_logger(
            "TTS"
        )

        pygame.mixer.init()

    # -----------------------------------------

    def log(self, message):

        if self.debug:
            print(f"[TTS] {message}")

        self.logger.info(message)

    # -----------------------------------------

    async def _generate_audio(
        self,
        text,
        filename
    ):

        communicate = edge_tts.Communicate(
            text=text,
            voice=self.voice,
            rate=self.rate
        )

        await communicate.save(
            filename
        )

    # -----------------------------------------

    def speak(self, text):

        if not text or not text.strip():
            return

        # Stop previous speech first

        self.stop()

        thread = threading.Thread(
            target=self._thread_speak,
            args=(text.strip(),),
            daemon=True
        )

        thread.start()

    # -----------------------------------------

    def _thread_speak(self, text):

        filename = None

        try:

            with self.lock:

                self.is_speaking = True

                with tempfile.NamedTemporaryFile(
                    suffix=".mp3",
                    delete=False
                ) as temp:

                    filename = temp.name

                asyncio.run(
                    self._generate_audio(
                        text,
                        filename
                    )
                )

                pygame.mixer.music.load(
                    filename
                )

                pygame.mixer.music.play()

                self.log(
                    "Speaking..."
                )

                while (
                    pygame.mixer.music.get_busy()
                    and self.is_speaking
                ):

                    pygame.time.wait(100)

        except Exception as error:

            self.logger.exception(
                "TTS error: %s",
                error
            )

        finally:

            pygame.mixer.music.stop()

            self.is_speaking = False

            if (
                filename
                and os.path.exists(filename)
            ):

                try:

                    os.remove(filename)

                except OSError:

                    pass

    # -----------------------------------------

    def stop(self):

        try:

            self.is_speaking = False

            pygame.mixer.music.stop()

            self.log(
                "Speech stopped."
            )

        except Exception as error:

            self.logger.error(
                "Stop error: %s",
                error
            )

    # -----------------------------------------

    def shutdown(self):

        self.stop()

        pygame.mixer.quit()