# Contributing to FindIt AI

Team suggestions, bug reports and PRs are welcome — this is a college mini-project
that we plan to keep developing.

## Run it locally (5 minutes)
See the **Quick start** section in [README.md](README.md). Short version:

```powershell
# backend
cd backend ; python -m venv .venv ; .\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python -m uvicorn app.main:app --port 8000
# frontend (second terminal)
cd frontend ; npm install ; npm run dev
```

Demo logins: `admin@findit.ai / admin123`, `aarav@demo.in / demo123` (seed data only — never real secrets).

## Before opening a PR
- Backend: `cd backend` then run `tests\test_matching.py` and `tests\smoke_test.py` — both must pass.
- Frontend: `cd frontend` then `npm run build` must pass.
- Do **not** commit: `.env`, database files (`*.db`), `backend/.venv`, `node_modules`, `models/hf` (AI weights), or generated uploads. They are in `.gitignore` — keep it that way.
- New seed photos must be CC-licensed with credits in `backend/seed_photos/CREDITS.md` (never real ID cards or people's private documents).

## Good first suggestions
OCR bill verification, semantic (embedding-based) verification-answer scoring, WhatsApp/SMS notifications, pushing the matcher to pgvector/FAISS, and a real-object test set from our own campus desk.

Open an issue first for anything big so we don't duplicate work. Thanks!
