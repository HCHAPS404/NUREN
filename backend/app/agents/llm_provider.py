"""Pluggable LLM provider.

NUREN agents target Google ADK + Gemini, but the platform must work
offline (Ollama with an open model), with self-hosted MedGemma, or in
fully mocked mode for CI and demos. This module is the single
swap-point.

All traffic SHOULD flow through Lobster Trap: when `LOBSTER_ENFORCED`
is true (default), the upstream URL is rewritten so the proxy intercepts
the request, applies the policy, and forwards to the real provider.

Usage:
    provider = get_llm_provider()
    text = await provider.generate(prompt="...", model="gemini-2.5-flash")
    obj  = await provider.generate_json(prompt="...", schema=SomeModel)
    vis  = await provider.analyze_image(image_b64=..., system_prompt=...)
"""

from __future__ import annotations

import asyncio
import base64
import json
import re
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any

import httpx
import structlog

from app.core.config import settings

logger = structlog.get_logger("nuren.llm")

# ── Common contract ────────────────────────────────────────────────


class LLMProvider(ABC):
    """Abstract LLM provider. All async methods may raise on transport errors."""

    name: str

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        *,
        model: str | None = None,
        system: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 1024,
        agent_id: str | None = None,
    ) -> str: ...

    async def generate_json(
        self,
        prompt: str,
        *,
        model: str | None = None,
        system: str | None = None,
        agent_id: str | None = None,
    ) -> dict[str, Any]:
        raw = await self.generate(
            prompt,
            model=model,
            system=(system or "")
            + "\nRespond ONLY with a single valid JSON object. No prose.",
            temperature=0.1,
            agent_id=agent_id,
        )
        return _extract_json(raw)

    @abstractmethod
    async def analyze_image(
        self,
        *,
        image_base64: str,
        system_prompt: str,
        user_prompt: str = "Analyze this clinical image.",
        max_retries: int = 2,
        agent_id: str | None = None,
    ) -> str: ...


def _extract_json(text: str) -> dict[str, Any]:
    """Best-effort JSON extraction from LLM output (handles ```json fences)."""
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```\s*$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", text)
        if match:
            return json.loads(match.group(0))
        raise


# ── Mock provider (default, no network) ────────────────────────────


class MockLLMProvider(LLMProvider):
    name = "mock"

    async def generate(
        self,
        prompt: str,
        *,
        model: str | None = None,
        system: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 1024,
        agent_id: str | None = None,
    ) -> str:
        await asyncio.sleep(0.05)
        logger.debug("llm_mock_generate", agent=agent_id, model=model, prompt_len=len(prompt))
        return (
            "[MOCK LLM RESPONSE] "
            "Triage assessment: urgency_score=72, mts_level=NARANJA, "
            "confidence=MEDIUM. Differential considerations include "
            "decompensated heart failure (E2) and COPD exacerbation (E2). "
            "Recommended actions: 12-lead ECG, troponin, BNP, chest X-ray. "
            "This is deterministic placeholder text generated locally — "
            "no real model was called."
        )

    async def analyze_image(
        self,
        *,
        image_base64: str,
        system_prompt: str,
        user_prompt: str = "Analyze this clinical image.",
        max_retries: int = 2,
        agent_id: str | None = None,
    ) -> str:
        await asyncio.sleep(0.05)
        return json.dumps(
            {
                "analysis_timestamp": datetime.now(timezone.utc).isoformat(),
                "analysis_mode": "cloud_full",
                "image_type": "wound",
                "wound_analysis": {
                    "wound_present": True,
                    "wound_type": "laceration",
                    "wound_severity": "partial_thickness",
                    "estimated_area_cm2": 12.5,
                    "tissue_types_present": ["granulation"],
                    "signs_of_infection": False,
                    "infection_indicators": [],
                    "anatomical_location_suggested": "left forearm",
                    "image_quality": "adequate",
                    "confidence": 0.78,
                    "clinical_urgency_suggested": "urgent",
                },
                "overall_clinical_concern": "moderate",
                "key_findings": [
                    "Partial-thickness laceration on left forearm",
                    "No active bleeding visible",
                    "No clinical signs of infection",
                ],
                "recommended_immediate_action": None,
                "analysis_limitations": ["Mock vision provider — not a real analysis"],
                "validation_status": "validated",
            }
        )


# ── Gemini provider (Google AI Studio API) ─────────────────────────


class GeminiLLMProvider(LLMProvider):
    name = "gemini"

    def __init__(self) -> None:
        self.api_key = settings.GEMINI_API_KEY
        # Route through Lobster Trap so the proxy can enforce the policy.
        self.base_url = (
            settings.LOBSTER_TRAP_URL
            if settings.LOBSTER_ENFORCED
            else "https://generativelanguage.googleapis.com"
        )

    async def _post(self, path: str, payload: dict[str, Any], agent_id: str | None) -> dict[str, Any]:
        url = f"{self.base_url}/{path}?key={self.api_key}"
        headers = {
            "Content-Type": "application/json",
            "X-NUREN-Agent": agent_id or "unknown",
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(url, json=payload, headers=headers)
        r.raise_for_status()
        return r.json()

    @staticmethod
    def _extract_text(response: dict[str, Any]) -> str:
        try:
            return response["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError) as exc:
            raise RuntimeError(f"Unexpected Gemini response shape: {exc}") from exc

    async def generate(
        self,
        prompt: str,
        *,
        model: str | None = None,
        system: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 1024,
        agent_id: str | None = None,
    ) -> str:
        mdl = model or settings.GEMINI_FLASH_MODEL
        payload: dict[str, Any] = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }
        if system:
            payload["systemInstruction"] = {"parts": [{"text": system}]}
        data = await self._post(f"v1beta/models/{mdl}:generateContent", payload, agent_id)
        return self._extract_text(data)

    async def analyze_image(
        self,
        *,
        image_base64: str,
        system_prompt: str,
        user_prompt: str = "Analyze this clinical image.",
        max_retries: int = 2,
        agent_id: str | None = None,
    ) -> str:
        mdl = settings.GEMINI_FLASH_MODEL
        for attempt in range(max_retries + 1):
            payload = {
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "contents": [
                    {
                        "role": "user",
                        "parts": [
                            {"text": user_prompt},
                            {"inline_data": {"mime_type": "image/jpeg", "data": image_base64}},
                        ],
                    }
                ],
                "generationConfig": {"temperature": 0.1, "maxOutputTokens": 2048},
            }
            data = await self._post(f"v1beta/models/{mdl}:generateContent", payload, agent_id)
            text = self._extract_text(data)
            try:
                _extract_json(text)
                return text
            except json.JSONDecodeError:
                if attempt == max_retries:
                    return text
                continue
        return text  # unreachable


# ── Ollama provider (local development) ─────────────────────────────


class OllamaLLMProvider(LLMProvider):
    name = "ollama"

    def __init__(self) -> None:
        self.base_url = settings.OLLAMA_BASE_URL
        self.text_model = settings.OLLAMA_MODEL
        self.vision_model = settings.OLLAMA_VISION_MODEL

    async def generate(
        self,
        prompt: str,
        *,
        model: str | None = None,
        system: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 1024,
        agent_id: str | None = None,
    ) -> str:
        payload = {
            "model": model or self.text_model,
            "prompt": prompt,
            "system": system or "",
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            r = await client.post(f"{self.base_url}/api/generate", json=payload)
        r.raise_for_status()
        return r.json().get("response", "")

    async def analyze_image(
        self,
        *,
        image_base64: str,
        system_prompt: str,
        user_prompt: str = "Analyze this clinical image.",
        max_retries: int = 2,
        agent_id: str | None = None,
    ) -> str:
        payload = {
            "model": self.vision_model,
            "prompt": user_prompt,
            "system": system_prompt,
            "images": [image_base64],
            "stream": False,
            "format": "json",
        }
        async with httpx.AsyncClient(timeout=120.0) as client:
            r = await client.post(f"{self.base_url}/api/generate", json=payload)
        r.raise_for_status()
        return r.json().get("response", "")


# ── MedGemma provider (OpenAI-compatible self-hosted) ──────────────


class MedGemmaLLMProvider(LLMProvider):
    name = "medgemma"

    def __init__(self) -> None:
        self.base_url = settings.MEDGEMMA_BASE_URL

    async def generate(
        self,
        prompt: str,
        *,
        model: str | None = None,
        system: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 1024,
        agent_id: str | None = None,
    ) -> str:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        payload = {
            "model": model or settings.MEDGEMMA_27B_MODEL,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            r = await client.post(f"{self.base_url}/chat/completions", json=payload)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]

    async def analyze_image(
        self,
        *,
        image_base64: str,
        system_prompt: str,
        user_prompt: str = "Analyze this clinical image.",
        max_retries: int = 2,
        agent_id: str | None = None,
    ) -> str:
        payload = {
            "model": settings.MEDGEMMA_4B_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"},
                        },
                    ],
                },
            ],
            "temperature": 0.1,
            "max_tokens": 2048,
        }
        async with httpx.AsyncClient(timeout=120.0) as client:
            r = await client.post(f"{self.base_url}/chat/completions", json=payload)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]


# ── Factory ────────────────────────────────────────────────────────


_PROVIDER_CACHE: LLMProvider | None = None


def get_llm_provider() -> LLMProvider:
    """Return the configured LLM provider singleton."""
    global _PROVIDER_CACHE
    if _PROVIDER_CACHE is not None:
        return _PROVIDER_CACHE

    name = settings.LLM_PROVIDER
    mapping: dict[str, type[LLMProvider]] = {
        "mock": MockLLMProvider,
        "gemini": GeminiLLMProvider,
        "ollama": OllamaLLMProvider,
        "medgemma": MedGemmaLLMProvider,
        "vertex": GeminiLLMProvider,  # Vertex uses the same SDK shape via ADK
    }
    cls = mapping.get(name, MockLLMProvider)
    _PROVIDER_CACHE = cls()
    logger.info("llm_provider_initialized", provider=_PROVIDER_CACHE.name)
    return _PROVIDER_CACHE


def reset_provider_cache() -> None:
    """Test helper — drops the cached provider so a new one is built."""
    global _PROVIDER_CACHE
    _PROVIDER_CACHE = None
