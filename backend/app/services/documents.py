"""Document text extraction (PyMuPDF / OCR.space) and LLM rule drafting."""

from __future__ import annotations

import json
import re
from typing import Any, Dict, Optional, Tuple

import httpx

from app.core import config
from app.services.llm import generate_llm_text


def extract_text_from_upload(filename: str, content: bytes) -> Tuple[str, str]:
    """Extract text from uploaded PDF/TXT bytes using PyMuPDF if available."""
    lower = filename.lower()
    if lower.endswith(".txt") or lower.endswith(".md"):
        return content.decode("utf-8", errors="replace").strip(), "plain_text"

    if lower.endswith(".pdf"):
        try:
            import fitz  # PyMuPDF

            doc = fitz.open(stream=content, filetype="pdf")
            pages = []
            for idx, page in enumerate(doc, start=1):
                txt = page.get_text("text").strip()
                if txt:
                    pages.append(f"[Page {idx}]\n{txt}")
            doc.close()
            if pages:
                return "\n\n".join(pages), "pymupdf"
        except Exception:
            pass

        # Optional OCR.space fallback if configured
        if config.OCR_SPACE_API_KEY:
            try:
                with httpx.Client(timeout=35.0) as client:
                    res = client.post(
                        "https://api.ocr.space/parse/image",
                        data={"apikey": config.OCR_SPACE_API_KEY, "language": "eng"},
                        files={"file": (filename, content, "application/pdf")},
                    )
                    res.raise_for_status()
                    parsed = res.json().get("ParsedResults", [])
                    text = "\n\n".join(p.get("ParsedText", "") for p in parsed).strip()
                    if text:
                        return text, "ocr_space"
            except Exception:
                pass
        return "", "pdf_unavailable"

    return content.decode("utf-8", errors="replace").strip(), "fallback_text"


def propose_scheme_json_from_text(
    raw_text: str, source_url: str = ""
) -> Tuple[Optional[Dict[str, Any]], str]:
    """Ask the configured LLM to draft a structured scheme JSON for human review.

    Never auto-publishes; output always goes to pending policy_changes queue.
    """
    if not raw_text.strip():
        return None, "empty_text"
    provider = config.active_llm_provider()
    if provider == "local":
        return None, "needs_llm_key"

    sys_prompt = """Extract government scheme eligibility rules strictly from the provided official text.
Return ONLY valid JSON matching this schema (no markdown fences, no commentary):
{
  "id": "lowercase-slug",
  "groups": ["student"],
  "category": "merit",
  "name": {"hi": "...", "en": "..."},
  "department": {"hi": "...", "en": "..."},
  "summary": {"hi": "...", "en": "..."},
  "version": "v1.0",
  "doc_date": "YYYY-MM-DD",
  "last_checked": "YYYY-MM-DD",
  "official_url": "...",
  "rules": [
    {
      "field": "domicile|course|income|marks|age|gender|category|occupation|is_disabled|land_acres",
      "op": "eq|neq|in|not_in|lte|lt|gte|gt|between|exists",
      "value": "...",
      "label": {"hi": "...", "en": "..."},
      "help": {"hi": "...", "en": "..."},
      "source": {"title": "...", "version": "v1.0", "section": "...", "page": 1, "clause": "...", "url": "..."}
    }
  ],
  "documents": [{"hi": "...", "en": "...", "hint": {"hi": "...", "en": "..."}}],
  "steps": [{"hi": "...", "en": "..."}]
}
If a value is not clearly stated in the text, omit that rule rather than guessing."""
    user_prompt = f"Source URL: {source_url or 'N/A'}\n\nOFFICIAL TEXT:\n{raw_text[:12000]}"
    llm_out, used = generate_llm_text(sys_prompt, user_prompt)
    if not llm_out:
        return None, used
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", llm_out.strip(), flags=re.IGNORECASE)
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else None, used
    except json.JSONDecodeError:
        return None, f"{used}_invalid_json"
