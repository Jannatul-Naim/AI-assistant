from ai.assistant import (
    AIAssistant
)


class FakeOllama:

    def __init__(self):

        self.messages_received = None

    def chat(
        self,
        messages,
        model=None
    ):

        self.messages_received = messages

        return "Test response"

    def list_models(self):

        return [
            "test-model"
        ]

    def check_connection(self):

        return True


class FakeMemory:

    def __init__(self):

        self.history = []

    def add(
        self,
        role,
        content
    ):

        self.history.append(
            {
                "role": role,
                "content": content
            }
        )

    def get_recent(self):

        return self.history

    def clear(self):

        self.history.clear()


def test_assistant_response():

    ollama = FakeOllama()

    memory = FakeMemory()

    assistant = AIAssistant(
        ollama_client=ollama,
        memory_manager=memory,
        system_prompt="You are a test assistant."
    )

    response = assistant.ask(
        "Hello"
    )

    assert (
        response
        == "Test response"
    )

    assert len(
        memory.history
    ) == 2

    assert (
        memory.history[0]["role"]
        == "user"
    )

    assert (
        memory.history[1]["role"]
        == "assistant"
    )


def test_empty_message():

    assistant = AIAssistant(
        ollama_client=FakeOllama(),
        memory_manager=FakeMemory()
    )

    response = assistant.ask(
        "   "
    )

    assert response == ""