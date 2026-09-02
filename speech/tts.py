"""
speech/tts.py

Text-to-Speech using Microsoft Edge TTS
Compatible with Ubuntu
"""

import asyncio
import edge_tts
import tempfile
import os
import threading
import pygame


class SpeechEngine:

    def __init__(
        self,
        voice="en-US-GuyNeural",
        debug=False
    ):

        self.voice = voice
        self.debug = debug

        pygame.mixer.init()

        self.is_speaking = False

    # ---------------------------------------

    def log(self, msg):

        if self.debug:
            print(f"[TTS] {msg}")

    # ---------------------------------------

    async def _generate_audio(self, text, filename):

        communicate = edge_tts.Communicate(
            text=text,
            voice=self.voice
        )

        await communicate.save(filename)

    # ---------------------------------------

    def speak(self, text):

        if not text:
            return

        thread = threading.Thread(
            target=self._thread_speak,
            args=(text,),
            daemon=True
        )

        thread.start()

    # ---------------------------------------

    def _thread_speak(self, text):

        self.is_speaking = True

        try:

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

            pygame.mixer.music.load(filename)

            pygame.mixer.music.play()

            self.log("Speaking...")

            while pygame.mixer.music.get_busy():

                pygame.time.Clock().tick(10)

            pygame.mixer.music.stop()

            os.remove(filename)

        except Exception as e:

            self.log(e)

        self.is_speaking = False

    # ---------------------------------------

    def stop(self):

        pygame.mixer.music.stop()

        self.is_speaking = False

        self.log("Speech stopped.")