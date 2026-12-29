# SahayAI — Rajasthan Scheme Guidance & Eligibility Portal

## 1. Backend Setup (Terminal 1)
```bash
cd backend
pip install -r requirements.txt
# Open backend/.env and paste whichever API keys you want to enable (all optional)
uvicorn app.main:app --reload
```
- API Docs (Swagger UI): http://localhost:8000/docs
- Health Check: http://localhost:8000/api/health
- Integrations / Key Status (safe, never leaks values): http://localhost:8000/api/admin/integrations

### Backend Structure
```text
backend/
├── app/
│   ├── main.py              # FastAPI app factory, lifespan, middleware, router mounting
│   ├── core/                # config, security (scrypt + JWT), middleware (rate limit/headers)
│   ├── db/                  # database connection & schema management (SQLite -> Postgres ready)
│   ├── schemas/             # Pydantic request/response models
│   ├── services/            # eligibility engine, schemes registry, LLM, chat, documents, translation
│   └── api/
│       ├── deps.py          # Auth/RBAC dependencies
│       └── v1/
│           ├── router.py    # Root API router
│           └── endpoints/   # health, auth, schemes, user_data, chat, admin
├── supabase/
│   └── schema.sql           # Ready-to-run PostgreSQL schema + RLS enablement
├── tests/                   # pytest suite (conftest, test_eligibility, test_api, test_supabase_adapters)
├── pyproject.toml           # project metadata & pytest config
└── requirements.txt
```

### Supabase & Pinecone Setup (Optional)
The backend runs on local SQLite + keyword retrieval out-of-the-box and automatically upgrades when configured in `backend/.env`:
1. **Supabase Postgres**: Add `DATABASE_URL` (Connect → Session Pooler URI) — `init_db()` auto-creates tables, or run `backend/supabase/schema.sql` in the SQL Editor (includes Row Level Security).
2. **Supabase Storage**: Add `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` (or `SUPABASE_ANON_KEY`), and `SUPABASE_SECRET_KEY` (or `SUPABASE_SERVICE_ROLE_KEY`) for backend-only PDF uploads to the private `scheme-documents` bucket.
3. **Pinecone RAG**: Add `PINECONE_API_KEY` and `PINECONE_INDEX` (create a dense cosine index with **dimension `1024`** for the default `multilingual-e5-large` model — supports Hindi, Hinglish & English with zero extra embedding keys). Published schemes auto-index on save/approve, deleted schemes auto-remove, and `POST /api/admin/rag/reindex` rebuilds the index.

## 2. Frontend Setup (Terminal 2, Node 18+)
```bash
cd frontend
npm install
npm run dev
```
- Open http://localhost:5173

## 3. API Keys Placeholder File
All optional API key slots live in `backend/.env` (template at `backend/.env.example`):
- **AI / LLM Providers**: `GEMINI_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GROQ_API_KEY`, `SARVAM_API_KEY`
- **Voice & Translation**: `ELEVENLABS_API_KEY`, `GOOGLE_TRANSLATE_API_KEY`, `BHASHINI_API_KEY`, `BHASHINI_USER_ID`
- **OCR / PDF**: `AZURE_DOC_INTEL_ENDPOINT`, `AZURE_DOC_INTEL_KEY`, `OCR_SPACE_API_KEY`
- **Vector DB / Search**: `PINECONE_API_KEY`, `QDRANT_URL`, `QDRANT_API_KEY`, `TAVILY_API_KEY`
- **Database / Storage**: `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `CLOUDINARY_URL`
- **Notifications**: `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD`, `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`
- **Security / Monitoring**: `JWT_SECRET_KEY`, `ADMIN_BOOTSTRAP_EMAIL`, `ADMIN_BOOTSTRAP_PASSWORD`, `SENTRY_DSN`

## 4. Run Tests & Production Build
```bash
cd backend && python -m pytest
cd frontend && npm run build
```

`backend/app/services/schemes.py` stays intentionally empty (no fabricated schemes bundled). Add verified official schemes via **Review Console** in the UI or `POST /api/admin/schemes`.
