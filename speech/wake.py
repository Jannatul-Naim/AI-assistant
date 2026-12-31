"""
Wake Word: listens for "Hey Jarvis"

This runs completely on this computer. No sound is sent anywhere or saved.
"""

import hashlib
import threading

import requests

from utils.logger import get_logger


RELEASE = "https://github.com/dscripka/openWakeWord/releases/download/v0.5.1"

MODELS = {
    "melspectrogram.onnx": "ba2b0e0f8b7b875369a2c89cb13360ff53bac436f2895cced9f479fa65eb176f",
    "embedding_model.onnx": "70d164290c1d095d1d4ee149bc5e00543250a7316b59f31d056cff7bd3075c1f",
    "hey_jarvis_v0.1.onnx": "94a13cfe60075b132f6a472e7e462e8123ee70861bc3fb58434a73712ee0d2cb",
}

RATE = 16000
FRAME = 1280        # 80 ms, the step size the model expects


def download_models(folder):

    folder.mkdir(parents=True, exist_ok=True)

    for name, checksum in MODELS.items():

        file = folder / name

        if file.exists():
            continue

        response = requests.get(f"{RELEASE}/{name}", timeout=60)
        response.raise_for_status()

        if hashlib.sha256(response.content).hexdigest() != checksum:
            raise ValueError(f"{name} was damaged while downloading.")

        temp_file = file.with_suffix(".part")
        temp_file.write_bytes(response.content)
        temp_file.replace(file)


class WakeWord:

    def __init__(self, model_dir, threshold, on_wake, on_error):

        self.model_dir = model_dir
        self.threshold = threshold
        self.on_wake = on_wake
        self.on_error = on_error
        self.listening = threading.Event()
        self.microphone_free = threading.Event()
        self.microphone_free.set()
        self.thread = None
        self.logger = get_logger("Wake")

    # -----------------------------------------

    def resume(self):
        """Start listening, or continue after pause()."""

        self.listening.set()

        if self.thread is None:
            self.thread = threading.Thread(target=self._loop, daemon=True)
            self.thread.start()

    # -----------------------------------------

    def pause(self):
        """Stop listening, and return once the microphone is free."""

        self.listening.clear()
        self.microphone_free.wait(2)

    # -----------------------------------------

    def _loop(self):

        try:
            model = self._load()
            while True:
                self.listening.wait()
                if self._listen(model):
                    self.on_wake()

        except Exception as error:
            self.logger.exception("Wake word stopped")
            self.listening.clear()
            self.thread = None      # so that resume() can try again
            self.on_error(f"I cannot listen for Hey Jarvis: {error}")

    # -----------------------------------------

    def _load(self):

        from openwakeword.model import Model

        download_models(self.model_dir)

        return Model(
            wakeword_models=[str(self.model_dir / "hey_jarvis_v0.1.onnx")],
            melspec_model_path=str(self.model_dir / "melspectrogram.onnx"),
            embedding_model_path=str(self.model_dir / "embedding_model.onnx"),
            inference_framework="onnx"
        )

    # -----------------------------------------

    def _listen(self, model):
        """Listen until the wake word (True) or pause() (False)."""

        import numpy
        import pyaudio

        model.reset()
        self.microphone_free.clear()
        audio = pyaudio.PyAudio()

        try:
            stream = audio.open(
                rate=RATE,
                channels=1,
                format=pyaudio.paInt16,
                input=True,
                frames_per_buffer=FRAME
            )

            while self.listening.is_set():

                data = stream.read(FRAME, exception_on_overflow=False)
                scores = model.predict(numpy.frombuffer(data, dtype=numpy.int16))

                if max(scores.values()) >= self.threshold:
                    # The microphone is needed for the command now.
                    self.listening.clear()
                    return True

            return False

        finally:
            audio.terminate()       # also closes the stream
            self.microphone_free.set()
