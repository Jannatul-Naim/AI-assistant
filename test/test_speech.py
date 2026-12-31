import threading
import time

import pytest

pytest.importorskip("pygame")

from speech import tts as tts_module
from speech.tts import SpeechEngine, speakable


class FakeMusic:

    def __init__(self):
        self.log = []
        self.busy = False

    def load(self, filename):
        with open(filename) as file:
            self.name = file.read()

    def play(self):
        self.log.append(self.name)
        self.busy = True

    def get_busy(self):
        return self.busy

    def stop(self):
        self.busy = False

    def unload(self):
        pass


@pytest.fixture
def engine(monkeypatch):

    music = FakeMusic()
    monkeypatch.setattr(tts_module.pygame.mixer, "init", lambda: None)
    monkeypatch.setattr(tts_module.pygame.mixer, "music", music)
    engine = SpeechEngine()
    engine.music = music

    async def generate(text, filename):
        time.sleep(0.05)
        with open(filename, "w") as file:
            file.write(text)

    engine._generate_audio = generate

    return engine


def until(condition):
    deadline = time.time() + 3
    while not condition():
        assert time.time() < deadline
        time.sleep(0.01)


def test_new_text_replaces_the_old_one(engine):

    engine.speak("one")
    until(lambda: engine.music.log == ["one"])
    engine.speak("two")
    until(lambda: engine.music.log == ["one", "two"])
    time.sleep(0.2)

    assert engine.is_speaking and engine.music.busy

    engine.music.busy = False       # the sound ends by itself
    engine.wait(2)
    assert not engine.is_speaking


def test_stop_while_preparing(engine):

    engine.speak("one")
    time.sleep(0.02)
    engine.stop()
    time.sleep(0.2)

    assert engine.music.log == []
    assert not engine.is_speaking


def test_links_are_not_read_aloud():
    assert speakable("**Yes**, at [Star Tech](https://a.example/x) https://b.example") == (
        "Yes, at Star Tech"
    )


def test_no_speakers(monkeypatch):

    def fail():
        raise tts_module.pygame.error("no device")

    monkeypatch.setattr(tts_module.pygame.mixer, "init", fail)
    engine = SpeechEngine()
    engine.speak("hello")
    engine.wait(1)
    engine.shutdown()

    assert not engine.available


def test_wake_word_can_be_started_again_after_an_error(tmp_path):

    from speech.wake import WakeWord

    failed = threading.Event()
    wake = WakeWord(tmp_path, 0.5, None, lambda text: failed.set())

    def no_microphone():
        raise OSError("no microphone")

    wake._load = no_microphone

    for _ in range(2):
        failed.clear()
        wake.resume()
        assert failed.wait(2)
        wake.pause()
