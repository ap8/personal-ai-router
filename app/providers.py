from __future__ import annotations

import os
from typing import Any

import httpx

from .models import ChatMessage, RouteDecision


class ProviderError(RuntimeError):
    pass


async def _call_ollama(route: RouteDecision, messages: list[ChatMessage], temperature: float) -> str:
    base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    payload = {
        "model": route.model_id,
        "messages": [m.model_dump() for m in messages],
        "stream": False,
        "options": {"temperature": temperature},
    }
    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.post(f"{base_url}/api/chat", json=payload)
        if resp.status_code >= 400:
            raise ProviderError(f"Ollama error {resp.status_code}: {resp.text}")
        data = resp.json()
        return data.get("message", {}).get("content", "").strip()


async def _call_openrouter(
    route: RouteDecision,
    messages: list[ChatMessage],
    temperature: float,
    max_tokens: int,
) -> str:
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise ProviderError("OPENROUTER_API_KEY is not set.")

    payload = {
        "model": route.model_id,
        "messages": [m.model_dump() for m in messages],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.post("https://openrouter.ai/api/v1/chat/completions", json=payload, headers=headers)
        if resp.status_code >= 400:
            raise ProviderError(f"OpenRouter error {resp.status_code}: {resp.text}")
        data: dict[str, Any] = resp.json()
        choices = data.get("choices", [])
        if not choices:
            raise ProviderError("OpenRouter returned no choices.")
        return choices[0]["message"]["content"].strip()


async def call_chat_provider(
    route: RouteDecision,
    messages: list[ChatMessage],
    temperature: float,
    max_tokens: int,
) -> str:
    if route.capability not in {"text", "code"}:
        raise ProviderError(f"Chat endpoint only supports text/code capabilities, got {route.capability}.")

    if route.route == "local" and route.provider == "ollama":
        return await _call_ollama(route, messages, temperature)

    if route.route == "api" and route.provider == "openrouter":
        return await _call_openrouter(route, messages, temperature, max_tokens)

    if route.route == "cloud_gpu":
        raise ProviderError("Cloud GPU chat provider is not wired yet. Use route_hint=local/api for now.")

    raise ProviderError(
        f"No chat provider adapter for provider={route.provider} route={route.route}. "
        "Add adapter in app/providers.py."
    )
