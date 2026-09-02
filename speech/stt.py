"""
Speech-to-Text Module
"""

import speech_recognition as sr

from utils.logger import get_logger


class SpeechRecognizer:

    def __init__(
        self,
        language="en-US",
        debug=False
    ):

        self.language = language

        self.debug = debug

        self.recognizer = sr.Recognizer()

        self.recognizer.pause_threshold = 0.8

        self.recognizer.energy_threshold = 300

        self.recognizer.dynamic_energy_threshold = True

        self.logger = get_logger(
            "STT"
        )

    # -----------------------------------------

    def log(self, message):

        if self.debug:
            print(f"[STT] {message}")

        self.logger.info(message)

    # -----------------------------------------

    def recognize_audio(self, audio):

        try:

            self.log(
                "Recognizing speech..."
            )

            text = (
                self.recognizer
                .recognize_google(
                    audio,
                    language=self.language
                )
            )

            text = text.strip()

            self.log(
                f"Recognized: {text}"
            )

            return text

        except sr.UnknownValueError:

            self.log(
                "Could not understand audio."
            )

            return None

        except sr.RequestError as error:

            self.logger.error(
                "Speech API error: %s",
                error
            )

            return None

    # -----------------------------------------

    def listen(
        self,
        timeout=5,
        phrase_time_limit=15
    ):

        try:

            with sr.Microphone() as source:

                self.log(
                    "Adjusting for ambient noise..."
                )

                self.recognizer.adjust_for_ambient_noise(
                    source,
                    duration=1
                )

                self.log(
                    "Listening..."
                )

                audio = self.recognizer.listen(
                    source,
                    timeout=timeout,
                    phrase_time_limit=phrase_time_limit
                )

            return self.recognize_audio(
                audio
            )

        except sr.WaitTimeoutError:

            self.log(
                "Listening timeout."
            )

            return None

        except OSError as error:

            self.logger.error(
                "Microphone error: %s",
                error
            )

            return None

        except Exception as error:

            self.logger.exception(
                "Unexpected STT error"
            )

            return None