"""Translation and speech-to-text service adapters."""

from __future__ import annotations

from typing import Any, Dict

import httpx

from app.core import config
from app.services.llm import generate_llm_text


def translate_text(text: str, target_lang: str) -> Dict[str, Any]:
    """Translate text using Google Translate API or active LLM key if configured."""
    if config.GOOGLE_TRANSLATE_API_KEY:
        try:
            with httpx.Client(timeout=20.0) as client:
                res = client.post(
                    f"https://translation.googleapis.com/language/translate/v2?key={config.GOOGLE_TRANSLATE_API_KEY}",
                    json={"q": text, "target": target_lang},
                )
                res.raise_for_status()
                translated = res.json()["data"]["translations"][0]["translatedText"]
                return {"status": "ok", "provider": "google_translate", "text": translated}
        except Exception as exc:
            return {"status": "error", "provider": "google_translate", "detail": str(exc)}

    llm_out, used = generate_llm_text(
        f"Translate the user's text faithfully into {'Hindi' if target_lang == 'hi' else 'English'}. Return only the translation.",
        text,
    )
    if llm_out:
        return {"status": "ok", "provider": used, "text": llm_out}

    return {
        "status": "needs_key",
        "provider": "none",
        "required_keys": [
            "GOOGLE_TRANSLATE_API_KEY",
            "GEMINI_API_KEY",
            "OPENAI_API_KEY",
            "GROQ_API_KEY",
            "SARVAM_API_KEY",
        ],
        "message": "Add GOOGLE_TRANSLATE_API_KEY or any LLM API key in backend/.env to enable translation.",
    }
