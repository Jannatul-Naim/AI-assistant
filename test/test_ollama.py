import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from ai.ollama_client import OllamaClient, OllamaError, ToolsNotSupported


@pytest.fixture
def server():
    """A local server that answers like Ollama."""

    class Handler(BaseHTTPRequestHandler):

        def do_POST(self):
            size = int(self.headers["Content-Length"])
            http.request = json.loads(self.rfile.read(size))
            self.answer(*http.reply)

        def do_GET(self):
            self.answer(200, {"models": [{"name": "a"}, {"name": "b"}]})

        def answer(self, status, body):
            data = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    http = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=http.serve_forever, args=(0.05,), daemon=True).start()
    yield http
    http.shutdown()


def client(server):
    return OllamaClient(f"http://127.0.0.1:{server.server_port}", "a", timeout=5)


def test_chat_and_models(server):

    server.reply = (200, {"message": {"role": "assistant", "content": "Hi"}})

    assert client(server).chat([], tools=[{"x": 1}])["content"] == "Hi"
    assert server.request["tools"] == [{"x": 1}]
    assert client(server).list_models() == ["a", "b"]


def test_errors(server):

    server.reply = (400, {"error": "llama3 does not support tools"})
    with pytest.raises(ToolsNotSupported):
        client(server).chat([])

    server.reply = (404, {"error": "model not found"})
    with pytest.raises(OllamaError, match="ollama pull"):
        client(server).chat([])


def test_proxy_is_not_used(server, monkeypatch):

    monkeypatch.setenv("http_proxy", "http://127.0.0.1:1")
    monkeypatch.setenv("no_proxy", "localhost")

    assert client(server).check_connection()


def test_not_running():

    offline = OllamaClient("http://127.0.0.1:1", "a")

    assert offline.check_connection() is False
    assert offline.list_models() == []

    with pytest.raises(OllamaError, match="cannot connect"):
        offline.chat([])
