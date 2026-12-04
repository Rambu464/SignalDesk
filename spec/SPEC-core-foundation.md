# Spec: `core-foundation` — V1

> **Module ID:** `core-foundation` (ref: `spec/capability-map.md`)
> **Status:** Implemented & Verified (Port PostgreSQL Docker: `5439:5432` karena `5432` & `5433` dipakai PostgreSQL lokal Windows).

---

## 1. Objective

Membangun fondasi backend dan database lokal untuk *Narrative Intelligence & Strategic Comms Playbook Generator (v1)* yang menjadi tulang punggung seluruh modul hilir (`stage1-ingestion-clustering`, `qc-workflow`, `stage2-analysis-playbook`, `pdf-export`, `hermes-mcp-copilot`, `web-workspace`).

Modul ini bertanggung jawab atas:
1. **Infrastruktur Lokal:** `docker-compose.yml` untuk PostgreSQL 16 + ekstensi `pgvector`, serta manajemen konfigurasi `.env` via `pydantic-settings`.
2. **Skema Database Lengkap & Isolasi Entitas:** Seluruh 9 tabel inti di PostgreSQL (dikelola via Alembic) beserta *scoping helper* agar setiap data dan query terikat ketat pada `entity_id` / `run_id` tanpa kebocoran lintas entitas.
3. **Media Registry Seed:** Seed awal ~50–80 domain media utama Indonesia (Tier 1/2) & media internasional kredibel (`backend/app/data/media_registry.json`) yang dapat dilihat dan ditambah lewat API.
4. **LLM Adapter (DeepSeek):** Abstraksi pemanggilan DeepSeek (`deepseek-chat` & `deepseek-reasoner`) berbasis `openai` SDK dengan validasi **Pydantic Structured Output**, *timeout*, *auto-retry*, dan kemampuan ganti model via `.env`.
5. **REST API Dasar:** CRUD `entities` (*Entity Brief* Mode Politik & Brand), lookup/tambah `media-registry`, pembuatan/status `analysis_runs`, serta `GET /api/health`.

---

## 2. Tech Stack

- **Runtime:** Python `3.11.9` (virtual environment standar `.venv` + `pip`)
- **Web Framework:** `fastapi` + `uvicorn[standard]`
- **Database & Vector:** PostgreSQL 16 (`pgvector/pgvector:pg16` via Docker Compose)
- **ORM & Migrations:** `sqlalchemy>=2.0` (sync engine dengan `psycopg[binary]`), `alembic`, `pgvector`
- **Validation & Config:** `pydantic>=2.7`, `pydantic-settings>=2.2`
- **LLM Client:** `openai>=1.30` (OpenAI-compatible client mengarah ke DeepSeek API) + `tenacity` (retry)
- **Testing & Linting:** `pytest`, `httpx`, `ruff`

---

## 3. Commands

Jalankan dari root proyek `d:\Personal\Binokular\closure_project`:

```powershell
# Database lokal (PostgreSQL + pgvector)
docker compose up -d
docker compose down

# Setup Python virtualenv (sekali di awal)
python -m venv backend\.venv
backend\.venv\Scripts\pip install -e "backend[dev]"

# Migrasi & seed Media Registry
backend\.venv\Scripts\alembic -c backend\alembic.ini upgrade head
backend\.venv\Scripts\python -m app.db.seed_media_registry

# Dev server FastAPI
backend\.venv\Scripts\uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000

# Test & Lint
backend\.venv\Scripts\pytest backend\tests -v
backend\.venv\Scripts\ruff check backend\app backend\tests
```

---

## 4. Project Structure

```text
closure_project/
├── docker-compose.yml                  # PostgreSQL 16 + pgvector (port 5432)
├── .env                                # DATABASE_URL, DEEPSEEK_API_KEY, EXA_API_KEY, model overrides
├── spec/
│   ├── capability-map.md
│   └── SPEC-core-foundation.md
└── backend/
    ├── pyproject.toml                  # Dependencies & pytest/ruff config
    ├── alembic.ini
    ├── alembic/
    │   ├── env.py
    │   └── versions/                   # Initial schema migration (9 tables + pgvector)
    ├── app/
    │   ├── __init__.py
    │   ├── main.py                     # FastAPI app, CORS (localhost:3000), router mounting
    │   ├── config.py                   # Settings (pydantic-settings)
    │   ├── data/
    │   │   └── media_registry.json     # Seed ~50-80 domain media RI & Internasional
    │   ├── db/
    │   │   ├── __init__.py
    │   │   ├── session.py              # Engine, SessionLocal, get_db dependency
    │   │   ├── models.py               # 9 SQLAlchemy 2.0 ORM models
    │   │   ├── scoping.py              # Helper wajib: get_entity_or_404, get_run_scoped_or_404
    │   │   └── seed_media_registry.py  # Idempotent seeder untuk media_registry
    │   ├── schemas/
    │   │   ├── entity.py               # Pydantic schemas Entity Brief (politik | brand)
    │   │   ├── media.py                # Pydantic schemas Media Registry
    │   │   └── run.py                  # Pydantic schemas AnalysisRun & status
    │   ├── services/
    │   │   └── llm_adapter.py          # DeepSeek OpenAI-compatible client + Pydantic structured output + retry
    │   └── api/
    │       ├── health.py               # GET /api/health (cek koneksi DB & pgvector)
    │       ├── entities.py             # GET/POST/PUT /api/entities
    │       ├── media_registry.py       # GET/POST /api/media-registry
    │       └── runs.py                 # POST /api/runs, GET /api/runs, GET /api/runs/{id}, /status
    └── tests/
        ├── conftest.py                 # Isolated test DB / transaction rollback fixture
        ├── test_health.py
        ├── test_entities_and_isolation.py
        ├── test_media_registry.py
        ├── test_runs.py
        └── test_llm_adapter.py
```

---

## 5. Data Model & Boundary Contracts

### 5.1 Skema 9 Tabel PostgreSQL (Alembic Initial Migration)

Semua tabel turunan (`analysis_runs`, `articles`, `issue_clusters`, `issue_analyses`, `reports`, `agent_traces`) berelasi langsung atau via `run_id` ke `entities.id` (`UUID`, `ON DELETE CASCADE`) untuk menjamin isolasi data per entitas.

1. **`entities`**: `id (UUID PK)`, `name (str)`, `domain_type ('politik' | 'brand')`, `role_description (text)`, `priority_agendas (JSONB list[str])`, `ecosystem_context (JSONB)`, `accent_color (str, default '#8B1E24')`, `created_at`, `updated_at`.
2. **`analysis_runs`**: `id (UUID PK)`, `entity_id (FK -> entities.id, indexed)`, `period_start (date)`, `period_end (date)`, `authority_check_enabled (bool, default True)`, `executed_queries (JSONB)`, `status ('draft' | 'stage1_running' | 'awaiting_qc' | 'stage2_running' | 'completed' | 'failed')`, `progress_pct (int, 0-100)`, `current_step (str)`, `stats (JSONB)`, `error_message (text, nullable)`, `created_at`, `updated_at`.
3. **`articles`**: `id (UUID PK)`, `run_id (FK -> analysis_runs.id, indexed)`, `cluster_id (FK -> issue_clusters.id, nullable, indexed)`, `title (text)`, `url (text)`, `canonical_url (text, indexed)`, `published_at (timestamptz, nullable)`, `media_name (str)`, `media_tier ('Tier 1' | 'Tier 2' | 'Tier 3' | 'Unclassified')`, `scope ('Nasional' | 'Internasional')`, `content (text, nullable)`, `highlights (JSONB)`, `query_bucket (str)`, `embedding (Vector(384), nullable)`, `content_status ('clean' | 'manual_edited' | 'title_only')`, `duplicate_group_id (UUID, nullable)`, `is_canonical (bool, default True)`, `syndication_meta (JSONB)`, `created_at`.
4. **`issue_clusters`**: `id (UUID PK)`, `run_id (FK -> analysis_runs.id, indexed)`, `title (str)`, `summary (text, nullable)`, `classification ('isu' | 'info' | 'discarded')`, `priority_rank (int, nullable)`, `priority_score (float, nullable)`, `score_breakdown (JSONB)`, `is_selected_stage2 (bool, default False)`, `is_international_highlight (bool, default False)`, `created_at`, `updated_at`.
5. **`issue_analyses`**: `id (UUID PK)`, `run_id (FK -> analysis_runs.id, indexed)`, `cluster_id (FK -> issue_clusters.id, unique)`, `framing_comparison (JSONB)`, `claims_and_evidence (JSONB)`, `stakeholder_pov (JSONB)`, `impact_assessment (JSONB)`, `wijaya_tactics (JSONB)`, `playbook (JSONB)`, `verifier_status (str)`, `warning_flags (JSONB)`, `created_at`, `updated_at`.
6. **`reports`**: `id (UUID PK)`, `run_id (FK -> analysis_runs.id, unique)`, `executive_summary (JSONB)`, `international_highlights (JSONB)`, `action_matrix (JSONB)`, `pdf_executive_path (str, nullable)`, `pdf_full_path (str, nullable)`, `generated_at (timestamptz, nullable)`, `created_at`, `updated_at`.
7. **`media_registry`**: `id (UUID PK)`, `domain (str, unique, lowercase)`, `media_name (str)`, `media_tier ('Tier 1' | 'Tier 2' | 'Tier 3')`, `scope ('Nasional' | 'Internasional')`, `is_verified (bool, default True)`, `created_at`.
8. **`exa_url_cache`**: `id (UUID PK)`, `canonical_url (str, unique)`, `raw_payload (JSONB)`, `fetched_at (timestamptz)`, `expires_at (timestamptz)`.
9. **`agent_traces`**: `id (UUID PK)`, `run_id (FK -> analysis_runs.id, indexed)`, `stage (str)`, `agent_name (str)`, `prompt_version (str)`, `tool_calls (JSONB)`, `token_usage (JSONB)`, `latency_ms (int)`, `verifier_status (str, nullable)`, `revision_count (int, default 0)`, `warning_flags (JSONB)`, `created_at`.

### 5.2 Kontrak REST API (`core-foundation`)

| Method & Path | Fungsi | Aturan Isolasi |
|---|---|---|
| `GET /api/health` | Verifikasi FastAPI hidup + koneksi DB + ekstensi `pgvector` aktif | — |
| `GET /api/entities` | Daftar seluruh *Entity Brief* | — |
| `POST /api/entities` | Buat *Entity Brief* baru (`politik` atau `brand`) | Menghasilkan `entity_id` unik |
| `GET /api/entities/{entity_id}` | Ambil detail 1 *Entity Brief* | 404 jika tidak ditemukan |
| `PUT /api/entities/{entity_id}` | Update *Entity Brief* | Hanya memodifikasi `entity_id` tersebut |
| `GET /api/media-registry` | Daftar domain media terdaftar (filter opsional `scope`/`tier`) | Global lookup |
| `POST /api/media-registry` | Tambah/upsert domain media baru (normalisasi domain lowercase) | Global lookup |
| `POST /api/runs` | Buat *run* baru (`entity_id`, `period_start`, `period_end`, `authority_check_enabled`) dengan status awal `draft` | Wajib validasi `entity_id` eksis; `period_end >= period_start` |
| `GET /api/runs?entity_id={uuid}` | Daftar *run* milik 1 entitas | **Wajib** filter `entity_id` (tidak pernah mencampur run antar entitas) |
| `GET /api/runs/{run_id}?entity_id={uuid}` | Detail 1 *run* | Jika `entity_id` diberikan dan tidak cocok dengan `run.entity_id`, kembalikan `404` |
| `GET /api/runs/{run_id}/status` | Ringkasan `status`, `progress_pct`, `current_step`, `stats`, `error_message` | Tetap menyertakan `entity_id` pada response |

### 5.3 Kontrak `LLMAdapter` (`app/services/llm_adapter.py`)

- Menyediakan method `complete_structured(tier: Literal["fast", "reasoner"], system_prompt: str, user_prompt: str, response_model: type[T], max_retries: int = 2) -> LLMResult[T]`.
- `tier="fast"` → `settings.DEEPSEEK_FAST_MODEL` (default `deepseek-chat`).
- `tier="reasoner"` → `settings.DEEPSEEK_REASONER_MODEL` (default `deepseek-reasoner`, bisa diganti ke `deepseek-chat` via `.env`).
- Parse & validasi output ke `response_model` (Pydantic v2). Jika JSON tidak valid atau gagal validasi Pydantic, kirim error validasi singkat pada retry berikutnya (maks `max_retries`).
- Mengembalikan `LLMResult` berisi `parsed: T`, `model: str`, `prompt_tokens: int`, `completion_tokens: int`, `latency_ms: int` (siap dicatat ke `agent_traces` oleh modul hilir).

---

## 6. Code Style

Gunakan Python 3.11+ *type annotations*, SQLAlchemy 2.0 `Mapped[]`/`mapped_column()`, Pydantic v2, dan *scoped query helper* untuk mencegah kebocoran antar entitas:

```python
from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AnalysisRun


def get_run_scoped_or_404(
    db: Session,
    run_id: UUID,
    entity_id: UUID | None = None,
) -> AnalysisRun:
    stmt = select(AnalysisRun).where(AnalysisRun.id == run_id)
    if entity_id is not None:
        stmt = stmt.where(AnalysisRun.entity_id == entity_id)
    run = db.scalar(stmt)
    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis run not found for the requested scope.",
        )
    return run
```

Konvensi:
- Formatting & linting mengikuti `ruff` (line length 100, import sorting aktif).
- Tidak ada raw SQL concatenation; gunakan SQLAlchemy ORM / parameterized queries.
- Semua timestamp menggunakan timezone-aware UTC (`datetime.now(timezone.utc)`).

---

## 7. Testing Strategy

- **Framework:** `pytest` + FastAPI `TestClient` (`httpx`).
- **Database Testing:** Menjalankan test terhadap PostgreSQL lokal yang sama (database terpisah `closure_test` atau rollback transaksi per test agar tidak mengotori data dev).
- **Cakupan Test Wajib di `core-foundation`:**
  1. `test_health.py`: `/api/health` mengembalikan `200` dengan `db: ok` dan `pgvector: ok`.
  2. `test_entities_and_isolation.py`: CRUD *Entity Brief* (`politik` & `brand`), validasi domain type invalid ditolak `422`, dan **tes isolasi**: `GET /api/runs?entity_id=A` tidak pernah mengembalikan run milik Entity B; `GET /api/runs/{run_B}?entity_id=A` mengembalikan `404`.
  3. `test_media_registry.py`: seeder bersifat idempotent (dijalankan 2x tidak duplikat), `POST /api/media-registry` menormalisasi domain (misal `https://www.Kompas.com/` → `kompas.com`).
  4. `test_runs.py`: pembuatan run baru validasi `period_end >= period_start`, status awal `draft`, dan `/status` mengembalikan struktur kontrak yang benar.
  5. `test_llm_adapter.py`: mock OpenAI client untuk menguji (a) sukses parsing Pydantic, (b) auto-retry saat JSON rusak lalu sukses di percobaan ke-2, (c) gagal bersih setelah melewati `max_retries`, dan (d) `tier="reasoner"` menghormati override `.env`.

---

## 8. Boundaries

- **Always:**
  - Jalankan `pytest` dan `ruff check` sebelum menyelesaikan setiap task.
  - Gunakan `get_run_scoped_or_404` / filter `entity_id` pada semua query yang menyentuh data per entitas.
  - Baca semua kredensial hanya dari `app.config.Settings` (`.env`).
- **Ask first:**
  - Mengubah dimensi vektor `embedding` (default `384` untuk multilingual `paraphrase-multilingual-MiniLM-L12-v2` / `BAAI/bge-small` via `fastembed`).
  - Menambah dependensi besar di luar daftar Tech Stack.
  - Mengubah port default PostgreSQL (`5432`) atau FastAPI (`8000`).
- **Never:**
  - Commit `.env` atau mencetak isi API key ke log/stdout.
  - Menyimpan state bisnis di memori global proses (harus di PostgreSQL).
  - Mengimplementasikan logika pipeline Exa, QC, Stage 2, PDF, atau Hermes di dalam modul `core-foundation`.

---

## 9. Success Criteria

`core-foundation` dinyatakan selesai apabila seluruh kondisi berikut terverifikasi secara nyata:
1. `docker compose up -d` menjalankan PostgreSQL 16 + ekstensi `pgvector` aktif tanpa error.
2. `alembic upgrade head` membuat seluruh 9 tabel dengan sukses pada database bersih, dan `alembic downgrade base` → `upgrade head` berjalan mulus.
3. `python -m app.db.seed_media_registry` mengisi minimal 50 domain media Indonesia & internasional secara idempotent.
4. `GET /api/health` mengembalikan `200 OK` dengan status DB & `pgvector` aktif.
5. Seluruh endpoint CRUD `entities`, `media-registry`, dan `runs` lolos test otomatis, termasuk **tes isolasi lintas entitas** (`Entity A` tidak bisa melihat/mengakses run milik `Entity B`).
6. `LLMAdapter` lolos unit test (structured output Pydantic, retry JSON rusak, dan switching model via `.env`).
7. `pytest backend/tests -v` dan `ruff check backend/app backend/tests` lulus 100% tanpa error.

---

## 10. Out of Scope (Deferred)

- Pipeline *Exa Live Search*, normalisasi, embedding, deduplikasi, dan klasterisasi → modul `stage1-ingestion-clustering`.
- Endpoint mutasi Checkpoint QC → modul `qc-workflow`.
- Analisis mendalam Tahap 2, Verifier loop, dan Playbook → modul `stage2-analysis-playbook`.
- Render PDF Jinja2 + Playwright → modul `pdf-export`.
- FastMCP Tool Server & Hermes Agent → modul `hermes-mcp-copilot`.
- Frontend Next.js → modul `web-workspace`.
- Autentikasi / RBAC & *Persistent Memory* lintas entitas → V2.

---

## 11. Open Questions

1. **Sync vs. Async SQLAlchemy:** Spec ini memilih **SQLAlchemy 2.0 sync (`psycopg[binary]`)** agar sederhana dan aman saat dipakai bersama Alembic, CPU local embedding, dan FastAPI `BackgroundTasks`. Apakah setuju dengan pendekatan sync ini?
2. **Dimensi Embedding (`Vector(384)`):** Model lokal multilingual ringan (`fastembed` / `sentence-transformers` MiniLM multilingual) memakai 384 dimensi dan cepat di CPU Windows. Apakah setuju mengunci `Vector(384)` untuk v1?
3. **Port PostgreSQL Lokal (`5432`):** Apakah port `5432` di mesin Windows kamu sedang kosong, atau perlu kita petakan ke port alternatif (misal `5433:5432`) di `docker-compose.yml`?
