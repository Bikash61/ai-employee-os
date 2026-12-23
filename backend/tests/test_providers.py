"""Checks both adapters over real HTTP against a local server that answers in each provider's format."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from app import providers
from app.config import get_settings


@pytest.fixture
def server(monkeypatch):
    seen, reply = [], {}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            self.answer(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))

        def answer(self, received):
            seen.append((self.path, {k.lower(): v for k, v in self.headers.items()}, received))
            body = json.dumps(reply["body"]).encode()
            self.send_response(reply.get("status", 200))
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            self.answer({})

        def log_message(self, *args):
            pass

    http = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{http.server_port}"
    for name in ("openai", "anthropic"):
        monkeypatch.setattr(get_settings(), f"{name}_base_url", url)
        monkeypatch.setattr(get_settings(), f"{name}_api_key", "secret")
    yield seen, reply
    http.shutdown()


def test_openai(server):
    seen, reply = server
    reply["body"] = {"choices": [{"message": {"content": "hi"}}], "usage": {"prompt_tokens": 7, "completion_tokens": 2}}
    assert providers.openai("sys", "ask", "m", 500) == providers.Completion("hi", 7, 2)
    path, headers, body = seen[0]
    assert path == "/chat/completions" and headers["authorization"] == "Bearer secret"
    assert body["max_completion_tokens"] == 500 and body["messages"][0]["role"] == "system"


def test_anthropic(server):
    seen, reply = server
    reply["body"] = {"content": [{"type": "text", "text": "hi"}], "usage": {"input_tokens": 7, "output_tokens": 2}}
    assert providers.anthropic("sys", "ask", "m", 500) == providers.Completion("hi", 7, 2)
    assert seen[0][0] == "/messages" and seen[0][1]["x-api-key"] == "secret" and seen[0][2]["system"] == "sys"


@pytest.mark.parametrize("status, retryable", [(429, True), (500, True), (401, False), (400, False)])
def test_errors(server, status, retryable):
    server[1].update(status=status, body={"error": {"message": "nope"}})
    with pytest.raises(providers.ProviderError, match="nope") as caught:
        providers.openai("s", "p", "m", 1)
    assert caught.value.retryable is retryable


def test_malformed_success(server):
    server[1]["body"] = {"unexpected": True}
    with pytest.raises(providers.ProviderError, match="missing expected"):
        providers.openai("s", "p", "m", 1)


@pytest.mark.parametrize("provider, header", [("openai", "authorization"), ("anthropic", "x-api-key")])
def test_model_lists(server, provider, header):
    seen, reply = server
    reply["body"] = {"data": [{"id": "b"}, {"id": "a"}]}
    assert providers.list_models(provider) == ["a", "b"]
    assert seen[0][0].startswith("/models") and "secret" in seen[0][1][header]
