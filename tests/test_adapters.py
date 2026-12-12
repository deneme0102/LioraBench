import json

import httpx
import pytest

from providers.chat import Profile, ProviderFailure, chat


@pytest.mark.parametrize(
    "vendor,path,body",
    [
        (
            "openai",
            "/v1/chat/completions",
            {
                "choices": [{"message": {"content": "B"}}],
                "usage": {"prompt_tokens": 7, "completion_tokens": 2},
            },
        ),
        (
            "anthropic",
            "/v1/messages",
            {
                "content": [{"type": "text", "text": "B"}],
                "usage": {"input_tokens": 7, "output_tokens": 2},
            },
        ),
        (
            "gemini",
            "/v1/models/m:generateContent",
            {
                "candidates": [{"content": {"parts": [{"text": "B"}]}}],
                "usageMetadata": {"promptTokenCount": 7, "candidatesTokenCount": 2},
            },
        ),
        (
            "ollama",
            "/v1/api/chat",
            {"message": {"content": "B"}, "prompt_eval_count": 7, "eval_count": 2},
        ),
    ],
)
def test_protocol(vendor, path, body, monkeypatch):
    monkeypatch.setenv("TEST_MODEL_KEY", "synthetic-contract-value")

    def handle(request):
        assert request.url.path == path
        assert "system sentinel" in request.content.decode()
        assert "question sentinel" in request.content.decode()
        assert json.loads(request.content)
        header = {
            "openai": "authorization",
            "anthropic": "x-api-key",
            "gemini": "x-goog-api-key",
        }.get(vendor)
        if header:
            assert request.headers[header].endswith("synthetic-contract-value")
        return httpx.Response(200, json=body)

    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        reply = chat(
            client,
            Profile(
                provider=vendor,
                model="m",
                base_url="https://example.org/v1",
                key_env="TEST_MODEL_KEY",
            ),
            "system sentinel",
            "question sentinel",
            0,
            32,
        )
    assert (reply.text, reply.input_tokens, reply.output_tokens) == ("B", 7, 2)


@pytest.mark.parametrize(
    "response,code",
    [
        (httpx.Response(429, text="secret body"), "http_429"),
        (httpx.Response(200, json={}), "response_schema"),
    ],
)
def test_failure_is_sanitized(response, code):
    with (
        httpx.Client(transport=httpx.MockTransport(lambda _: response)) as client,
        pytest.raises(ProviderFailure, match=f"^{code}$"),
    ):
        chat(
            client,
            Profile(provider="openai", model="m", base_url="https://example.org"),
            "s",
            "q",
            0,
            32,
        )
