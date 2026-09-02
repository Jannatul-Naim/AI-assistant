"""
speech/stt.py

Speech-to-Text Module
"""

import logging
import speech_recognition as sr


class SpeechRecognizer:

    def __init__(self, debug=False):

        self.debug = debug

        self.recognizer = sr.Recognizer()

        self.recognizer.pause_threshold = 0.8

        self.recognizer.energy_threshold = 300

        self.recognizer.dynamic_energy_threshold = True

    # ---------------------------------------------

    def log(self, message):

        if self.debug:
            print(f"[STT] {message}")

        logging.info(message)

    # ---------------------------------------------

    def listen(self, timeout=5, phrase_time_limit=15):

        try:

            with sr.Microphone() as source:

                self.log("Adjusting for ambient noise...")

                self.recognizer.adjust_for_ambient_noise(
                    source,
                    duration=1
                )

                self.log("Listening...")

                audio = self.recognizer.listen(
                    source,
                    timeout=timeout,
                    phrase_time_limit=phrase_time_limit
                )

                self.log("Recognizing speech...")

                text = self.recognizer.recognize_google(audio)

                self.log(f"Recognized: {text}")

                return text

        except sr.WaitTimeoutError:

            self.log("Listening timeout.")

            return None

        except sr.UnknownValueError:

            self.log("Could not understand audio.")

            return None

        except sr.RequestError as e:

            self.log(f"Speech API Error: {e}")

            return None

        except OSError:

            self.log("No microphone found.")

            return None

        except Exception as e:

            self.log(str(e))

            return None
        
if __name__ == "__main__":

    print("=== STT Test ===")

    stt = SpeechRecognizer(debug=True)

    text = stt.listen(
        timeout=5,
        phrase_time_limit=15
    )

    if text:
        print(f"\nFinal result: {text}")
    else:
        print("\nNo speech recognized.")