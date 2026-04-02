# Radar (v0)

SME public procurement radar: ingest → match → capped daily digest email. Product code lives only here, not under `.agents/`.

**Plan:** [docs/RADAR_IMPLEMENTATION_PLAN.md](../docs/RADAR_IMPLEMENTATION_PLAN.md)  
**Dev notes:** [CLAUDE.md](./CLAUDE.md)

## Quick start

```bash
cd apps/radar
python -m venv .venv
.\.venv\Scripts\activate
pip install -e ".[dev]"
python -m pytest
python -m ruff check src tests alembic
```

Copy `.env.example` to `.env` and set `DATABASE_URL` for local development.

**Local Postgres:** from `apps/radar/`, run `docker compose up -d` (see `CLAUDE.md` for URL and optional connectivity test).

**Migrations:** Alembic revisions `001`–`003` (placeholder, domain schema, source seed). With `DATABASE_URL` set: `python -m alembic upgrade head` from `apps/radar/`. Details: `CLAUDE.md`.

CI: `.github/workflows/radar-ci.yml` runs lint + tests on changes under `apps/radar/` (Postgres integration tests skip unless `DATABASE_URL` is set).
