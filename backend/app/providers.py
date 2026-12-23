"""Model providers. To add one: write a function with this signature and register it."""
from collections.abc import Callable
from dataclasses import dataclass

import httpx

from .config import get_settings


@dataclass
class Completion:
    text: str
    input_tokens: int
    output_tokens: int


class ProviderError(Exception):
    def __init__(self, message: str, *, retryable: bool = True):
        super().__init__(message)
        self.retryable = retryable


def _post(url: str, headers: dict, body: dict) -> dict:
    return _send("POST", url, headers, body)


def _send(method: str, url: str, headers: dict, body: dict | None) -> dict:
    try:
        response = httpx.request(method, url, headers=headers, json=body, timeout=get_settings().model_timeout_seconds)
    except httpx.TimeoutException as exc:
        raise ProviderError("The model took too long to respond.") from exc
    except httpx.HTTPError as exc:
        raise ProviderError(f"Could not reach the model provider ({type(exc).__name__}).") from exc
    if response.status_code >= 400:
        try:
            message = response.json()["error"]["message"]
        except Exception:
            message = "no detail given"
        retryable = response.status_code in (408, 409, 429) or response.status_code >= 500
        raise ProviderError(f"Provider error {response.status_code}: {str(message)[:300]}", retryable=retryable)
    try:
        return response.json()
    except ValueError as exc:
        raise ProviderError("The provider returned something that isn't JSON.") from exc


def openai(system: str, prompt: str, model: str, max_tokens: int) -> Completion:
    s = get_settings()
    data = _post(f"{s.openai_base_url}/chat/completions", {"Authorization": f"Bearer {s.openai_api_key}"}, {
        "model": model, "max_completion_tokens": max_tokens,
        "response_format": {"type": "json_object"},
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]})
    try:
        usage = data["usage"]
        return Completion(data["choices"][0]["message"]["content"] or "",
                          usage["prompt_tokens"], usage["completion_tokens"])
    except (KeyError, IndexError, TypeError) as exc:
        raise ProviderError("The provider's reply was missing expected fields.") from exc


def anthropic(system: str, prompt: str, model: str, max_tokens: int) -> Completion:
    s = get_settings()
    data = _post(f"{s.anthropic_base_url}/messages",
                 {"x-api-key": s.anthropic_api_key, "anthropic-version": "2023-06-01"},
                 {"model": model, "max_tokens": max_tokens, "system": system,
                  "messages": [{"role": "user", "content": prompt}]})
    try:
        text = "".join(b["text"] for b in data["content"] if b["type"] == "text")
        return Completion(text, data["usage"]["input_tokens"], data["usage"]["output_tokens"])
    except (KeyError, TypeError) as exc:
        raise ProviderError("The provider's reply was missing expected fields.") from exc


def list_models(provider: str) -> list[str]:
    """Ask the provider which models this key can use. Also proves that the key works. Uses no tokens."""
    s = get_settings()
    url, headers = {
        "openai": (f"{s.openai_base_url}/models", {"Authorization": f"Bearer {s.openai_api_key}"}),
        "anthropic": (f"{s.anthropic_base_url}/models?limit=1000",
                      {"x-api-key": s.anthropic_api_key, "anthropic-version": "2023-06-01"}),
    }[provider]
    return sorted(str(m["id"]) for m in _send("GET", url, headers, None).get("data", []))


PROVIDERS: dict[str, Callable[[str, str, str, int], Completion]] = {"openai": openai, "anthropic": anthropic}


def has_key(provider: str) -> bool:
    return bool(getattr(get_settings(), f"{provider}_api_key", ""))
