"""
Ollama API Client
"""

import requests

from utils.logger import get_logger


class OllamaClient:

    def __init__(
        self,
        host,
        model,
        timeout=120,
        debug=False
    ):

        self.host = host.rstrip("/")

        self.model = model

        self.timeout = timeout

        self.debug = debug

        self.logger = get_logger(
            "Ollama"
        )

        self.session = requests.Session()

    # -----------------------------------------

    def log(self, message):

        if self.debug:
            print(
                f"[OLLAMA] {message}"
            )

        self.logger.info(message)

    # -----------------------------------------

    def set_model(self, model):

        if not model:

            raise ValueError(
                "Model cannot be empty."
            )

        self.model = model

        self.log(
            f"Model switched to {model}"
        )

    # -----------------------------------------

    def check_connection(self):

        try:

            response = self.session.get(
                f"{self.host}/api/tags",
                timeout=5
            )

            return response.ok

        except requests.RequestException:

            return False

    # -----------------------------------------

    def list_models(self):

        try:

            response = self.session.get(
                f"{self.host}/api/tags",
                timeout=10
            )

            response.raise_for_status()

            data = response.json()

            return [
                model.get("name")
                for model in data.get(
                    "models",
                    []
                )
                if model.get("name")
            ]

        except requests.RequestException as error:

            self.logger.error(
                "Could not get models: %s",
                error
            )

            return []

    # -----------------------------------------

    def chat(
        self,
        messages,
        model=None
    ):

        selected_model = (
            model
            or self.model
        )

        payload = {
            "model": selected_model,
            "messages": messages,
            "stream": False
        }

        try:

            self.log(
                f"Sending request to "
                f"{selected_model}"
            )

            response = self.session.post(
                f"{self.host}/api/chat",
                json=payload,
                timeout=self.timeout
            )

            response.raise_for_status()

            data = response.json()

            message = data.get(
                "message",
                {}
            )

            content = message.get(
                "content",
                ""
            )

            return content.strip()

        except requests.ConnectionError:

            return (
                "I cannot connect to Ollama. "
                "Please make sure Ollama is running."
            )

        except requests.Timeout:

            return (
                "The AI model took too long "
                "to respond."
            )

        except requests.HTTPError as error:

            self.logger.exception(
                "Ollama HTTP error: %s",
                error
            )

            return (
                "Ollama returned an error. "
                "Please check whether the "
                "selected model is installed."
            )

        except Exception as error:

            self.logger.exception(
                "Unexpected Ollama error"
            )

            return (
                f"AI error: {error}"
            )