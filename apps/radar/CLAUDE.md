# Radar (`apps/radar`)

## Commands

```bash
cd apps/radar
python -m venv .venv
# Windows: .venv\Scripts\activate
# Unix:    source .venv/bin/activate
pip install -e ".[dev]"
python -m pytest
python -m ruff check src tests alembic
python -m ruff format --check src tests alembic
```

On Windows, if `pytest` / `ruff` are not on `PATH`, use `python -m pytest` and `python -m ruff` as above.

## Local Postgres (Docker Compose — Phase 1a)

From **`apps/radar/`** (where `docker-compose.yml` lives):

```bash
docker compose up -d
docker compose ps
```

Stop and remove containers (data volume is kept unless you remove it explicitly):

```bash
docker compose down
```

Remove the named volume as well (wipes local DB files):

```bash
docker compose down -v
```

**Connection URL pattern** (matches the compose file defaults):

```text
postgresql://radar:radar_dev@localhost:5432/radar
```

SQLAlchemy is configured to use the **psycopg (v3)** driver: bare `postgresql://` URLs are rewritten to `postgresql+psycopg://` in code (`radar.db.normalize_database_url`). You may set `DATABASE_URL` explicitly to `postgresql+psycopg://...` if you prefer.

Set `DATABASE_URL` to that value (see `.env.example`). On Windows PowerShell:

```powershell
$env:DATABASE_URL = "postgresql://radar:radar_dev@localhost:5432/radar"
```

**Quick connectivity check** (after the container is healthy):

```bash
python -c "import os; from radar.db import check_connection; check_connection(os.environ['DATABASE_URL'])"
```

Or with `psql` if installed:

```bash
psql "postgresql://radar:radar_dev@localhost:5432/radar" -c "SELECT 1"
```

**Integration tests** (skipped in CI unless `DATABASE_URL` is set):

```bash
# With DATABASE_URL exported:
python -m pytest tests/test_postgres_local.py -v
python -m pytest tests/test_alembic_migrations.py tests/test_phase1c_schema.py -v
```

Default `pytest` does not require Postgres; DB-backed tests skip when `DATABASE_URL` is unset.

## Testing

- **Unit / integration:** `pytest` (config in `pyproject.toml`, tests under `tests/`).
- **Postgres:** optional — start Docker Compose, set `DATABASE_URL`, then run the integration tests above (migrations + Phase 1c schema/seed).

## Environment variables

Set via `.env` locally (never commit `.env`). Copy from `.env.example`.

| Variable | Purpose |
|----------|---------|
| `DATABASE_URL` | Postgres connection string (e.g. `postgresql://radar:radar_dev@localhost:5432/radar` for local Docker) |
| `EMAIL_API_KEY` | Transactional provider (Postmark/SendGrid class) — Phase 4+ |
| `RADAR_ENV` | `development` \| `staging` \| `production` |
| `LLM_EXTRACTION_ENABLED` | Optional; `0`/`1` when LLM extraction is added (Phase 3+) |

## Migrations (Alembic — Phase 1b + 1c)

**Prereqs:** `pip install -e ".[dev]"` from `apps/radar/` (installs `radar` + SQLAlchemy + Alembic). `DATABASE_URL` must point at your Postgres (e.g. local Docker — see above).

From **`apps/radar/`** (where `alembic.ini` lives):

```bash
# Apply all pending migrations (001 → 002 → 003)
python -m alembic upgrade head

# Current revision (after upgrade)
python -m alembic current

# Roll back one revision (e.g. before retrying a failed migration)
python -m alembic downgrade -1

# New migration after schema changes
python -m alembic revision -m "describe change"
# Optional: compare DB to ORM models (requires live DB at expected revision)
python -m alembic revision --autogenerate -m "describe change"
```

**One-off:** `alembic` CLI is also on `PATH` if you prefer `alembic upgrade head` after `pip install -e .`.

**Revisions:**

| Revision | Purpose |
|----------|---------|
| `001_phase1b` | Placeholder (empty upgrade); establishes Alembic version tracking |
| `002_phase1c` | Domain tables: `sources`, `notices`, `ingest_runs`, `profiles`, `subscriptions`, `digest_sends`, `events` (see `docs/RADAR_IMPLEMENTATION_PLAN.md` section 4) |
| `003_seed_sources` | Inserts three placeholder `sources` rows until product scope freeze |

**ORM:** `src/radar/models.py` defines `Base` and mapped classes; `alembic/env.py` sets `target_metadata = Base.metadata` for autogenerate.

**Tests:** With Docker Postgres up and `DATABASE_URL` set, `python -m pytest tests/test_alembic_migrations.py tests/test_phase1c_schema.py -v` exercises migrations and seed/unique constraints. CI skips DB tests unless `DATABASE_URL` is configured; `test_alembic_upgrade_requires_database_url` always runs.
