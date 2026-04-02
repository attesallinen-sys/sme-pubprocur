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
python -m ruff check src tests
```

Copy `.env.example` to `.env` when you add DB and email (see `CLAUDE.md`).

CI: `.github/workflows/radar-ci.yml` runs lint + tests on changes under `apps/radar/`.
