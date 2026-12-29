"""Multi-provider LLM client adapters (Gemini, OpenAI, Anthropic, Groq, Sarvam AI)."""

from __future__ import annotations

from typing import Optional, Tuple

import httpx

from app.core import config


def _call_gemini(system_prompt: str, user_prompt: str) -> str:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{config.GEMINI_MODEL}:generateContent?key={config.GEMINI_API_KEY}"
    )
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {"temperature": 0.15, "maxOutputTokens": 700},
    }
    with httpx.Client(timeout=25.0) as client:
        res = client.post(url, json=payload)
        res.raise_for_status()
        data = res.json()
    return data["candidates"][0]["content"]["parts"][0]["text"].strip()


def _call_openai_compat(
    url: str, api_key: str, model: str, system_prompt: str, user_prompt: str
) -> str:
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "temperature": 0.15,
        "max_tokens": 700,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    with httpx.Client(timeout=25.0) as client:
        res = client.post(url, headers=headers, json=payload)
        res.raise_for_status()
        data = res.json()
    return data["choices"][0]["message"]["content"].strip()


def _call_anthropic(system_prompt: str, user_prompt: str) -> str:
    headers = {
        "x-api-key": config.ANTHROPIC_API_KEY,
        "anthropic-version": "2023-06-01",
        "Content-Type": "application/json",
    }
    payload = {
        "model": config.ANTHROPIC_MODEL,
        "max_tokens": 700,
        "temperature": 0.15,
        "system": system_prompt,
        "messages": [{"role": "user", "content": user_prompt}],
    }
    with httpx.Client(timeout=25.0) as client:
        res = client.post("https://api.anthropic.com/v1/messages", headers=headers, json=payload)
        res.raise_for_status()
        data = res.json()
    return data["content"][0]["text"].strip()


def generate_llm_text(system_prompt: str, user_prompt: str) -> Tuple[Optional[str], str]:
    """Call whichever LLM provider is active in backend/.env.

    Returns (text_or_none, provider_name).
    """
    provider = config.active_llm_provider()
    if provider == "local":
        return None, "local"
    try:
        if provider == "gemini":
            return _call_gemini(system_prompt, user_prompt), "gemini"
        if provider == "openai":
            return (
                _call_openai_compat(
                    "https://api.openai.com/v1/chat/completions",
                    config.OPENAI_API_KEY,
                    config.OPENAI_MODEL,
                    system_prompt,
                    user_prompt,
                ),
                "openai",
            )
        if provider == "groq":
            return (
                _call_openai_compat(
                    "https://api.groq.com/openai/v1/chat/completions",
                    config.GROQ_API_KEY,
                    config.GROQ_MODEL,
                    system_prompt,
                    user_prompt,
                ),
                "groq",
            )
        if provider == "sarvam":
            return (
                _call_openai_compat(
                    "https://api.sarvam.ai/v1/chat/completions",
                    config.SARVAM_API_KEY,
                    config.SARVAM_MODEL,
                    system_prompt,
                    user_prompt,
                ),
                "sarvam",
            )
        if provider == "anthropic":
            return _call_anthropic(system_prompt, user_prompt), "anthropic"
    except Exception:
        return None, f"{provider}_error"
    return None, "local"
