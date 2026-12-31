import queue
import threading
from types import SimpleNamespace

import pytest

pytest.importorskip("tkinter")

from ai.tools import Action
from ui.app import AssistantGUI, spoken_answer


@pytest.mark.parametrize("text, answer", [
    ("Yes please", True), ("ok send it", True), ("no", False),
    ("don't send it", False), ("Don’t send", False), ("yes, no wait", False),
    ("what?", None), ("", None), (None, None),
])
def test_spoken_answer(text, answer):
    assert spoken_answer(text) is answer


def talk(heard, ask):
    """Run a voice conversation without a window, microphone or speakers."""

    gui = object.__new__(AssistantGUI)
    said = []
    heard = iter(heard)

    gui.ui_queue = queue.Queue()
    gui.tts = SimpleNamespace(speak=said.append, wait=lambda: None)
    gui.stt = SimpleNamespace(listen=lambda **options: next(heard, None))
    gui.wake = SimpleNamespace(pause=lambda: None)
    gui.assistant = SimpleNamespace(ask=ask)

    # A forgotten answer would otherwise wait for a click.
    thread = threading.Thread(target=gui._voice_turn, args=("model",), daemon=True)
    thread.start()
    thread.join(3)

    return said, thread.is_alive()


def test_keeps_listening_after_a_question():

    asked = []

    def ask(text, **options):
        asked.append(text)
        return "What should I say?" if len(asked) == 1 else "Done."

    said, waiting = talk(["mail Rahim", "I am late"], ask)

    assert asked == ["mail Rahim", "I am late"]
    assert said == ["What should I say?", "Done."]
    assert not waiting


@pytest.mark.parametrize("answer, result", [
    (["yes"], "Sent."), (["no"], "Not sent."), (["hmm", "yes"], "Sent."),
])
def test_approval_by_voice(answer, result):

    action = Action("Send email to a@example.com", "I am late", None)

    def ask(text, approve, **options):
        return "Sent." if approve(action) else "Not sent."

    said, waiting = talk(["mail him", *answer], ask)

    assert "a@example.com" in said[0] and "I am late" in said[0]
    assert said[-1] == result
    assert not waiting


def test_commands_cannot_be_approved_by_voice():

    action = Action("Run a command", "ls", None, voice_ok=False)

    said, waiting = talk(
        ["run it", "yes"], lambda text, approve, **options: str(approve(action))
    )

    assert said == []
    assert waiting      # for a click
