import tempfile
from pathlib import Path

from ai.memory import MemoryManager


def test_memory_add_and_load():

    with tempfile.TemporaryDirectory() as temp_dir:

        file_path = (
            Path(temp_dir)
            / "history.json"
        )

        memory = MemoryManager(
            file_path=file_path,
            max_messages=10
        )

        memory.add(
            "user",
            "Hello"
        )

        memory.add(
            "assistant",
            "Hi!"
        )

        history = (
            memory.get_history()
        )

        assert len(history) == 2

        assert history[0]["role"] == "user"

        assert (
            history[0]["content"]
            == "Hello"
        )

        assert (
            history[1]["content"]
            == "Hi!"
        )


def test_memory_limit():

    with tempfile.TemporaryDirectory() as temp_dir:

        file_path = (
            Path(temp_dir)
            / "history.json"
        )

        memory = MemoryManager(
            file_path=file_path,
            max_messages=3
        )

        for i in range(5):

            memory.add(
                "user",
                f"Message {i}"
            )

        history = (
            memory.get_history()
        )

        assert len(history) == 3

        assert (
            history[0]["content"]
            == "Message 2"
        )


def test_memory_clear():

    with tempfile.TemporaryDirectory() as temp_dir:

        memory = MemoryManager(
            file_path=(
                Path(temp_dir)
                / "history.json"
            )
        )

        memory.add(
            "user",
            "Hello"
        )

        memory.clear()

        assert (
            memory.get_history()
            == []
        )