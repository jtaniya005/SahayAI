# SahayAI

**SahayAI** is a web portal that helps Rajasthan students, families, farmers, and senior citizens discover government welfare schemes, check their eligibility transparently, browse major Rajasthan exams, and track required application documents.

The interface opens in **English** by default and lets users switch to **Hindi** anytime.

> **Disclaimer:** SahayAI is an independent guidance portal, not an official government website. Always verify final eligibility rules and exam dates on the relevant official portal.

---

## What It Does

- **Check Eligibility** — Answer a few simple questions (group, domicile, income, optional marks/age/category) to see whether a scheme is **Likely Eligible**, **Need More Info**, or **Not Eligible**, with rule-by-rule reasons.
- **Browse Schemes** — Search and filter published Rajasthan government schemes by category, save bookmarks, view required documents, and open official apply links.
- **Rajasthan Exams Directory** — Browse major exams across RPSC, RSSB, RBSE, Rajasthan Police, and Rajasthan High Court with qualification, age limit, exam pattern, and official portal links.
- **My Checklist** — Tick off documents as you prepare them before applying. Logged-in users keep their checklist, bookmarks, profile, and check history synced.
- **Floating Assistant** — Quick chat bubble at the bottom-right corner for answering questions about schemes and Rajasthan exams (sign in required to chat and save history).
- **Admin Console (Admin / Reviewer only)** — Upload official PDF circulars, review drafted scheme proposals, manage trusted official sources, and publish or update schemes and exams.

---

## Project Structure

```text
SahayAI/
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI application entrypoint
│   │   ├── core/             # Config, security, and middleware
│   │   ├── db/               # Database layer (SQLite default, PostgreSQL ready)
│   │   ├── schemas/          # Request/response models
│   │   ├── services/         # Eligibility, schemes, exams, chat, documents, storage
│   │   └── api/              # REST API routes under /api
│   ├── supabase/
│   │   └── schema.sql        # Optional PostgreSQL schema with RLS
│   ├── tests/                # Pytest test suite
│   ├── pyproject.toml
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── components/       # UI views and floating chat widget
    │   ├── App.jsx
    │   ├── api.js
    │   ├── i18n.js           # English / Hindi translations
    │   └── styles.css
    └── package.json
```

---

## Prerequisites

- **Python** 3.11+
- **Node.js** 18+

---

## How to Run

### 1. Start the Backend (Terminal 1)

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

- API base URL: http://localhost:8000
- Interactive API docs: http://localhost:8000/docs
- Health check: http://localhost:8000/api/health

> **Environment file:** Copy `backend/.env.example` to `backend/.env` if you want to connect external services (such as a cloud database, document storage, or search). By default, the app runs locally with zero extra setup.

### 2. Start the Frontend (Terminal 2)

```bash
cd frontend
npm install
npm run dev
```

- Open the portal at: http://localhost:5173

---

## Tests & Production Build

Run backend tests:

```bash
cd backend
python -m pytest
```

Build the frontend for production:

```bash
cd frontend
npm run build
```
