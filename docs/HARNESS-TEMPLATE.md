# Reusable Agent & Engineering Harness Template (v1)

> Template blueprint untuk membangun aplikasi **AI Analysis / Playbook / Decision-Support** berbasis pola **Deterministic Spine + Bounded Agentic Loops**, diadaptasi dari arsitektur dan alur kerja `closure_project`.

---

## 1. Tech Stack Referensi (Local-First, Cloud-Ready)

Stack default ini dirancang ringan di lokal (Windows/macOS/Linux), mudah di-deploy ke VPS/Cloud via `.env`, dan bebas dari ketergantungan *message broker* berat (seperti Redis/Celery) di v1.

| Lapisan | Default Stack (Terbukti di Project Ini) | Fungsi Utama | Opsi Substitusi (Jika Diperlukan) |
| :--- | :--- | :--- | :--- |
| **Frontend UI** | **Next.js (App Router + TypeScript)** | Pola 2 panel: **Workspace (Kiri)** + **Chat Widget (Kanan)** | React + Vite, SvelteKit |
| **Conversational Agent Harness** | **Hermes Agent** *(MCP Client)* | Brief intake interaktif, Chat Copilot, domain `SKILL.md` | OpenAI Agents SDK, LangGraph, Custom MCP Client |
| **Backend Domain Engine** | **Python 3.11+ · FastAPI + FastMCP** | REST API (UI) + MCP Tool Server (Agent), pipeline deterministik, background tasks | Express/Fastify + MCP SDK (jika stack JS/TS) |
| **Database & Vector** | **PostgreSQL 16 + `pgvector`** *(Docker Compose)* | State penuh (`JSONB`), vector search/dedup, cache, & `agent_traces` | Supabase / Neon (untuk cloud) |
| **ORM & Migration** | **SQLAlchemy 2.0 (sync) + Alembic + `psycopg[binary]`** | Skema terstruktur, migrasi aman (`upgrade`/`downgrade`) | Prisma / Drizzle (jika JS/TS) |
| **LLM Tiered Adapter** | **OpenAI-compatible SDK + Pydantic v2 + `tenacity`** | Tier `fast` (`deepseek-chat`) & `reasoner` (`deepseek-reasoner`), JSON validation + auto-retry | Gemini, Claude, OpenAI (cukup ganti base URL & model di `.env`) |
| **Local Embedding (CPU)** | **`fastembed` (ONNX, 384-dim multilingual)** | Embedding cepat di CPU tanpa PyTorch (~ringan di Windows) | OpenAI/Gemini Embedding API |
| **External Search / Data** | **`httpx` → Exa Live Search API** | Pengambilan data live + `highlights` (ber-budget guard & cache DB) | Tavily, Serper, Internal DB/API, Scraper |
| **Document / PDF Export** | **Jinja2 (HTML/CSS) + Playwright (Headless Chromium)** | Render PDF editorial presisi tinggi tanpa panggilan LLM ulang | WeasyPrint, Typst |
| **Testing & Linting** | **`pytest` + `httpx` (`TestClient`) + `ruff`** | Unit/integration test (auto-rollback DB + mock external API) & linting | Vitest + ESLint (untuk frontend) |

---

## 2. Alur Sistem & Arsitektur (Blueprint)

### 2.1 Arsitektur 3 Lapisan (*Deterministic Spine + Bounded Agentic Loops*)

```mermaid
flowchart TD
    User(["Pengguna"])

    subgraph FE["1. Frontend (Workspace + Chat Widget)"]
        WS["Workspace Panel (Kiri)\nBrief · Progress · Checkpoint QC · Dashboard · Agent Trace · Export"]
        CHAT["Chat Widget (Kanan)\nBrief Intake · Perintah QC Natural · Poles Output"]
    end

    subgraph HARNESS_CHAT["2. Conversational Agent Harness (Hermes / MCP Client)"]
        AGENT["Agent Runtime (LLM)\nBrief Intake · Copilot · Domain SKILL.md\n(Isolasi sesi ketat per entity_id / run_id)"]
    end

    subgraph BE["3. Backend Domain Engine (FastAPI + FastMCP)"]
        API["Dual Interface: REST API (UI) & MCP Tool Server (Agent)"]
        PIPE["Deterministic Pipeline + Bounded Loops\nStage 1 (Ingest/Cluster + Gate) -> Checkpoint QC\n-> Stage 2 (Analyze + Verifier Loop) -> Export"]
        SVC["Core Services\nTiered LLMAdapter · External API + BudgetGuard/Cache · Local Embedding"]
        API --> PIPE --> SVC
    end

    subgraph DATA["4. Data & External APIs"]
        PG[("PostgreSQL + pgvector\nState · Entities · Runs · Items · Analyses · Cache · agent_traces")]
        EXT["External APIs (LLM + Search/Data)"]
    end

    User --> WS & CHAT
    WS <--> API
    CHAT <--> AGENT <--> API
    PIPE <--> PG
    SVC <--> EXT
```

### 2.2 Alur End-to-End Pipeline (2-Stage + Human-in-the-Loop QC)

```mermaid
flowchart TD
    S0(["0. Brief Intake\nKonfirmasi Entity Brief & Parameter Run"])
    S1["1. Stage 1 — Ingestion, Cleaning, & Structuring (Model: fast)\n- Multi-angle query/fetch (ber-Budget Guard & Cache)\n- Normalisasi + Quality Gate (clean vs fallback)\n- Embedding + Deduplikasi berlapis\n- Clustering/Scoring + Self-Correction Gate (max 1x revisi)"]
    QC{"2. Checkpoint QC (Human-in-the-Loop)\nStatus: awaiting_qc\nEdit · Pindah Kategori · Merge · Prioritas"}
    S2["3. Stage 2 — Deep Analysis & Synthesis (Model: reasoner)\n- Evidence Check / Optional Authority Check (ber-Budget Guard)\n- Deep Analysis & Playbook/Output per item (save per item)\n- Rule Verifier + LLM Critic Loop (max 1-2 revisi + warning_flags)\n- Document Consistency Check"]
    OUT(["4. Completed\nDashboard · Tab Agent Trace / Audit · Export PDF/Output"])

    S0 --> S1 --> QC
    QC -- "Revisi QC" --> QC
    QC -- "Approve" --> S2 --> OUT
    OUT -. "Edit QC & Re-run Stage 2 saja" .-> QC
```

**State Machine `analysis_runs`:**
`draft` → `stage1_running` → **`awaiting_qc`** → `stage2_running` → `completed` *(atau `failed` dengan `error_message`)*

---

## 3. Struktur Folder Monorepo Standar

```text
<project_root>/
├── docker-compose.yml              # PostgreSQL 16 + pgvector
├── .env                            # API keys, DATABASE_URL, model overrides (di-ignore Git)
├── .gitignore
├── .agents/                        # Agent skills (misal addyosmani/agent-skills)
│   └── skills/
├── docs/
│   ├── ide.txt                     # Ide mentah awal
│   ├── 01-requirements.md          # Visi, scope, domain, kriteria kualitas
│   ├── 02-system-design.md         # Arsitektur, flowchart, data model, kontrak API
│   ├── HARNESS-TEMPLATE.md         # Panduan harness ini
│   └── intent/
│       └── <project>-v1.md         # Statement of Intent + Key Assumptions & Spikes
├── spec/
│   ├── capability-map.md           # Peta modul, dependency order, & cross-cutting guardrails
│   ├── SPEC-core-foundation.md     # Spec modul 1
│   └── SPEC-<module>.md            # Spec modul berikutnya (1 file per modul)
├── tasks/
│   ├── plan.md                     # Dependency graph, phase, checkpoint, & risks (modul aktif)
│   └── todo.md                     # Checklist eksekusi & hasil verifikasi (modul aktif)
├── storage/
│   └── reports/                    # Output file export (PDF/dll.)
├── hermes/                         # Konfigurasi Conversational Agent & domain SKILL.md
├── backend/
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── alembic/versions/
│   ├── app/
│   │   ├── main.py                 # FastAPI entrypoint + CORS + routers
│   │   ├── config.py               # pydantic-settings (.env)
│   │   ├── data/                   # Static seed / lookup registry
│   │   ├── db/                     # session.py, models.py, scoping.py, seeders
│   │   ├── schemas/                # Pydantic request/response & agent output contracts
│   │   ├── services/               # llm_adapter.py, external_search.py, embedding_service.py
│   │   ├── harness/                # budget_guard.py, verifiers.py, tracer.py
│   │   ├── pipelines/              # stage1/, stage2/
│   │   ├── api/                    # REST routes (health, entities, runs, qc, reports, traces)
│   │   ├── mcp/                    # FastMCP Tool Server
│   │   └── pdf/                    # Jinja2 templates & Playwright renderer
│   └── tests/                      # conftest.py (DB rollback) + unit/integration/isolation tests
└── frontend/                       # Next.js App Router (Workspace + Chat Widget)
```

---

## 4. Checklist 6 Pilar Runtime Agent Harness

Pastikan 6 komponen ini selalu ada sejak `core-foundation`:

- [ ] **1. Tiered `LLMAdapter` + Structured Output + Retry:**
  - Mendukung `tier="fast"` dan `tier="reasoner"` yang bisa di-override via `.env`.
  - Otomatis membersihkan markdown fence (` ```json `) sebelum `model_validate_json`.
  - Auto-retry dengan mengirim pesan error validasi Pydantic ke percobaan berikutnya.
  - Selalu mengembalikan `parsed`, `model`, `prompt_tokens`, `completion_tokens`, `latency_ms`.
- [ ] **2. Bounded Exploration + Budget Guard + Cache:**
  - Batasi secara keras jumlah panggilan API eksternal per run (misal max N query awal + max M deepening).
  - Simpan hasil fetch ke tabel cache DB (TTL 24 jam) agar *re-run* hemat kuota.
  - Pasang *in-process semaphore* (misal max 2 active runs) untuk melindungi CPU/RAM lokal.
- [ ] **3. Per-Stage Self-Correction & Verifier Loop:**
  - **Rule Verifier (Deterministik):** Cek skema Pydantic, ID sitasi valid milik `run_id` terkait, tidak ada item kosong/duplikat.
  - **LLM Critic (`fast` model):** Cek kepatuhan bukti (*Evidence Gap* eksplisit jika data tidak ada), konsistensi strategi ↔ output, dan kualitas non-generik.
  - **Batas Revisi Tegas:** Max 1–2 putaran revisi; jika masih ada catatan minor, lanjutkan dengan `warning_flags` (cegah *infinite loop*).
- [ ] **4. Human-in-the-Loop Checkpoint & Resumable State:**
  - Simpan state & progress (`progress_pct`, `current_step`, `stats`) di PostgreSQL.
  - Simpan hasil Stage 2 **per item** agar saat error di tengah proses, item yang sudah selesai tidak diulang.
  - Dukung *re-run* Stage 2 atau *re-export* tanpa mengulang Stage 1.
- [ ] **5. Strict Scope Isolation (`scoping.py`):**
  - Semua query DB, cache, MCP tool, dan sesi chat wajib membawa `entity_id` / `run_id`.
  - Tunda *shared/persistent memory* lintas entitas di v1 untuk mencegah kebocoran konteks.
  - Wajib ada tes otomatis bahwa Entity A mendapat `404` saat mengakses resource milik Entity B.
- [ ] **6. Full Observability (`agent_traces`):**
  - Rekam `run_id`, `stage`, `agent_name`, `prompt_version`, `tool_calls`, `token_usage`, `latency_ms`, `verifier_status`, `revision_count`, `warning_flags`.
  - Ekspos lewat `GET /api/runs/{run_id}/traces` dan tampilkan di tab **Agent Trace / Audit**.

---

## 5. Development / SDLC Harness (Alur Kerja dengan Agent Skills)

Gunakan urutan fase berikut (buka **chat baru** saat pindah fase besar atau saat masuk fase Review):

| Fase | Skill yang Dipakai | Output File | Aturan Kunci |
| :--- | :--- | :--- | :--- |
| **0. Ide & Baseline** | `idea-refine`, `interview-me` | `docs/01-requirements.md`, `docs/02-system-design.md`, `docs/intent/<project>-v1.md` | Kunci *Success Criteria*, *Out of Scope (v2)*, dan daftar **Key Assumptions**. |
| **1. Technical Spike** | — *(eksperimen singkat)* | Update checklist asumsi di `docs/intent/<project>-v1.md` | Uji asumsi berisiko tinggi (API eksternal, perilaku JSON LLM, runtime agen di OS target) **sebelum** tulis spec/kode modul. |
| **2. Decompose** | `spec-driven-development` | `spec/capability-map.md` | Pecah sistem menjadi modul independen berurutan + tulis *Cross-Cutting Guardrails*. |
| **3. Specify (per Modul)** | `spec-driven-development` | `spec/SPEC-<module>.md` | Wajib ada *Boundary Contracts*, *Testing Strategy*, *Boundaries (Always/Ask/Never)*, *Success Criteria*, dan *Open Questions*. **Approve dulu sebelum plan.** |
| **4. Plan (per Modul)** | `planning-and-task-breakdown` | `tasks/plan.md`, `tasks/todo.md` | Buat *Dependency Graph*, *Checkpoints*, dan *Risks & Mitigations*. |
| **5. Build (per Slice)** | `incremental-implementation`, `test-driven-development` | Kode + Test + update `tasks/todo.md` | Kerjakan 1–2 task per iterasi. Jangan panggil API eksternal sungguhan di `pytest`. Jalankan `pytest` & `ruff check` di setiap slice. |
| **6. Review & Ship** | `code-review-and-quality`, `code-simplification`, `shipping-and-launch` | Kode bersih & terverifikasi | Jalankan Review di **chat baru** (*fresh eyes*). |

---

## 6. Template Dokumen Siap Copy-Paste

### A. Template `docs/intent/<project>-v1.md`

```markdown
# Statement of Intent — <Nama Project> (v1)

## 1. Statement of Intent
- **Outcome:** <Output konkret v1 yang dapat didemokan>
- **User:** <Target pengguna utama>
- **Why now:** <Tujuan bisnis / milestone terdekat>
- **Success:**
  1. <Kriteria terukur 1, misal durasi end-to-end>
  2. <Kriteria kualitas output & akurasi sitasi>
  3. <Kriteria isolasi data / keamanan>
- **Constraint:** <Environment lokal/cloud, budget guard, stack wajib>
- **Out of Scope (Deferred ke v2):**
  - <Fitur yang sengaja ditunda>

## 2. Key Assumptions to Validate (Spike Sebelum Coding)
- [ ] **Asumsi 1 (Data/API Eksternal):** <Apa yang perlu dibuktikan lewat spike>
- [ ] **Asumsi 2 (Runtime/Integrasi Agen):** <Apa yang perlu dibuktikan lewat spike>
- [ ] **Asumsi 3 (Latensi/JSON LLM):** <Apa yang perlu dibuktikan lewat spike>
```

### B. Template `spec/capability-map.md`

```markdown
# Capability Map: <Nama Project> (V1)

## 1. Module Table
| Module id | Responsibility | Depends on |
|---|---|---|
| `core-foundation` | Docker DB, skema & migrasi, scoping isolasi, config, LLM Adapter, REST API dasar | — |
| `stage1-...` | Ingestion, normalisasi, quality gate, dedup, clustering/scoring, `agent_traces` | `core-foundation` |
| `qc-workflow` | State Checkpoint QC & aksi mutasi user | `stage1-...` |
| `stage2-...` | Deep analysis, verifier loop (rule + critic), sintesis, retry per item | `qc-workflow` |
| `export-...` | Render output akhir tanpa memanggil LLM ulang | `stage2-...` |
| `agent-copilot` | FastMCP Tool Server, agent harness, chat bridge, isolasi sesi | `qc-workflow`, `stage2-...`, `export-...` |
| `web-workspace` | Frontend Workspace + Chat Widget | `export-...`, `agent-copilot` |

## 2. Cross-Cutting Guardrails
1. **Isolasi Scope (Non-Negotiable):** Semua query DB, cache, tool, & chat terikat `entity_id`/`run_id`.
2. **Spike Sebelum Implementasi Penuh:** Validasi asumsi berisiko di `docs/intent/` sebelum coding modul terkait.
3. **Kontrak di Batas Modul:** Skema API/MCP/Pydantic didefinisikan di spec modul penyedia.
```

### C. Template `spec/SPEC-<module>.md`

```markdown
# Spec: `<module-id>` — V1

> **Module ID:** `<module-id>` (ref: `spec/capability-map.md`)
> **Depends on:** `<dependency>`
> **Status:** Proposed

## 1. Objective
## 2. Tech Stack
## 3. Commands
## 4. Project Structure
## 5. Data Model / Pipeline & Boundary Contracts
## 6. Code Style (sertakan 1 contoh fungsi/pola inti)
## 7. Testing Strategy (unit, integration, isolation — tanpa API sungguhan)
## 8. Boundaries
- **Always:** <aturan wajib setiap slice, misal pytest + ruff + scoping helper>
- **Ask first:** <perubahan dependency, port, schema besar, atau threshold>
- **Never:** <commit .env, panggil API asli di test, bocorkan logika antar modul>
## 9. Success Criteria
## 10. Out of Scope (Deferred)
## 11. Open Questions
```
