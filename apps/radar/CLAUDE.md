# Radar (`apps/radar`)

## Commands

```bash
cd apps/radar
python -m venv .venv
# Windows: .venv\Scripts\activate
# Unix:    source .venv/bin/activate
pip install -e ".[dev]"
python -m pytest
python -m ruff check src tests
python -m ruff format --check src tests
```

On Windows, if `pytest` / `ruff` are not on `PATH`, use `python -m pytest` and `python -m ruff` as above.

## Testing

- **Unit / integration:** `pytest` (config in `pyproject.toml`, tests under `tests/`).
- After adding Alembic: document `alembic upgrade head` here.

## Environment variables (planned)

Set via `.env` locally (never commit `.env`). Copy from `.env.example` when it exists.

| Variable | Purpose |
|----------|---------|
| `DATABASE_URL` | Postgres connection string (e.g. `postgresql://user:pass@localhost:5432/radar`) |
| `EMAIL_API_KEY` | Transactional provider (Postmark/SendGrid class) |
| `RADAR_ENV` | `development` \| `staging` \| `production` |
| `LLM_EXTRACTION_ENABLED` | Optional; `0`/`1` when LLM extraction is added |

## Migrations

Not wired yet (Phase 1). When Alembic lands: run migrations from `apps/radar/` after `DATABASE_URL` is set; document upgrade/downgrade here.
