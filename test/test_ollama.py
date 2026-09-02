import pytest

from ai.ollama_client import (
    OllamaClient
)


def test_ollama_connection():

    client = OllamaClient(
        host="http://localhost:11434",
        model="llama3:8b"
    )

    if not client.check_connection():

        pytest.skip(
            "Ollama is not running."
        )

    assert (
        client.check_connection()
        is True
    )


def test_ollama_models():

    client = OllamaClient(
        host="http://localhost:11434",
        model="llama3:8b"
    )

    if not client.check_connection():

        pytest.skip(
            "Ollama is not running."
        )

    models = (
        client.list_models()
    )

    assert isinstance(
        models,
        list
    )