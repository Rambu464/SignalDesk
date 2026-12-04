# Implementation Plan: `core-foundation` (V1)

Source spec: `spec/SPEC-core-foundation.md` (Capability Map: `spec/capability-map.md`)

## Overview

Membangun fondasi backend lokal (`Python 3.11 + FastAPI + SQLAlchemy 2.0 sync + Alembic + PostgreSQL 16/pgvector`) beserta *scoping helper* isolasi lintas entitas, seed `media_registry`, REST API dasar (`health`, `entities`, `media-registry`, `runs`), dan `LLMAdapter` (DeepSeek + Pydantic structured output + retry) sebagai kontrak stabil bagi seluruh modul hilir.

## Architecture Decisions

- **SQLAlchemy 2.0 Sync (`psycopg[binary]`):** Dipilih daripada async demi kesederhanaan bersama Alembic, CPU local embedding, dan FastAPI `BackgroundTasks`.
- **Single Initial Schema Migration (9 Tables):** Seluruh 9 tabel didefinisikan sejak awal di `core-foundation` agar modul hilir (`stage1`, `qc`, `stage2`, `pdf`, `hermes`) langsung memiliki relasi `entity_id` dan `run_id` yang konsisten.
- **Strict Entity/Run Isolation:** Semua akses `analysis_runs` wajib melalui `scoping.py` (`get_run_scoped_or_404` & wajib `entity_id` pada listing) sehingga tidak ada kebocoran data lintas entitas.
- **Test Isolation:** `pytest` memakai rollback transaksi per test pada database test lokal (`closure_test` atau schema/rollback terisolasi) agar data dev tetap bersih.
- **LLM Adapter Decoupled:** Wrapper OpenAI-compatible untuk DeepSeek dengan tier `fast`/`reasoner` yang bisa di-override lewat `.env` dan diuji menggunakan mock client tanpa memanggil API eksternal saat unit test.

## Dependency Graph

```text
Task 1 (Docker pgvector + Config + Session)
  └── Task 2 (9-Table ORM Models + Alembic Migration)
        └── Task 3 (FastAPI Main + /api/health + Pytest Harness)
              ├── Task 4 (Media Registry Seed + API)
              ├── Task 5 (Entity Brief CRUD + Scoping Primitives)
              │     └── Task 6 (Analysis Runs API + Cross-Entity Isolation Tests)
              └── Task 7 (DeepSeek LLM Adapter + Retry Unit Tests)
```

*(Task 4, Task 5, dan Task 7 dapat dikerjakan paralel setelah Checkpoint 1 bila diinginkan, namun untuk single-agent akan dieksekusi berurutan secara inkremental.)*

## Task List

### Phase 1: Infrastructure, Schema, & Health
- [ ] Task 1: Docker Compose (`pgvector`) & Backend Package/Config (`docker-compose.yml`, `pyproject.toml`, `config.py`, `session.py`)
- [ ] Task 2: 9-Table SQLAlchemy Models & Alembic Initial Migration
- [ ] Task 3: FastAPI Entrypoint, `/api/health`, & Pytest Harness

### Checkpoint 1: After Tasks 1–3
- [ ] PostgreSQL + `pgvector` running via Docker Compose
- [ ] `alembic upgrade head` dan `downgrade base` → `upgrade head` sukses
- [ ] `GET /api/health` lolos test otomatis (`db: ok`, `pgvector: ok`)

### Phase 2: Core Domain APIs & Isolation
- [ ] Task 4: Media Registry Seed (~50–80 domain) & REST API
- [ ] Task 5: Entity Brief CRUD (`politik` | `brand`) & Scoping Primitives
- [ ] Task 6: Analysis Runs REST API & Strict Cross-Entity Isolation Tests

### Checkpoint 2: After Tasks 4–6
- [ ] Seluruh endpoint `entities`, `media-registry`, `runs` lolos `pytest`
- [ ] Tes isolasi lintas entitas (Entity A tidak bisa akses run Entity B) hijau 100%

### Phase 3: LLM Adapter & Final Verification
- [ ] Task 7: DeepSeek `LLMAdapter` dengan Pydantic Structured Output & Auto-Retry

### Checkpoint 3: Complete (`core-foundation`)
- [ ] `pytest backend/tests -v` 100% hijau
- [ ] `ruff check backend/app backend/tests` 0 error
- [ ] Siap review & lanjut ke modul berikutnya (`stage1-ingestion-clustering`)

## Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Port `5432` lokal bentrok dengan PostgreSQL host | Med | Cek port saat Task 1; jika terpakai, informasikan dan tanyakan override port di `docker-compose.yml` & `.env`. |
| Ekstensi `pgvector` belum otomatis aktif saat migrasi | Med | Jalankan `CREATE EXTENSION IF NOT EXISTS vector;` di awal migrasi `0001_initial_schema.py` dan verifikasi di `/api/health`. |
| `deepseek-reasoner` mengembalikan JSON dibungkus markdown fence (` ```json `) | High | `LLMAdapter` mengekstrak blok JSON bersih sebelum `model_validate_json` dan menguji kasus ini di `test_llm_adapter.py`. |
| Docker Desktop belum menyala di Windows | Med | Verifikasi `docker compose up -d` di Task 1 sebelum melangkah ke Task 2. |

## Open Questions

- Tidak ada open question tersisa untuk `core-foundation` (seluruh asumsi telah disetujui pada `spec/SPEC-core-foundation.md`).
