# FindIt AI — Intelligent Lost and Found Management System
### Industrial-Oriented Mini Project Report

> Fill the bracketed fields on the title page for submission.

| | |
|---|---|
| **Project title** | FindIt AI – Intelligent Lost and Found Management System Using Image Similarity and Abstract Object Matching |
| **Student name** | Manoj K |
| **Register / roll no.** | [ … ] |
| **Class / branch** | B.Tech 3rd Year, CSE [ … ] |
| **Institution** | [ College name, Hyderabad ] |
| **Guide** | [ Guide name ] |
| **Academic year** | 2026–27 |

---

## Abstract
FindIt AI is an intelligent web application that helps people recover lost belongings — phones, wallets, bags, ID cards — in colleges, railway stations, malls and offices. Today found items sit in a security room or register and owners rarely learn of it; recovery means visiting counter after counter hoping someone recognises the item. FindIt AI lets users submit a photo and short description of a lost or found item. Deep-learning models (CLIP for images, MiniLM sentence embeddings for text) convert each report into feature vectors; similarity is computed against opposite-type reports and fused with category, location, date and colour signals into one **ranked, explained** match list. When a match crosses a confidence threshold both users are notified automatically. Ownership is confirmed through verification questions only the real owner could answer, an admin desk approves claims and tracks every case from *reported → matched → verified → returned*, and a handover code closes the loop. A dependency-free classical feature mode (colour/texture histograms, perceptual hash, hashing-TF text vectors) guarantees the system runs anywhere, even offline.

**Keywords:** CLIP, Sentence Embeddings, Cosine Similarity, Score Fusion, FastAPI, React, Vector Search, Ownership Verification

---

## 1. Introduction
Losing a wallet, phone or ID card on a large campus or station is a daily event. The found item usually reaches a help desk within hours — and then waits, often forever, because the owner never learns it exists. The bottleneck is not goodwill; it is **discovery and matching**: information is trapped in paper registers, scattered WhatsApp groups and fading notice-board slips, and matching depends on a tired human comparing vague descriptions (“black bag”) by eye.

FindIt AI treats lost-and-found as a **retrieval problem**: every report becomes a searchable vector, and the system ranks the most probable counterpart for every new report, explains *why*, notifies both sides, and verifies ownership before release.

### 1.1 Objectives
1. One-take reporting of lost/found items with photo + text + metadata.
2. Automated image-similarity search (deep embeddings with classical fallback).
3. NLP description matching that tolerates different wording for the same item.
4. Combined, explainable ranking (no black-box single number).
5. Automatic bilateral notifications above a confidence threshold.
6. Ownership verification answering false-claim fraud.
7. Admin tracking of the full case lifecycle to closure.
8. A demo that runs on any lab PC in minutes (≤ 16 GB RAM, optional GPU).

## 2. Existing system and its drawbacks
Manual registers at help desks; notice boards; WhatsApp/social groups; basic portals with photo + keyword search. Drawbacks: manual eye-matching; vague descriptions fit hundreds of items; information scattered across channels; keyword search fails when two people describe the same item differently (“dark bifold wallet” vs “black leather wallet”); no similarity ranking, so users scan long lists; weak/no ownership verification inviting false claims; no lifecycle tracking, so nobody knows what was ever returned.

## 3. Proposed system
A React single-page frontend talks to a FastAPI backend. On ingest, the photo is preprocessed (EXIF rotation fix, resize) and embedded; the title+description+metadata are embedded as text. Vectors and report metadata are stored and indexed. Each new report is compared against opposite-type open reports; six independent signals fuse into a final score with a per-signal explanation. Above the threshold (default 0.62) both parties receive in-app (and optionally email) notifications. A claimant answers verification questions generated from the finder's *private* notes; answers are scored server-side (expected answers never leave the server). Claimant and finder then coordinate through a **monitored in-app message relay** — their email addresses stay hidden, the admin desk can audit every thread, and messages containing phone numbers, emails, UPI handles or off-platform contact words are blocked and logged (the standard off-platform scam pattern). Rejected claimants cannot re-claim the same item, pending claims are capped, duplicate reports are rejected, and admins see each claimant's trust history. An admin approves/rejects, issues a one-time handover code, and marks the item returned — closing both reports.

**Design principle:** matches are ranked *suggestions*, never automatic decisions; a human (admin) always confirms ownership before release.

## 4. System workflow

| Step | Stage | Description |
|---|---|---|
| 1 | Item report submission | Photo + description + category, colour, location, date; plus private verification notes |
| 2 | Image & text processing | Preprocessing, then image embeddings (CLIP) and text embeddings (MiniLM) |
| 3 | Feature indexing | Embeddings + metadata stored for fast similarity search |
| 4 | Similarity matching | New report vs opposite-type reports using image + text vectors |
| 5 | Score fusion & ranking | Weighted fusion with category/location/date/colour → ranked list with explanations |
| 6 | Notification | Both parties notified when confidence ≥ threshold |
| 7 | Ownership verification | Claimant answers owner-only questions; fuzzy scoring; admin decision |
| 8 | Admin tracking & closure | Handover code, status pipeline to *returned*, recovery-rate stats |

## 5. Functional requirements
**FR-1** Register/login (JWT). **FR-2** Report lost/found with photo. **FR-3** Browse/filter board (type, category, location, search, date). **FR-4** Automatic embeddings on ingest. **FR-5** Ranked matches with per-signal breakdown for owners. **FR-6** Bilateral notifications. **FR-7** Verification-question claims with scored answers. **FR-8** Admin: stats, claim approve/reject, handover-code return. **FR-9** Privacy: private fields never exposed publicly. **FR-10** Health/mode reporting so examiners can see which engine is active.

**Non-functional:** runs on modest hardware (CPU-viable); graceful degradation if AI weights unavailable; explainability of every score; portable DB schema (SQLite demo → PostgreSQL/MySQL production by connection string).

## 6. System design

### 6.1 Architecture
```
React SPA ──REST + JWT──▶ FastAPI ─┬─ embeddings/ (CLIP·MiniLM ⇄ classical fallback)
                                   ├─ matching.py (fusion + verification scoring)
                                   ├─ notifications.py (outbox + optional SMTP)
                                   └─ SQLAlchemy ──▶ SQLite │ PostgreSQL(+pgvector) │ MySQL
Images: local uploads/ (demo) → S3 (production, same interface)
Vector search: exact cosine over stored vectors (demo scale) → FAISS/pgvector HNSW (production)
```

### 6.2 Score fusion (the core algorithm)
```
final = 0.38·image + 0.32·text + 0.10·location + 0.08·category + 0.07·date + 0.05·colour
image : cosine(CLIP 512-d)  or classical vector (HSV hist + avg-hash + Sobel directions + channel stats)
text  : cosine(MiniLM 384-d) or hashing-TF vector (hashed uni+bigrams)
location: token containment of place names      date: exp(−days/7)
category: 1.0 exact · 0.5 same family · 0       colour: colour-word overlap (0.5 neutral if unknown)
```
If one side has no photo, the image weight is redistributed instead of penalising the report. Confidence bands: ≥0.80 Very high, ≥0.65 High, ≥0.62 Possible (notify), below = weak/unlikely. Every component is persisted and shown in the UI.

### 6.3 Verification scoring
Canonical questions are generated from the found item's private fields (marks 0.40, contents 0.30, lock-screen 0.20, location+date 0.10, renormalised). Each answer scores `max(token-containment, 0.85·string-ratio)`; the UI shows only bands (*matches / partial / no match*). The admin sees the score and decides; approval issues a 6-character handover code.

### 6.4 Database schema (summary)
`users`(id, name, email, phone, password_hash, role) · `items`(reporter, type, title, description, category, colour, brand, location, event_at, image_path, image/text embeddings + model tags, **private_marks/contents/lockscreen/precise_note**, status) · `matches`(lost_id, found_id, six component scores, final, explanation JSON, notified) · `claims`(found/lost ids, claimant, answers JSON, verify_score, status, handover_code) · `notifications`(user, title, body, kind, channel, read). JSON-typed columns keep the schema portable across SQLite/PostgreSQL/MySQL.

## 7. Technology stack

| Component | Abstract suggestion | Implemented | Justification |
|---|---|---|---|
| Frontend | React.js | **React 19 + Vite** | SPA speed; existing team familiarity |
| Backend | Java Spring Boot *or* Python FastAPI | **FastAPI (Python)** | Embeddings are native Python (PyTorch/sentence-transformers); a JVM bridge would add a service hop for zero benefit |
| Image model | CLIP / CNN-ResNet (PyTorch) | **CLIP ViT-B/32** via transformers (+ classical fallback) | Zero-shot visual semantics; CPU-viable; ResNet features are ImageNet-bound and weaker for “same object, different photo” |
| Text/NLP | Sentence Transformers / embedding API | **all-MiniLM-L6-v2** (+ hashing-TF fallback) | 384-d paraphrase-tuned embeddings, runs on CPU in ms |
| Vector DB | FAISS / Chroma / pgvector | Stored vectors + exact cosine (FAISS/pgvector = documented prod switch) | Exact search is ideal ≤ ~50k reports and needs no service to demo |
| App DB | MySQL | **SQLite** (portable schema) | Zero-install viva/lab demo; one env var to PostgreSQL/MySQL |
| Image storage | Local / S3 | Local `uploads/` → S3-ready | Same path interface |
| Notifications | SMTP / Twilio | In-app outbox always; SMTP when configured (Twilio-ready) | Demo works offline; never fakes a sent email |

## 8. Implementation modules
`embeddings/fallback.py` classical image/text features (numpy+Pillow) · `embeddings/ai_provider.py` lazy, failure-proof CLIP/MiniLM loading · `embeddings/__init__.py` provider facade + model tags · `matching.py` fusion, ranking, notification trigger, verification scoring · `notifications.py` outbox + SMTP thread · routers: `auth` (PBKDF2-SHA256 + JWT), `items` (ingest pipeline), `claims` (question generation & scoring), `admin` (stats, decisions, handover), `notifications` · React pages: Home, Board, Report (drag-drop upload), Detail (matches + claim wizard), My Items, Notifications, Admin Desk · `seed.py` + `demo_images.py` reproducible demo data (PIL-drawn items, paraphrased pair descriptions).

## 9. Testing
- **Unit tests** (`tests/test_matching.py`): text-vector ordering, stop-word handling, category/location scores, answer scoring — *all pass*.
- **End-to-end smoke test** (`tests/smoke_test.py`, 30 checks): seeding → login → top match is the correct pair → new upload creates a strong match → correct claim answers score **0.98** vs wrong answers **0.20** → monitored messaging delivered, contact-info message **blocked (422) and withheld from the recipient while visible in the admin audit**, outsider thread access denied (403) → claimant attaches a **bill/receipt photo**, visible to the admin → re-claim after rejection and duplicate reports rejected (409) → admin approval issues handover code → return closes the case → notifications delivered → public API leaks no private fields — *all pass*.
- **Pair evaluation** (`tests/evaluate_pairs.py`) on **real photographs** (Openverse/Wikimedia, licensed — see `backend/seed_photos/CREDITS.md`): for each of the 8 seeded lost items, the true found pair ranks **#1 (8/8 = 100% top-1)** in classical mode and in CLIP+MiniLM mode (scores 0.72–0.94). Two deliberate hard cases are seeded: the sunglasses owner has **no photo** (still #1 at 0.94 on text+place+date) and the bottle owner **forgot the exact place** (still #1 at 0.77). ID-card items use a generated sample image instead of real ID photos, for privacy. (Caveats in §10.)

## 10. Results and discussion
The system demonstrates the full abstract workflow end-to-end on real photographs (a different photo per side of each pair, as in real life — hence the spread 0.72–0.94 rather than near-1.0). Honest limitations: (1) seed pairs are still curated examples with paraphrased-but-similar descriptions, so 8/8 top-1 overstates messy real-world accuracy; (2) exact cosine search is O(n) per query, fine for campus/station scale, with FAISS/pgvector as the documented scaling path; (3) verification scoring is lexical — a future upgrade can embed answers with MiniLM for semantic checking, and bill photos can be OCR-checked for name/amount instead of eyeballed by the desk; (4) threshold 0.62 is a tunable operating point trading recall vs. notification noise.

## 11. Applications
College campuses, railway/metro stations, airports, malls, corporate offices, event venues — any organisation drowning in found items and paper registers.

## 12. Future scope
pgvector/FAISS ANN indexing · S3 + CDN images · SMS/WhatsApp notifications · semantic answer scoring · CLIP zero-shot auto-tagging of category/colour · duplicate-report merging · multilingual descriptions (multilingual MiniLM) · OCR on ID cards/photos · mobile app · role-based desk accounts per venue.

## 13. Conclusion
FindIt AI converts a slow manual ritual into an automated, explainable, fraud-resistant workflow. By combining deep embeddings with a guaranteed classical fallback, score fusion with human-readable reasons, and verification-gated handover, it delivers the abstract's promises in a system that runs anywhere — from a viva laptop to a production deployment.

## References
1. Radford et al., *Learning Transferable Visual Models from Natural Language Supervision (CLIP)*, ICML 2021.
2. Reimers & Gurevych, *Sentence-BERT*, EMNLP 2019. 3. Johnson et al., *Billion-scale similarity search with GPUs (FAISS)*, 2019.
4. FastAPI documentation; PyTorch & Hugging Face Transformers documentation; React & Vite documentation.

---

## Viva Q&A (expected questions)
**Q: Why cosine similarity?** Vectors are length-normalised; cosine measures direction (semantic closeness) independent of description length/photo brightness scale. **Q: Why fuse six signals instead of pure CLIP?** Text paraphrases, place and time disambiguate visually similar items ("black bag" problem); each signal's score is shown, so ranking is auditable. **Q: CLIP vs ResNet CNN?** CLIP aligns vision with language and generalises to unseen object types zero-shot; ResNet features encode ImageNet classes only. **Q: How does it scale to lakhs of reports?** Store vectors in pgvector with HNSW or FAISS ANN; fusion/ranking code unchanged. **Q: Why SQLite when abstract says MySQL?** Zero-install demo + portable schema; production switch is one env var — examiners run it in 60 seconds anywhere. **Q: False claims?** Private-note questions + fuzzy scoring + admin decision + handover code; expected answers never leave the server. **Q: Photo missing?** Image weight redistributes to text/metadata instead of failing. **Q: Threshold choice?** 0.62 balances recall/noise; configurable, bands shown to users. **Q: Model upgrade later?** Vectors carry model tags; stale rows auto re-embed. **Q: Security?** PBKDF2-SHA256 hashing, JWT, role checks, private fields stripped from public serializers. **Q: No internet/GPU in lab?** Classical fallback mode needs neither — press demo only. **Q: Biggest limitation?** Lexical (not semantic) verification scoring and O(n) exact search — both have documented upgrade paths (§12).
