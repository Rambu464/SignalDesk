# SignalDesk v1 — Narrative Intelligence & Strategic Comms Playbook Generator (Hermes Agent + FastMCP + Python Core)

Sistem *end-to-end* berbasis substansi konten untuk menyusun analisis narasi dan **Strategic Comms Playbook** lintas domain (**Politik/Pemerintahan** & **Brand/Korporasi**) dengan arsitektur **3 Lapis (*Deterministic Spine + Bounded Agentic Loops*)**:
1. **Frontend Workspace & Chat Widget (`frontend/`)** — Antarmuka Next.js (TypeScript) pola **Workspace (Kiri)** + **Chat Widget (Kanan)** untuk konfirmasi *Entity Brief*, progres *real-time*, *Checkpoint QC*, Dashboard *Playbook*, tab **Agent Trace / Audit**, dan export 2 varian PDF.
2. **Hermes Agent Harness & FastMCP (`hermes/` & `backend/app/mcp/`)** — Otak percakapan (*Conversational Brief Intake*, perintah QC natural, poles *Playbook*) + *Domain Skills* (`SKILL.md` Mode Politik/Brand & Metafora Wijaya) yang terhubung ke backend melalui **MCP Tools** dengan isolasi sesi ketat per `entity_id`/`run_id`.
3. **Deterministic Python Core (`backend/` + PostgreSQL 16 `pgvector`)** — *Full Exa Live Search* (4 keranjang + *2nd-Pass Deepening* ber-*Budget Guard* & cache), *Media Registry* & *Content Quality Gate*, deduplikasi berlapis + *Local Multilingual Embedding* (`fastembed`), *Narrative Arc Clustering* & *Multi-Factor Issue Scoring*, *Claim Decomposition* + *Rule & Critic Verifier Loop* (`DeepSeek` tiered), hingga export 2 varian PDF editorial (**Executive Brief** & **Full Strategic Playbook**).

> **Catatan Baseline v1:** Seluruh eksekusi berjalan *local-first* (Docker Compose PostgreSQL 16 + `pgvector` di port `5439`, FastAPI, Next.js, Hermes Agent) dengan isolasi data ketat per `entity_id`/`run_id`. *Persistent Memory* lintas entitas (`MEMORY.md`/`USER.md`), upload Excel/CSV, dan RBAC ditunda ke v2.

---

## Struktur Direktori Proyek

```text
SignalDesk/
├── docs/
│   ├── 01-requirements.md               # Baseline Requirements v1 (Visi, Domain, Exa, QC, Wijaya)
│   ├── 02-system-design.md              # Desain Arsitektur, Flowchart, Data Model, & Kontrak API/MCP
│   ├── HARNESS-TEMPLATE.md              # Blueprint reusable Agent & Engineering Harness
│   ├── intent/
│   │   └── narrative-intelligence-v1.md # Statement of Intent, Out of Scope v2, & Validasi Spike
│   └── sample-output-v1.pdf             # Benchmark visual PDF editorial minimalis
├── spec/
│   ├── capability-map.md                # Peta 7 modul, urutan build, & cross-cutting guardrails
│   ├── SPEC-core-foundation.md          # Spec Modul 1 (Implemented & Verified)
│   └── SPEC-stage1-ingestion-clustering.md # Spec Modul 2 (Proposed)
├── tasks/
│   ├── plan.md                          # Rencana implementasi & dependency graph modul aktif
│   └── todo.md                          # Checklist eksekusi & hasil verifikasi modul aktif
├── backend/                             # Core Engine Python Deterministik (FastAPI + FastMCP)
│   ├── alembic/                         # Migrasi PostgreSQL 16 + pgvector (9 tabel inti)
│   ├── app/
│   │   ├── api/                         # REST Routes: health, entities, media-registry, runs
│   │   ├── data/                        # media_registry.json (58 domain media RI & Internasional)
│   │   ├── db/                          # SQLAlchemy 2.0 ORM, scoping.py (isolasi), & seeder
│   │   ├── schemas/                     # Pydantic v2 contracts
│   │   ├── services/                    # LLMAdapter (DeepSeek + Pydantic retry), Exa, Embedding
│   │   ├── pipelines/                   # Stage 1 (Ingest/Cluster) & Stage 2 (Analysis/Playbook) — Tahap Build
│   │   ├── mcp/                         # FastMCP Tool Server untuk Hermes Agent — Tahap Build
│   │   └── pdf/                         # Jinja2 + Playwright PDF Renderer — Tahap Build
│   └── tests/                           # Unit, Integration, & Cross-Entity Isolation Tests (pytest)
├── hermes/                              # Konfigurasi Hermes Agent & Domain SKILL.md — Tahap Build
├── frontend/                            # Next.js Workspace + Chat Widget — Tahap Build
├── docker-compose.yml                   # Stack lokal: PostgreSQL 16 + pgvector (port 5439:5432)
├── .env                                 # API Keys & DATABASE_URL (di-ignore Git)
├── .gitignore
└── README.md
```

---

## Roadmap Pengembangan v1

| Tahap | Status | Fokus Utama | Lokasi / Dokumen |
| :--- | :--- | :--- | :--- |
| **Baseline Docs & Intent** | ✅ Selesai | Penyelarasan Requirements, System Architecture (Hermes + FastMCP + Full Exa), Statement of Intent, Spike Exa Media RI, & Capability Map. | [01-requirements.md](./docs/01-requirements.md), [02-system-design.md](./docs/02-system-design.md), [capability-map.md](./spec/capability-map.md) |
| **Modul 1: `core-foundation`** | ✅ Teruji | Docker `pgvector`, migrasi Alembic 9 tabel, *Media Registry* (58 domain), `scoping.py` isolasi lintas entitas, `LLMAdapter` DeepSeek, & REST API dasar (`12/12 pytest`, `0 ruff error`). | [SPEC-core-foundation.md](./spec/SPEC-core-foundation.md), `backend/` |
| **Modul 2: `stage1-ingestion-clustering`** | ⏳ Berikutnya | *Multi-Angle Query Generation*, Exa 4 keranjang + *2nd-Pass Deepening* (Budget Guard & cache), normalizer + quality gate, `fastembed` dedup, *Narrative Arc Clustering*, & `agent_traces`. | [SPEC-stage1-ingestion-clustering.md](./spec/SPEC-stage1-ingestion-clustering.md) |
| **Modul 3–5: QC, Stage 2, & PDF** | ⏳ Mendatang | Checkpoint QC (`awaiting_qc`), *Claim Decomposition*, Taktik Wijaya, *Playbook*, *Rule + Critic Verifier Loop*, & export 2 varian PDF (Jinja2 + Playwright). | [capability-map.md](./spec/capability-map.md) |
| **Modul 6–7: Hermes MCP & Web Workspace** | ⏳ Mendatang | FastMCP Tool Server, spike & setup Hermes Agent (isolasi sesi ketat), serta Frontend Next.js (Workspace + Chat Widget + Tab Agent Trace). | [capability-map.md](./spec/capability-map.md) |
