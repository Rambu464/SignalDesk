# Task Checklist: `core-foundation` (V1)

> Source plan: `tasks/plan.md` · Source spec: `spec/SPEC-core-foundation.md`
> **Status:** Complete (All 7 tasks & 3 checkpoints verified)

---

## Task 1: Docker Compose (`pgvector`) & Backend Package/Config
- [x] `docker-compose.yml` menjalankan `pgvector/pgvector:pg16` (port `5439:5432`) dengan volume persisten dan healthcheck `pg_isready`.
- [x] `backend/pyproject.toml` mendefinisikan dependency runtime & dev serta konfigurasi `ruff` & `pytest`.
- [x] `backend/app/config.py` & `backend/app/db/session.py` membaca `.env` dan menormalisasi `DATABASE_URL` ke `postgresql+psycopg://`.

## Task 2: 9-Table SQLAlchemy Models & Alembic Initial Migration
- [x] 9 model ORM (`entities`, `analysis_runs`, `issue_clusters`, `articles`, `issue_analyses`, `reports`, `media_registry`, `exa_url_cache`, `agent_traces`) dengan relasi `ON DELETE CASCADE` dan `Vector(384)`.
- [x] Migrasi `0001_initial_schema.py` lulus `alembic upgrade head`, `downgrade base`, dan `upgrade head`.

## Task 3: FastAPI Entrypoint, `/api/health`, & Pytest Harness
- [x] `GET /api/health` mengembalikan `200 OK` (`{"status": "ok", "db": "ok", "pgvector": "ok"}`).
- [x] `conftest.py` menyediakan transaksi DB terisolasi (auto-rollback per test) & `test_health.py` hijau.

## Checkpoint 1: After Tasks 1–3
- [x] PostgreSQL 16 + `pgvector` running sehat di Docker Compose
- [x] Migrasi Alembic 9 tabel sukses (upgrade & downgrade)
- [x] `pytest backend\tests\test_health.py -v` hijau

## Task 4: Media Registry Seed (~50–80 Domain) & REST API
- [x] `media_registry.json` berisi 58 domain media Indonesia & internasional terkurasi.
- [x] `seed_media_registry.py` teruji idempotent (pass 1: 58 inserted, pass 2: 0 inserted).
- [x] `GET/POST /api/media-registry` (normalisasi domain + filter `scope` & `tier`) lulus `test_media_registry.py`.

## Task 5: Entity Brief CRUD (`politik` | `brand`) & Scoping Primitives
- [x] `scoping.py` menyediakan `get_entity_or_404` dan `get_run_scoped_or_404`.
- [x] `GET/POST /api/entities` & `GET/PUT /api/entities/{entity_id}` lulus `test_entities_and_isolation.py`.

## Task 6: Analysis Runs REST API & Strict Cross-Entity Isolation Tests
- [x] `POST /api/runs`, `GET /api/runs?entity_id=...`, `GET /api/runs/{run_id}`, `GET /api/runs/{run_id}/status` terverifikasi di `test_runs.py`.
- [x] Tes isolasi lintas entitas (`Entity A` tidak bisa akses run milik `Entity B`) lulus 100%.

## Checkpoint 2: After Tasks 4–6
- [x] Seluruh REST API (`health`, `media-registry`, `entities`, `runs`) terdaftar di `main.py` dan lulus `pytest`
- [x] Tes isolasi lintas entitas lulus 100%

## Task 7: DeepSeek `LLMAdapter` dengan Pydantic Structured Output & Retry
- [x] `LLMAdapter` mendukung tier `fast`/`reasoner` via `.env`, ekstraksi JSON tahan markdown-fence, auto-retry, dan pelaporan metrik token + latensi.
- [x] `test_llm_adapter.py` (4/4) lulus.

## Checkpoint 3: Complete (`core-foundation`)
- [x] `backend\.venv\Scripts\pytest backend\tests -v` — 12/12 passed
- [x] `backend\.venv\Scripts\ruff check backend\app backend\tests backend\alembic` — 0 error
- [x] Server dev FastAPI (`uvicorn`) & `GET http://127.0.0.1:8000/api/health` merespons `200 OK`
