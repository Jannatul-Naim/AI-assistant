"""
ai/ollama_client.py

Ollama API Client
"""

import requests
import logging


class OllamaClient:

    def __init__(
        self,
        host="http://localhost:11434",
        model="llama3:8b",
        timeout=120,
        debug=False
    ):

        self.host = host.rstrip("/")

        self.model = model

        self.timeout = timeout

        self.debug = debug

    # -------------------------------------------------

    def log(self, message):

        if self.debug:
            print(f"[OLLAMA] {message}")

        logging.info(message)

    # -------------------------------------------------

    def set_model(self, model):

        self.model = model

        self.log(f"Model switched to {model}")

    # -------------------------------------------------

    def check_connection(self):

        try:

            response = requests.get(
                f"{self.host}/api/tags",
                timeout=5
            )

            return response.status_code == 200

        except Exception:

            return False

    # -------------------------------------------------

    def list_models(self):

        try:

            response = requests.get(
                f"{self.host}/api/tags",
                timeout=10
            )

            response.raise_for_status()

            data = response.json()

            return [
                model["name"]
                for model in data.get("models", [])
            ]

        except Exception as e:

            self.log(e)

            return []

    # -------------------------------------------------

    def generate(self, prompt):

        try:

            payload = {

                "model": self.model,

                "prompt": prompt,

                "stream": False

            }

            self.log("Sending request...")

            response = requests.post(

                f"{self.host}/api/generate",

                json=payload,

                timeout=self.timeout

            )

            response.raise_for_status()

            result = response.json()

            self.log("Response received.")

            return result.get("response", "").strip()

        except requests.exceptions.ConnectionError:

            return (
                "Cannot connect to Ollama.\n"
                "Is Ollama running?"
            )

        except requests.exceptions.Timeout:

            return (
                "Model timeout."
            )

        except Exception as e:

            self.log(e)

            return str(e)