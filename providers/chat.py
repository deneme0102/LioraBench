import os
from dataclasses import dataclass
from typing import Literal
from urllib.parse import quote, urlsplit

import httpx
from pydantic import Field, model_validator

from benchmark.corpus import Strict

Platform = Literal["openai", "anthropic", "gemini", "ollama", "control", "nvidia"]
GEMINI_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta"
NUMBERED = tuple(f"GEMINI_API_KEY_{i}" for i in range(2, 10))


class Profile(Strict):
    provider: Platform
    model: str = Field(min_length=1, max_length=180)
    base_url: str = ""
    key_env: str | None = Field(default=None, pattern=r"^[A-Z][A-Z0-9_]{0,95}$")
    revision: str | None = None
    input_usd_per_million: float | None = Field(None, ge=0, allow_inf_nan=False)
    output_usd_per_million: float | None = Field(None, ge=0, allow_inf_nan=False)

    @model_validator(mode="after")
    def validate_endpoint(self):
        if self.key_env in ("GEMINI_API_KEY", *NUMBERED) and (
            self.provider != "gemini" or self.base_url != GEMINI_ENDPOINT
        ):
            raise ValueError("Gemini credentials require the official Gemini endpoint")
        if self.key_env == "NVIDIA_API_KEY" and self.provider != "nvidia":
            raise ValueError("NVIDIA_API_KEY requires the NVIDIA adapter")
        if self.key_env and (
            self.key_env.startswith("LIORABENCH_") or self.key_env == "POSTGRES_PASSWORD"
        ):
            raise ValueError("A service credential cannot be used for inference")
        if self.provider == "nvidia" and self.key_env is None:
            self.key_env = "NVIDIA_API_KEY"
        if self.provider == "nvidia" and (
            self.base_url != "https://integrate.api.nvidia.com/v1"
            or self.key_env != "NVIDIA_API_KEY"
        ):
            raise ValueError("Use the NVIDIA endpoint and NVIDIA_API_KEY")
        if self.provider == "control":
            if self.model != "always-A":
                raise ValueError("Unknown calibration control")
            return self
        url = urlsplit(self.base_url)
        if not url.hostname or url.query or url.fragment or url.username or url.password:
            raise ValueError("Supply a base URL without credentials, query or fragment")
        if url.scheme != "https" and not (
            url.scheme == "http"
            and (url.hostname in {"localhost", "127.0.0.1", "::1", "host.docker.internal"})
        ):
            raise ValueError("Remote provider endpoints require HTTPS")
        return self


@dataclass
class Reply:
    text: str
    model_version: str | None
    input_tokens: int | None
    output_tokens: int | None


class ProviderFailure(Exception):
    """Safe, bounded error code for persistence."""


def chat(
    client: httpx.Client,
    profile: Profile,
    system: str,
    prompt: str,
    temperature: float,
    max_tokens: int,
) -> Reply:
    if profile.provider == "control":
        return Reply("A", "always-A-v1", None, None)
    key = os.getenv(profile.key_env, "") if profile.key_env else ""
    if profile.key_env and not key:
        raise ProviderFailure("credential_missing")
    headers = {}
    common = {"model": profile.model, "temperature": temperature}
    messages = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]
    if profile.provider in ("openai", "nvidia"):
        path = "/chat/completions"
        payload = {**common, "messages": messages, "max_tokens": max_tokens}
        if profile.provider == "nvidia":
            payload["chat_template_kwargs"] = {"enable_thinking": False}
        if key:
            headers["Authorization"] = "Bearer " + key
    elif profile.provider == "anthropic":
        path = "/messages"
        headers = {"x-api-key": key, "anthropic-version": "2023-06-01"}
        payload = {**common, "system": system, "messages": messages[1:], "max_tokens": max_tokens}
    elif profile.provider == "gemini":
        path = f"/models/{quote(profile.model, safe='')}:generateContent"
        headers = {"x-goog-api-key": key}
        payload = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
        }
    else:
        path = "/api/chat"
        payload = {
            "model": profile.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
    try:
        response = client.post(profile.base_url.rstrip("/") + path, headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()
        if profile.provider in ("openai", "nvidia"):
            if data["choices"][0].get("finish_reason") == "length":
                raise ProviderFailure("output_limit")
            raw = data["choices"][0]["message"]["content"]
            usage = data.get("usage") or {}
            model, tin, tout = (
                data.get("model"),
                usage.get("prompt_tokens"),
                usage.get("completion_tokens"),
            )
        elif profile.provider == "anthropic":
            if data.get("stop_reason") == "max_tokens":
                raise ProviderFailure("output_limit")
            raw = "".join(x["text"] for x in data["content"] if x.get("type") == "text")
            usage = data.get("usage") or {}
            model, tin, tout = (
                data.get("model"),
                usage.get("input_tokens"),
                usage.get("output_tokens"),
            )
            if tin is not None:
                tin += usage.get("cache_read_input_tokens", 0) + usage.get(
                    "cache_creation_input_tokens", 0
                )
        elif profile.provider == "gemini":
            if data["candidates"][0].get("finishReason") == "MAX_TOKENS":
                raise ProviderFailure("output_limit")
            raw = "".join(
                x.get("text", "")
                for x in data["candidates"][0]["content"]["parts"]
                if not x.get("thought")
            )
            usage = data.get("usageMetadata") or {}
            model, tin, tout = (
                data.get("modelVersion"),
                usage.get("promptTokenCount"),
                usage.get("candidatesTokenCount"),
            )
        else:
            if data.get("done_reason") == "length":
                raise ProviderFailure("output_limit")
            raw = data["message"]["content"]
            model, tin, tout = (
                data.get("model"),
                data.get("prompt_eval_count"),
                data.get("eval_count"),
            )
        if not isinstance(raw, str) or any(
            v is not None and (type(v) is not int or v < 0) for v in (tin, tout)
        ):
            raise ValueError("Invalid provider response")
        if key and (key in raw or key in str(model)):
            raise ProviderFailure("credential_echo")
        if model is not None and not isinstance(model, str):
            raise ValueError("Invalid model revision")
        return Reply(raw, model, tin, tout)
    except httpx.HTTPStatusError as exc:
        raise ProviderFailure(f"http_{exc.response.status_code}") from None
    except httpx.TimeoutException:
        raise ProviderFailure("timeout") from None
    except httpx.RequestError:
        raise ProviderFailure("transport_error") from None
    except (TypeError, ValueError, KeyError, IndexError, AttributeError):
        raise ProviderFailure("response_schema") from None
