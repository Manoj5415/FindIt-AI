# 🔍 FindIt AI — Intelligent Lost & Found Management System

Photo + one-line description in → **ranked, explained matches** out. Built for the
Industrial-Oriented Mini Project: computer vision + NLP + database design in one
automated workflow, replacing the security-room register and notice board.

**Live demo:** frontend `http://localhost:5173` · backend API docs `http://localhost:8000/docs`

## 🌐 Public deployment (share with the team)
- **App:** https://manoj5415.github.io/FindIt-AI/ (GitHub Pages, served from the `gh-pages` branch)
- **Backend:** https://findit-ai-7u9t.onrender.com · API docs: https://findit-ai-7u9t.onrender.com/docs
- Demo logins: `aarav@demo.in / demo123` · admin `admin@findit.ai / admin123`
- Free-tier notes: Render spins down when idle (first visit ~1 min to wake); data resets on redeploy and auto-reseeds; hosted backend runs the classical fallback engine (local runs full CLIP+MiniLM). The frontend build bakes `VITE_API_URL` at build time — rebuild + push `gh-pages` if the backend URL ever changes.

---

## ⚡ Quick start (Windows)

```powershell
# 1) Backend (one-time setup)
cd H:\STARTUP\FindIt-AI\backend
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt

# 2) Frontend (one-time setup)
cd ..\frontend
npm install

# 3) Run everything (from project root)
..\start_all.ps1        # or run .\start_all.ps1
```
First backend start auto-seeds 5 demo users + 19 reports (8 lost↔found pairs). No database server needed.

Manual alternative:
```powershell
# backend window
cd H:\STARTUP\FindIt-AI\backend ; .\.venv\Scripts\python -m uvicorn app.main:app --port 8000
# frontend window
cd H:\STARTUP\FindIt-AI\frontend ; npm run dev
```

### Demo accounts
| Role | Email | Password |
|---|---|---|
| Admin desk | `admin@findit.ai` | `admin123` |
| Lost a wallet (Aarav) | `aarav@demo.in` | `demo123` |
| Found it (Priya) | `priya@demo.in` | `demo123` |
| Extra users | `rohan@demo.in`, `sneha@demo.in` | `demo123` |

---

## 🎬 5-minute viva demo script

1. **Login as Aarav** → *My items* → open **“Black wallet with white sticker”**.
   Show the ranked matches: the found wallet is #1 with an explained breakdown
   (photo 53% · words 48% · place 100% · time 87% · category ✓ · colour ✓).
2. Click **Claim this** → answer from memory: *“round white sticker with a gold star”*,
   *“500-rupee note and blue canteen card”*, *“Central Library entrance”* → score ≈ 90%+.
   (Try a wrong answer on another item live — it scores ≈ 20%.)
3. Still as Aarav: *My items → Messages* on the claim — chat with the finder **inside FindIt**
   (emails/phones stay hidden). Try typing a phone number or “WhatsApp me”: it is **blocked**
   and logged for the admin. The admin desk can read every thread (monitored relay).
4. **Logout → login as admin** → Admin desk → verification queue (claimant trust history shown) → **Approve** (a 6-char
   handover code is issued and both users are notified).
4. Admin → **Handover**: type the code → *Mark returned*. Both reports close; recovery stats update.
5. *(Optional, wow moment)* Report a **new found wallet** as Priya with a phone photo —
   Aarav instantly gets a match notification at ≥ 62%.

More reporting: *Report item* → lost/found toggle, drag-and-drop photo, filters on the Board.

---

## 🧠 How matching works

Every report is converted to vectors, then lost↔found pairs are scored by **explainable fusion**:

| Signal | Weight | How |
|---|---|---|
| Photo similarity | **0.38** | cosine of image embeddings |
| Description similarity | **0.32** | cosine of text embeddings (paraphrase-aware) |
| Location | 0.10 | place-name token containment |
| Category | 0.08 | exact / same-family / different |
| Date proximity | 0.07 | exp decay over days apart |
| Colour | 0.05 | colour-word overlap |

Final score ≥ **0.62** (configurable) → both users are notified automatically.
Scores are *suggestions with reasons* — an admin verifies ownership before handover.

### Two embedding engines (auto-switching)
- **AI mode** (when torch is installed): **CLIP ViT-B/32** for images, **MiniLM**
  (`all-MiniLM-L6-v2`) for text. Install: `pip install -r requirements-ai.txt --index-url https://download.pytorch.org/whl/cu124`
  then **restart the backend**. Weights download once into `models\hf\` (offline after that).
- **Classical fallback** (always works, zero downloads): HSV histogram + average-hash +
  Sobel edge-direction features for images; signed hashing TF vectors for text.
  Force it anytime with `FINDIT_EMBEDDING_MODE=fallback`.

Every stored vector carries its model tag; switching engines re-embeds stale rows
automatically at match time — the standard model-upgrade pattern.

### Real photos, bills & imperfect inputs (built for reality)
- Seed data uses **real photographs** fetched from Openverse/Wikimedia Commons
  (`backend/fetch_real_photos.py`, licences in `backend/seed_photos/CREDITS.md`) — two *different*
  photos per lost/found pair, like real life. ID-card items deliberately keep a generated sample
  image: real ID photos contain people's personal data.
- **Bills as proof:** a claimant can attach a purchase-bill/receipt photo to their claim
  (*My items → Attach bill photo*). The desk sees the thumbnail in the verification queue and
  checks name/date/item before approving; the finder is notified too.
- **Forgotten place? No usable photo?** Both are optional and the matcher degrades gracefully:
  missing photo → image weight redistributes to text/place/date; missing place → neutral score.
  Live examples in the seed data: the sunglasses owner posted **no photo** (still ranked #1,
  0.94) and the bottle owner **doesn't remember the room** (still #1, 0.77). The report form
  has description helper chips (+colour, +brand, +mark…) for users who struggle to describe.

### Monitored communication & anti-cheat (built for real-world misuse)
- After a claim, loser ↔ finder **message through FindIt only** — email addresses stay hidden;
  the recipient also gets an email alert when SMTP is configured (`.env.example`).
- The admin desk **monitors every thread** and sees blocked attempts.
- Messages containing **phone numbers, emails, UPI handles, or “WhatsApp/call me”** are blocked
  server-side, never delivered, and stored as evidence — this kills the classic off-platform scam.
- Verification answers are checked against the finder's *private* notes; a **rejected claimant
  cannot re-claim the same item**, pending claims are capped at 3 per user, duplicate reports are
  rejected, and the admin sees each claimant's **trust history** (returned/rejected counts) before
  approving. Nothing is handed over without a one-time handover code.

---

## 🏗️ Architecture

```
React (Vite) ──REST/JSON+JWT──▶ FastAPI ──▶ SQLAlchemy ──▶ SQLite (demo) / PostgreSQL (prod)
   │                              │  ├─ embeddings/  CLIP·MiniLM  ⇄  classical fallback
   │                              │  ├─ matching.py  score fusion + verification scoring
   │                              │  └─ notifications.py  in-app outbox (+ optional SMTP email)
   └─ uploads served at /uploads        seed/demo data: app/seed.py + app/demo_images.py (PIL-drawn items)
```

**Stack vs. abstract:** React ✓ · Python FastAPI (embeddings are native Python — Java would need a bridge) ·
CLIP ✓ · Sentence Transformers ✓ · SQLite demo DB with portable schema → Postgres+pgvector/MySQL
via one env var · local uploads → S3 via one env var · in-app + SMTP notifications (Twilio-ready).

## 🔌 API (base `/api`, OpenAPI at `/docs`)
`POST /auth/register|login` · `GET /auth/me` · `POST /items` (multipart) · `GET /items` (filters) ·
`GET /items/mine` · `GET /items/{id}` · `GET /items/{id}/matches` · `GET /items/{id}/verification-questions` ·
`POST /items/{id}/claim` · `GET /claims/mine|incoming` · `GET|POST /claims/{id}/messages` (monitored relay) ·
`GET /notifications` · `GET /admin/stats|claims|items` · `GET /admin/claims/{id}/messages` (audit) ·
`PATCH /admin/claims/{id}` · `POST /admin/items/{id}/return` · `GET /health`

## ✅ Tests (all passing)
```powershell
cd backend
.\.venv\Scripts\python tests\test_matching.py     # unit: vectors, category, location, answer scoring
.\.venv\Scripts\python tests\smoke_test.py        # E2E: seed→login→match #1→claim 98% vs 20%→handover
.\.venv\Scripts\python tests\evaluate_pairs.py    # all 8 seeded pairs: true match ranked #1 (8/8)
```
> Verified in **both engines**: classical fallback 8/8 (scores 0.61–0.72) and
> **CLIP + MiniLM 8/8 (scores 0.88–0.96**; wallet pair: image 0.96 · text 0.84 → final 0.92).
> On this machine the AI weights are already downloaded to `models\hf\` — restart-to-activate only after a *fresh* AI install.

## 📁 Structure
```
FindIt-AI/
├─ backend/app/        FastAPI app (routers/, embeddings/, matching.py, seed.py, demo_images.py)
├─ backend/tests/      unit + smoke + pair evaluation
├─ frontend/src/       React app (pages/, components.jsx, api.js, styles.css)
├─ docs/PROJECT_REPORT.md   mini-project report + viva Q&A
├─ models/hf/          downloaded AI weights (after AI install)
└─ start_all.ps1       one-click launcher
```

## 🚀 Going to production (documented switches, zero code rewrites)
Postgres+pgvector (`FINDIT_DATABASE_URL=postgresql+psycopg://…`, embeddings → `vector` columns + HNSW index) ·
S3 image storage · SMTP/Twilio keys in env · FAISS/Chroma when reports exceed ~50k ·
Docker + reverse proxy. Reset demo anytime: delete `backend\findit.db` and restart (re-seeds).

## 🔐 Privacy & safety notes
Private verification fields (marks/contents/lock-screen) are **never** returned by public APIs —
only hashed-scored server-side with banded feedback. Passwords: PBKDF2-SHA256 (260k rounds).
JWT auth; admin-only claim decisions; items are released only against a verified handover code.
Demo secret/passwords in `.env.example` must be changed for any real deployment.
