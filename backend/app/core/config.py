"""Centralized environment configuration and safe integration status registry.

Never exposes secret API key values in API responses or logs.
"""

from __future__ import annotations

import os
import secrets
from pathlib import Path
from typing import Any, Dict, List

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None

# Resolve backend/ directory (app/core/config.py -> parents[2] == backend/)
BASE_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BASE_DIR / ".env"

if load_dotenv and ENV_FILE.exists():
    load_dotenv(ENV_FILE, override=False)


def _env(key: str, default: str = "") -> str:
    return (os.getenv(key, default) or "").strip()


def _env_bool(key: str, default: bool = False) -> bool:
    raw = _env(key, "true" if default else "false").lower()
    return raw in {"1", "true", "yes", "on"}


def _env_int(key: str, default: int) -> int:
    try:
        return int(_env(key, str(default)))
    except ValueError:
        return default


APP_TITLE = "SahayAI API"
APP_VERSION = "2.0.0"
APP_DESCRIPTION = "Evidence-backed government scheme guidance portal with human-in-the-loop governance."
APP_ENV = _env("APP_ENV", "development").lower()
APP_HOST = _env("APP_HOST", "0.0.0.0")
APP_PORT = _env_int("APP_PORT", 8000)
CORS_ORIGINS = [
    o.strip()
    for o in _env("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if o.strip()
]
RATE_LIMIT_PER_MINUTE = max(10, _env_int("RATE_LIMIT_PER_MINUTE", 60))
ALLOW_DEV_REVIEWER = _env_bool("ALLOW_DEV_REVIEWER", APP_ENV == "development") and APP_ENV != "production"

# JWT secret: uses .env if set; otherwise generates an ephemeral runtime secret
_RAW_JWT_SECRET = _env("JWT_SECRET_KEY")
JWT_SECRET_CONFIGURED = bool(_RAW_JWT_SECRET)
JWT_SECRET_KEY = _RAW_JWT_SECRET or secrets.token_urlsafe(48)
JWT_EXPIRE_MINUTES = max(30, _env_int("JWT_EXPIRE_MINUTES", 10080))

ADMIN_BOOTSTRAP_EMAIL = _env("ADMIN_BOOTSTRAP_EMAIL").lower()
ADMIN_BOOTSTRAP_PASSWORD = _env("ADMIN_BOOTSTRAP_PASSWORD")

# Database
DATABASE_PATH = _env("DATABASE_PATH", str(BASE_DIR / "sahayai.db"))
if not Path(DATABASE_PATH).is_absolute():
    DATABASE_PATH = str((BASE_DIR / DATABASE_PATH).resolve())
DATABASE_URL = _env("DATABASE_URL")

# LLM / AI Providers
LLM_PROVIDER = _env("LLM_PROVIDER", "auto").lower()
GEMINI_API_KEY = _env("GEMINI_API_KEY")
GEMINI_MODEL = _env("GEMINI_MODEL", "gemini-2.0-flash")
OPENAI_API_KEY = _env("OPENAI_API_KEY")
OPENAI_MODEL = _env("OPENAI_MODEL", "gpt-4o-mini")
ANTHROPIC_API_KEY = _env("ANTHROPIC_API_KEY")
ANTHROPIC_MODEL = _env("ANTHROPIC_MODEL", "claude-3-5-haiku-latest")
GROQ_API_KEY = _env("GROQ_API_KEY")
GROQ_MODEL = _env("GROQ_MODEL", "llama-3.3-70b-versatile")
SARVAM_API_KEY = _env("SARVAM_API_KEY")
SARVAM_MODEL = _env("SARVAM_MODEL", "sarvam-m")

# Voice & Translation
ELEVENLABS_API_KEY = _env("ELEVENLABS_API_KEY")
ELEVENLABS_VOICE_ID = _env("ELEVENLABS_VOICE_ID")
GOOGLE_TRANSLATE_API_KEY = _env("GOOGLE_TRANSLATE_API_KEY")
BHASHINI_API_KEY = _env("BHASHINI_API_KEY")
BHASHINI_USER_ID = _env("BHASHINI_USER_ID")

# OCR / Document Intelligence
AZURE_DOC_INTEL_ENDPOINT = _env("AZURE_DOC_INTEL_ENDPOINT")
AZURE_DOC_INTEL_KEY = _env("AZURE_DOC_INTEL_KEY")
OCR_SPACE_API_KEY = _env("OCR_SPACE_API_KEY")

# Vector DB / Embeddings / Search
EMBEDDING_PROVIDER = _env("EMBEDDING_PROVIDER", "auto").lower()
PINECONE_API_KEY = _env("PINECONE_API_KEY")
PINECONE_INDEX = _env("PINECONE_INDEX")
PINECONE_NAMESPACE = _env("PINECONE_NAMESPACE", "schemes")
PINECONE_EMBED_MODEL = _env("PINECONE_EMBED_MODEL", "multilingual-e5-large")
QDRANT_URL = _env("QDRANT_URL")
QDRANT_API_KEY = _env("QDRANT_API_KEY")
TAVILY_API_KEY = _env("TAVILY_API_KEY")

# Cloud Storage / Supabase
SUPABASE_URL = _env("SUPABASE_URL")
SUPABASE_ANON_KEY = _env("SUPABASE_ANON_KEY") or _env("SUPABASE_PUBLISHABLE_KEY")
SUPABASE_SERVICE_ROLE_KEY = _env("SUPABASE_SERVICE_ROLE_KEY") or _env("SUPABASE_SECRET_KEY")
SUPABASE_STORAGE_BUCKET = _env("SUPABASE_STORAGE_BUCKET", "scheme-documents")
CLOUDINARY_URL = _env("CLOUDINARY_URL")

# Notifications
SMTP_HOST = _env("SMTP_HOST")
SMTP_PORT = _env_int("SMTP_PORT", 587)
SMTP_USER = _env("SMTP_USER")
SMTP_PASSWORD = _env("SMTP_PASSWORD")
SMTP_FROM_EMAIL = _env("SMTP_FROM_EMAIL")
TWILIO_ACCOUNT_SID = _env("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = _env("TWILIO_AUTH_TOKEN")
TWILIO_WHATSAPP_FROM = _env("TWILIO_WHATSAPP_FROM")

# Monitoring
SENTRY_DSN = _env("SENTRY_DSN")


def _is_set(env_name: str) -> bool:
    return bool(os.getenv(env_name, "").strip())


def active_llm_provider() -> str:
    """Resolve the active LLM provider without exposing secrets."""
    available = {
        "gemini": bool(GEMINI_API_KEY),
        "openai": bool(OPENAI_API_KEY),
        "anthropic": bool(ANTHROPIC_API_KEY),
        "groq": bool(GROQ_API_KEY),
        "sarvam": bool(SARVAM_API_KEY),
    }
    if LLM_PROVIDER == "local":
        return "local"
    if LLM_PROVIDER in available and available[LLM_PROVIDER]:
        return LLM_PROVIDER
    if LLM_PROVIDER == "auto":
        for name in ("gemini", "groq", "openai", "anthropic", "sarvam"):
            if available[name]:
                return name
    return "local"


def get_integrations_status() -> Dict[str, Any]:
    """Return non-sensitive metadata about every .env API key slot."""
    items: List[Dict[str, Any]] = [
        {
            "id": "gemini",
            "category": "ai",
            "name": "Google Gemini",
            "env_keys": ["GEMINI_API_KEY", "GEMINI_MODEL"],
            "required_keys": ["GEMINI_API_KEY"],
            "configured": _is_set("GEMINI_API_KEY"),
            "purpose": {
                "hi": "स्रोत-आधारित AI चैट और PDF से नियम निकालने के लिए",
                "en": "Grounded AI chat & PDF rule extraction",
            },
            "docs_url": "https://aistudio.google.com/apikey",
        },
        {
            "id": "openai",
            "category": "ai",
            "name": "OpenAI (GPT / Whisper)",
            "env_keys": ["OPENAI_API_KEY", "OPENAI_MODEL"],
            "required_keys": ["OPENAI_API_KEY"],
            "configured": _is_set("OPENAI_API_KEY"),
            "purpose": {
                "hi": "AI चैट, नियम निष्कर्षण और वॉइस ट्रांसक्रिप्शन",
                "en": "AI chat, rule extraction & Whisper voice transcription",
            },
            "docs_url": "https://platform.openai.com/api-keys",
        },
        {
            "id": "anthropic",
            "category": "ai",
            "name": "Anthropic Claude",
            "env_keys": ["ANTHROPIC_API_KEY", "ANTHROPIC_MODEL"],
            "required_keys": ["ANTHROPIC_API_KEY"],
            "configured": _is_set("ANTHROPIC_API_KEY"),
            "purpose": {
                "hi": "सटीक दस्तावेज़ विश्लेषण और स्रोत-आधारित उत्तर",
                "en": "High-accuracy policy analysis & grounded Q&A",
            },
            "docs_url": "https://console.anthropic.com/settings/keys",
        },
        {
            "id": "groq",
            "category": "ai",
            "name": "Groq Fast LLM",
            "env_keys": ["GROQ_API_KEY", "GROQ_MODEL"],
            "required_keys": ["GROQ_API_KEY"],
            "configured": _is_set("GROQ_API_KEY"),
            "purpose": {
                "hi": "तेज़ और कम लागत वाली AI चैट व Whisper STT",
                "en": "Ultra-fast AI chat & Whisper STT",
            },
            "docs_url": "https://console.groq.com/keys",
        },
        {
            "id": "sarvam",
            "category": "ai",
            "name": "Sarvam AI (Indic)",
            "env_keys": ["SARVAM_API_KEY", "SARVAM_MODEL"],
            "required_keys": ["SARVAM_API_KEY"],
            "configured": _is_set("SARVAM_API_KEY"),
            "purpose": {
                "hi": "हिंदी / हिंग्लिश चैट, वॉइस-टू-टेक्स्ट और बोलकर उत्तर",
                "en": "Hindi / Hinglish chat, Indic STT & TTS",
            },
            "docs_url": "https://dashboard.sarvam.ai/",
        },
        {
            "id": "elevenlabs",
            "category": "voice",
            "name": "ElevenLabs TTS",
            "env_keys": ["ELEVENLABS_API_KEY", "ELEVENLABS_VOICE_ID"],
            "required_keys": ["ELEVENLABS_API_KEY"],
            "configured": _is_set("ELEVENLABS_API_KEY"),
            "purpose": {
                "hi": "प्राकृतिक आवाज़ में उत्तर सुनने के लिए",
                "en": "Natural text-to-speech playback",
            },
            "docs_url": "https://elevenlabs.io/",
        },
        {
            "id": "google_translate",
            "category": "voice",
            "name": "Google Cloud Translate",
            "env_keys": ["GOOGLE_TRANSLATE_API_KEY"],
            "required_keys": ["GOOGLE_TRANSLATE_API_KEY"],
            "configured": _is_set("GOOGLE_TRANSLATE_API_KEY"),
            "purpose": {
                "hi": "योजनाओं व उत्तरों का हिंदी/अंग्रेज़ी/राजस्थानी अनुवाद",
                "en": "Automated multilingual translation",
            },
            "docs_url": "https://console.cloud.google.com/",
        },
        {
            "id": "bhashini",
            "category": "voice",
            "name": "Bhashini (Govt. of India)",
            "env_keys": ["BHASHINI_API_KEY", "BHASHINI_USER_ID"],
            "required_keys": ["BHASHINI_API_KEY", "BHASHINI_USER_ID"],
            "configured": _is_set("BHASHINI_API_KEY") and _is_set("BHASHINI_USER_ID"),
            "purpose": {
                "hi": "भारतीय भाषाओं में अनुवाद व वॉइस सेवा",
                "en": "Indian language translation & voice pipeline",
            },
            "docs_url": "https://bhashini.gov.in/",
        },
        {
            "id": "azure_doc_intel",
            "category": "ocr",
            "name": "Azure Document Intelligence",
            "env_keys": ["AZURE_DOC_INTEL_ENDPOINT", "AZURE_DOC_INTEL_KEY"],
            "required_keys": ["AZURE_DOC_INTEL_ENDPOINT", "AZURE_DOC_INTEL_KEY"],
            "configured": _is_set("AZURE_DOC_INTEL_ENDPOINT") and _is_set("AZURE_DOC_INTEL_KEY"),
            "purpose": {
                "hi": "स्कैन किए गए सरकारी PDF से टेक्स्ट और टेबल निकालने के लिए",
                "en": "OCR & table extraction from scanned govt PDFs",
            },
            "docs_url": "https://portal.azure.com/",
        },
        {
            "id": "ocr_space",
            "category": "ocr",
            "name": "OCR.space",
            "env_keys": ["OCR_SPACE_API_KEY"],
            "required_keys": ["OCR_SPACE_API_KEY"],
            "configured": _is_set("OCR_SPACE_API_KEY"),
            "purpose": {
                "hi": "आसान इमेज / PDF OCR सेवा",
                "en": "Lightweight OCR fallback for scanned PDFs",
            },
            "docs_url": "https://ocr.space/ocrapi",
        },
        {
            "id": "pinecone",
            "category": "rag",
            "name": "Pinecone Vector DB",
            "env_keys": [
                "PINECONE_API_KEY",
                "PINECONE_INDEX",
                "PINECONE_NAMESPACE",
                "PINECONE_EMBED_MODEL",
            ],
            "required_keys": ["PINECONE_API_KEY", "PINECONE_INDEX"],
            "configured": bool(PINECONE_API_KEY and PINECONE_INDEX),
            "purpose": {
                "hi": "बड़े आधिकारिक दस्तावेज़ों की तेज़ सिमैंटिक खोज (हिंदी / अंग्रेज़ी)",
                "en": "Managed vector search for official policy RAG (Hindi / English)",
            },
            "docs_url": "https://www.pinecone.io/",
        },
        {
            "id": "qdrant",
            "category": "rag",
            "name": "Qdrant Vector DB",
            "env_keys": ["QDRANT_URL", "QDRANT_API_KEY"],
            "required_keys": ["QDRANT_URL"],
            "configured": _is_set("QDRANT_URL"),
            "purpose": {
                "hi": "क्लाउड या सेल्फ़-होस्टेड वेक्टर खोज",
                "en": "Cloud or self-hosted vector retrieval",
            },
            "docs_url": "https://qdrant.tech/",
        },
        {
            "id": "tavily",
            "category": "rag",
            "name": "Tavily Web Search",
            "env_keys": ["TAVILY_API_KEY"],
            "required_keys": ["TAVILY_API_KEY"],
            "configured": _is_set("TAVILY_API_KEY"),
            "purpose": {
                "hi": "केवल स्वीकृत सरकारी डोमेन पर नई नीति अपडेट खोज",
                "en": "Allow-listed .gov.in source discovery",
            },
            "docs_url": "https://tavily.com/",
        },
        {
            "id": "supabase",
            "category": "storage",
            "name": "Supabase (Postgres / Storage)",
            "env_keys": [
                "SUPABASE_URL",
                "SUPABASE_PUBLISHABLE_KEY",
                "SUPABASE_ANON_KEY",
                "SUPABASE_SECRET_KEY",
                "SUPABASE_SERVICE_ROLE_KEY",
            ],
            "required_keys": ["SUPABASE_URL", "SUPABASE_ANON_KEY"],
            "configured": bool(SUPABASE_URL and SUPABASE_ANON_KEY),
            "purpose": {
                "hi": "प्रोडक्शन डेटाबेस और PDF स्टोरेज के लिए",
                "en": "Cloud Postgres database & PDF bucket storage",
            },
            "docs_url": "https://supabase.com/",
        },
        {
            "id": "postgres_url",
            "category": "storage",
            "name": "External Database URL",
            "env_keys": ["DATABASE_URL"],
            "required_keys": ["DATABASE_URL"],
            "configured": _is_set("DATABASE_URL"),
            "purpose": {
                "hi": "SQLite की जगह Postgres डेटाबेस जोड़ने के लिए",
                "en": "Optional Postgres connection (SQLite active by default)",
            },
            "docs_url": "https://www.postgresql.org/",
        },
        {
            "id": "cloudinary",
            "category": "storage",
            "name": "Cloudinary Media",
            "env_keys": ["CLOUDINARY_URL"],
            "required_keys": ["CLOUDINARY_URL"],
            "configured": _is_set("CLOUDINARY_URL"),
            "purpose": {
                "hi": "अपलोड किए गए PDF और दस्तावेज़ स्टोरेज के लिए",
                "en": "Optional hosted document/media storage",
            },
            "docs_url": "https://cloudinary.com/",
        },
        {
            "id": "smtp",
            "category": "notify",
            "name": "SMTP Email Alerts",
            "env_keys": ["SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD", "SMTP_FROM_EMAIL"],
            "required_keys": ["SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD"],
            "configured": _is_set("SMTP_HOST") and _is_set("SMTP_USER") and _is_set("SMTP_PASSWORD"),
            "purpose": {
                "hi": "डेडलाइन और नई योजना अपडेट के ईमेल अलर्ट",
                "en": "Deadline reminders & policy update emails",
            },
            "docs_url": "",
        },
        {
            "id": "twilio",
            "category": "notify",
            "name": "Twilio WhatsApp / SMS",
            "env_keys": ["TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_WHATSAPP_FROM"],
            "required_keys": ["TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN"],
            "configured": _is_set("TWILIO_ACCOUNT_SID") and _is_set("TWILIO_AUTH_TOKEN"),
            "purpose": {
                "hi": "नागरिकों को WhatsApp / SMS अलर्ट भेजने के लिए",
                "en": "WhatsApp / SMS deadline notifications",
            },
            "docs_url": "https://www.twilio.com/",
        },
        {
            "id": "jwt_secret",
            "category": "security",
            "name": "Persistent JWT Secret",
            "env_keys": ["JWT_SECRET_KEY"],
            "required_keys": ["JWT_SECRET_KEY"],
            "configured": JWT_SECRET_CONFIGURED,
            "purpose": {
                "hi": "रीस्टार्ट के बाद भी लॉग इन सेशन सुरक्षित रखने के लिए",
                "en": "Keeps user login tokens valid across server restarts",
            },
            "docs_url": "",
        },
        {
            "id": "sentry",
            "category": "security",
            "name": "Sentry Monitoring",
            "env_keys": ["SENTRY_DSN"],
            "required_keys": ["SENTRY_DSN"],
            "configured": _is_set("SENTRY_DSN"),
            "purpose": {
                "hi": "प्रोडक्शन त्रुटि ट्रैकिंग और अलर्ट्स",
                "en": "Error tracking & performance monitoring",
            },
            "docs_url": "https://sentry.io/",
        },
    ]
    configured_count = sum(1 for item in items if item["configured"])
    return {
        "env_file": "backend/.env",
        "env_file_exists": ENV_FILE.exists(),
        "active_llm_provider": active_llm_provider(),
        "configured_count": configured_count,
        "total_count": len(items),
        "app_env": APP_ENV,
        "database_mode": "supabase_postgres" if DATABASE_URL else "sqlite_local",
        "allow_dev_reviewer": ALLOW_DEV_REVIEWER,
        "items": items,
    }
