"""
Ollama API Client
"""

import requests

from utils.logger import get_logger


class OllamaError(Exception):
    """The AI model could not answer. The text is safe to show to the user."""


class ToolsNotSupported(OllamaError):
    """The selected model can chat but cannot use tools."""


class OllamaClient:

    def __init__(self, host, model, timeout=120, context=8192, debug=False):

        self.host = host.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.context = context
        self.debug = debug
        self.logger = get_logger("Ollama")
        self.session = requests.Session()
        # Ollama runs on this computer, so never go through a proxy. Windows can
        # skip its proxy for "localhost" and still use it for 127.0.0.1.
        self.session.trust_env = False

    # -----------------------------------------

    def set_model(self, model):

        if not model:
            raise ValueError("Model cannot be empty.")

        self.model = model
        self.logger.info("Model switched to %s", model)

    # -----------------------------------------

    def check_connection(self):

        try:
            return self.session.get(f"{self.host}/api/tags", timeout=5).ok
        except requests.RequestException:
            return False

    # -----------------------------------------

    def list_models(self):

        try:
            response = self.session.get(f"{self.host}/api/tags", timeout=10)
            response.raise_for_status()
            models = response.json().get("models", [])
            return [model["name"] for model in models if model.get("name")]

        except requests.RequestException as error:
            self.logger.error("Could not get models: %s", error)
            return []

    # -----------------------------------------

    def chat(self, messages, model=None, tools=None):
        """
        Send a conversation and return the model's message, a dict with
        "content" and, when the model wants to use tools, "tool_calls".

        Raises OllamaError when there is no answer.
        """

        model = model or self.model

        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {"num_ctx": self.context},
        }

        if tools:
            payload["tools"] = tools

        self.logger.info("Sending request to %s", model)

        try:
            response = self.session.post(
                f"{self.host}/api/chat",
                json=payload,
                timeout=self.timeout
            )

        except requests.Timeout as error:
            raise OllamaError("The AI model took too long to respond.") from error

        except requests.RequestException as error:
            raise OllamaError(
                "I cannot connect to Ollama. Please make sure Ollama is running."
            ) from error

        if not response.ok:
            self._raise_for_error(response, model)

        try:
            return response.json().get("message") or {}
        except ValueError as error:
            raise OllamaError("Ollama sent an answer I could not read.") from error

    # -----------------------------------------

    def _raise_for_error(self, response, model):

        try:
            reason = str(response.json().get("error", ""))
        except ValueError:
            reason = response.text[:200]

        self.logger.error("Ollama error %s: %s", response.status_code, reason)

        if "does not support tools" in reason:
            raise ToolsNotSupported(
                f"The model {model} can only chat. To let me do things, "
                "choose a model with tool support, such as qwen2.5:7b."
            )

        if response.status_code == 404:
            raise OllamaError(
                f"The model {model} is not installed. Run: ollama pull {model}"
            )

        raise OllamaError(f"Ollama returned an error: {reason or response.status_code}")
