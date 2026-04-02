# Radar v0 — implementation plan

**Product:** SME Public Procurement Radar (email-first, €29/mo pilot).  
**Approach:** Approved **Approach A** from office-hours (minimal viable radar).  
**Design source of truth (product):** [GSTACK_DESIGN.md](./GSTACK_DESIGN.md) (in-repo copy of the approved office-hours design). A mirror may still exist under `~/.gstack/projects/sme-pubprocur/`.  
**Repo:** All Radar application code lives under **`apps/radar/`**. Do not implement product logic inside **`.agents/skills/gstack/`** (vendored tooling only).

**Status:** Phase **1** (DB + ORM + migrations + seed) is implemented; **The Assignment** still freezes **sources (2–3), ingest method per source, and v0 profile schema** before ingest/match UI (see §7).

---

## 1. Goals and non-goals

**Goals (v0)**

- Ingest notices from **2–3** official sources (e.g. TED + one national portal — **TBD after freeze**).
- **Dedupe** and store normalized notices with **`source_id` + `parser_version`** on each row.
- **Match** notices to a **structured user profile** (rules-first; optional LLM for **extraction/structuring only**, not legal pass/fail).
- Send a **daily digest email** with **hard cap N** (start **3–7** per pilot), **trust copy** on every send, and **per-notice “verify these 3 things”** bullets.
- **Pilot metrics:** opens/clicks, in-email thumbs (relevant / not), pursuit signals as specified in the design doc; support **pricing review gate** at 30 days.

**Non-goals (v0)**

- Bid submission, win-rate promises, full EU coverage, black-box match scores without explainable inputs, LLM-only eligibility decisions.

---

## 2. Repository layout

```
sme-pubprocur/
├── apps/
│   └── radar/                 # All Radar product code (Python per design note)
│       ├── README.md
│       ├── pyproject.toml     # or requirements.txt + pinned deps
│       ├── src/radar/         # package root (adjust name if you prefer flat layout)
│       └── tests/
├── docs/
│   ├── GSTACK_DESIGN.md      # Approved office-hours design (full copy in-repo)
│   └── RADAR_IMPLEMENTATION_PLAN.md   # this file
└── .agents/skills/gstack/    # Vendored gstack — do not mix Radar domain code here
```

**Rule:** New dependencies, migrations, and CI jobs for Radar are scoped to **`apps/radar/`** (or repo-root CI that only runs `apps/radar` paths).

---

## 3. Architecture (v0 monolith)

```
┌─────────────┐     ┌──────────────────────┐     ┌─────────────────┐
│  Sources    │────▶│ Ingest job(s)       │────▶│ Postgres        │
│  (API/HTML) │     │ fetch → parse       │     │ notices, runs   │
└─────────────┘     │ parser_version      │     └────────┬────────┘
                    └──────────────────────┘              │
                                                          ▼
                    ┌──────────────────────┐     ┌─────────────────┐
                    │ Match + cap N       │◀────│ Profiles,       │
                    │ rules + optional    │     │ subscriptions   │
                    │ LLM extract only    │     └─────────────────┘
                    └──────────┬──────────┘
                               ▼
                    ┌──────────────────────┐     ┌─────────────────┐
                    │ Digest builder      │────▶│ Email provider  │
                    │ + disclaimers       │     │ (transactional)│
                    └──────────────────────┘     └─────────────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │ Events / metrics     │
                    │ (opens, thumbs, …)   │
                    └──────────────────────┘
```

**Scheduler:** Cron on VPS, **APScheduler**, or host-native scheduler calling the same ingest/digest entrypoints. Add **Celery** only if you outgrow one machine and need queues (not v0 default).

**LLM boundary:** Optional LLM for **extraction** (e.g. candidate bullets for “verify”). **No** LLM-only legal eligibility. Labels = **heuristics**, with **fixed disclaimer** in template.

---

## 4. Data model (initial sketch)

Implement in migrations (Alembic or equivalent). Adjust names to your ORM.

| Area | Tables / notes |
|------|----------------|
| Sources | `id`, `name`, `base_url`, `ingest_kind` (api \| scrape), `active` |
| Notices | `id`, `source_id`, `external_id`, `parser_version`, raw ref, `title`, `buyer`, `deadline_at`, `url`, `normalized_fields` (JSONB), `ingested_at`, unique `(source_id, external_id)` |
| Ingest runs | `id`, `source_id`, `started_at`, `finished_at`, `status`, `error_summary`, `fetched_count`, `parsed_ok_count` |
| Profiles | `id`, `user_id`, `profile_json` (v0 schema — **freeze after Assignment**), `updated_at` |
| Subscriptions | `user_id`, `digest_hour` (or timezone + slot), `max_n`, `last_minute_opt_in`, `email` |
| Digest sends | `id`, `user_id`, `sent_at`, `notice_ids[]`, `provider_message_id` |
| Events | `user_id`, `type` (open, click, thumb_up, thumb_down, …), `notice_id`, `metadata`, `created_at` |

**Dedupe:** Enforce at DB with unique constraint; ingest updates **idempotently**.

---

## 5. Implementation phases (order matters)

### Phase 0 — Repo and quality gate

- [x] `git init` at **repo root** if not already (enables CI, diffs, gstack skills that expect git).
- [x] Create **`apps/radar/`** skeleton: package, `pytest`, formatter/linter (ruff optional), **CI workflow** (lint + test on PR).
- [x] Add **`apps/radar/CLAUDE.md`** (or root `CLAUDE.md` section) with: test command (`pytest`), how to run migrations locally, env vars list (DB URL, email API key, feature flags).

### Phase 1 — Database and core models

Split into sub-tasks so each agent session has a clear **done** boundary. Order: **1a → 1b → 1c**. **Status:** Phase **1c** complete (schema + seed + tests on top of Alembic).

**Phase 1a — Postgres locally**

- [x] Docker Compose for Postgres (`apps/radar/docker-compose.yml`).
- [x] Document in **`apps/radar/CLAUDE.md`**: how to start/stop DB, connection URL pattern.
- [x] **`apps/radar/.env.example`**: `DATABASE_URL` (and compose-aligned defaults).
- [x] **Done:** `docker compose up` from `apps/radar/`; connect via `psql`, `radar.db.check_connection`, or optional pytest `tests/test_postgres_local.py` when `DATABASE_URL` is set. No application schema yet (Phase 1b).

**Phase 1b — Migrations tooling + ORM**

- [x] Add SQLAlchemy (or chosen DB layer) and **Alembic** (or equivalent) under `apps/radar/`, wired to `DATABASE_URL`.
- [x] Initial Alembic setup: config, `env.py`, `versions/`; empty or minimal first revision if required by tooling.
- [x] Document in **`CLAUDE.md`**: `alembic upgrade head`, `alembic revision`, how to run against local Docker DB.
- [x] **Done:** `alembic upgrade head` runs successfully against an empty DB (no domain tables yet is OK if the first migration is truly empty; prefer one migration that creates tables only in 1c).

**Phase 1c — Schema + seed + tests**

- [x] Migrations for tables in **§4** (Sources, Notices with unique `(source_id, external_id)`, Ingest runs, Profiles, Subscriptions, Digest sends, Events — names may differ slightly with ORM).
- [x] Seed **`sources`** with **placeholder** rows until design freeze.
- [x] Tests: migration smoke (`test_alembic_migrations.py`), seed + unique constraint (`test_phase1c_schema.py`), ORM metadata (`test_models_metadata.py`).
- [x] Mark Phase **1a–1c** checkboxes above and keep **`CLAUDE.md`** accurate.
- [x] **Done:** `pytest` green; Phase 1 complete for handoff to **Phase 2**.

### Phase 2 — Ingest

- [ ] **Per source:** adapter that returns raw payloads + metadata; **parser** that outputs `NormalizedNotice` with **`parser_version`** string.
- [ ] **HTTP layer:** shared retries, timeouts, backoff, user-agent policy; log **429/rate limit** behavior.
- [ ] **Ingest job:** writes `ingest_runs`, upserts notices; **never** report success if the run died mid-batch without recording failure.
- [ ] **Alerts:** if **zero successful parses** for **N** consecutive runs (or threshold from ops), **notify operator** (email/webhook); do not send digests that pretend “no matches” when ingest is broken (design doc edge case).

### Phase 3 — Match and ranking

- [ ] Rule engine reading **profile_json** + notice fields; unit tests for **empty profile**, **impossible profile**, **deadline &lt; 24h** flag, **multi-language** policy (pick one approach from design doc and test it).
- [ ] Optional **LLM extract** path behind a flag; **fallback** to rules-only row if LLM fails/timeouts.

### Phase 4 — Digest and email

- [ ] Template(s) with **mandatory** trust/legal copy block (snapshot test: every render includes disclaimer).
- [ ] **Cap N**, ordering policy (e.g. deadline then score), **“zero matches week”** email branch, **ingest failure** branch (explain empty vs broken).
- [ ] Transactional provider integration (Postmark/SendGrid class); **double opt-in** where required by your jurisdiction (confirm with counsel).

### Phase 5 — SaaS surface (minimal)

- [ ] Signup, login, **profile editor**, unsubscribe, **feedback links** (signed tokens) mapped to events.
- [ ] Billing: **manual/Stripe** for pilots per design; keep webhook idempotency if Stripe.

### Phase 6 — Metrics and pilot ops

- [ ] Instrument events for **open, click, thumbs**; simple SQL or admin view for **pilot cohort** metrics (design doc success criteria).
- [ ] Runbook: **how to bump `parser_version`**, replay/fix notices, pause source.

### Phase 7 — Deploy

- [ ] One **staging** and one **production** environment; secrets in host or managed store; **DB backups**.
- [ ] Health check: DB + “last successful ingest per source” age.

---

## 6. Testing strategy (non-negotiables)

| Layer | What |
|-------|------|
| Unit | Parsers (fixtures per `parser_version`), dedupe keys, match rules, digest cap N, template disclaimer presence |
| Integration | Fake notices in DB → digest content snapshot; ingest run records failure correctly |
| E2E (staging) | Signup → profile → test digest (pilot path) |
| Eval | If LLM prompts change: golden outputs + optional judge (design: **eval** for prompt changes) |

**Regression:** Any bump to **`parser_version`** for a source gets a **fixture test** so drift is caught in CI.

---

## 7. Blockers and open questions (from design)

**Blocker before coding ingest/match UI:** Complete **The Assignment** (founder observation session) and **freeze:**

- Final **2–3 sources** and **API vs scrape** per source.
- **v0 `profile_json` schema** (minimum fields for one vertical pilot vs horizontal).

**Open (schedule):**

- Legal: scraping/API ToS, email consent, retention, GDPR copy (stub privacy policy + counsel for EU).
- **N** per pilot and exact **digest** schedule (timezone).

---

## 8. Risks and mitigations (execution)

| Risk | Mitigation |
|------|------------|
| HTML/API drift | `parser_version`, tests, alerts on repeated parse failure |
| Silent empty digests on ingest failure | Explicit branch + ops alert (§2 architecture review) |
| Trust / wrong eligibility tone | Template snapshot tests + copy review; no superlatives |
| Scope creep to “platform” | Keep **one** deployable worker + one web app until metrics justify queues/split services |

---

## 9. NOT in scope (this PR / v0)

- Approach B (full institutional queues, audit everything, A/B infra) until justified.
- Channel wedge via consultancies before inbox quality is proven.
- Mobile app, full EU coverage, automated bid submission.

---

## 10. GSTACK REVIEW REPORT

| Review | Trigger | Why | Runs | Status | Findings |
|--------|---------|-----|------|--------|----------|
| CEO Review | `/plan-ceo-review` | Scope & strategy | 0 | — | Optional; design doc APPROVED in office-hours |
| Codex Review | `/codex review` | Independent 2nd opinion | 0 | — | — |
| Eng Review | `/plan-eng-review` | Architecture & tests | 1 | CLEAR (PLAN) | Monolith OK; `apps/radar/` boundary; ingest vs empty digest; test map |
| Design Review | `/plan-design-review` | UI/UX | 0 | — | Run when signup/profile UI is built |

**VERDICT:** Implementation plan aligns with eng review. Re-run **Eng Review** on the first substantial **`apps/radar/`** PR.

---

## 11. Next actions (checklist)

1. Run **The Assignment**; write **freeze decision** (sources + profile schema) into this doc or `docs/RADAR_SCOPE_FREEZE.md`.
2. Phase **1c** is complete (schema + seed + tests on top of Alembic). Next: **Phase 2** (ingest).
3. Build phases **2 → 4** before heavy GTM; **5–6** in parallel once events API is stable.

---

*Last updated: 2026-04-02 — Phase 1c complete (domain schema, placeholder source seed, tests); Phase 2 next (ingest).*
