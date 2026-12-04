# Capability Map: Narrative Intelligence & Strategic Comms Playbook Generator (V1)

> **Status:** Approved — Lanjut ke Phase 1 (Specify) per modul sesuai urutan build.
> **Basis:** `docs/intent/narrative-intelligence-v1.md`, `docs/01-requirements.md`, `docs/02-system-design.md`

## 1. Module Table

| Module id | Responsibility | Depends on |
|---|---|---|
| `core-foundation` | Docker Compose (`PostgreSQL + pgvector`), skema DB & migrasi Alembic (termasuk isolasi ketat `entity_id`/`run_id`), config `.env`, LLM Adapter (`DeepSeek` + Pydantic JSON retry), dan REST API dasar (`entities`, `media-registry`, `runs`). | — |
| `stage1-ingestion-clustering` | *Multi-Angle Query Generation* (4 keranjang), *Exa Live Search* (+ `exa_url_cache` & *budget guard*), *Exa Normalizer* + *Media Registry* + *Content Quality Gate*, *2nd-Pass Deepening*, *Local Multilingual Embedding* (`pgvector`) + deduplikasi berlapis, *Narrative Arc Clustering* + *Multi-Factor Issue Scoring*, auto-revisi Tahap 1, dan `agent_traces` Tahap 1. | `core-foundation` |
| `qc-workflow` | Transisi state Checkpoint QC (`awaiting_qc`), REST API aksi QC (edit `title_only`, pindah `isu`/`info`/`discarded`, *merge* klaster, edit judul & urutan Top 8–10, pencarian Exa tambahan terikat ke `run_id`), serta dukungan *re-run* Tahap 2 tanpa mengulang Tahap 1. | `stage1-ingestion-clustering` |
| `stage2-analysis-playbook` | *Media Tier Weighting*, *Claim Decomposition & Evidence Check* (opsional *Exa Authority Check* ber-budget guard), bedah *framing* & peta *Stakeholder/POV* bersitasi `article_id`, penilaian dampak (Mode Politik & skema Mode Brand), Taktik Wijaya, *Playbook*, *Rule + Critic Verifier Loop*, sintesis dokumen (*Resume Eksekutif*, *Sorotan Media Asing*, *Matriks Aksi*), retry/resume per isu, dan `agent_traces` Tahap 2. | `qc-workflow` |
| `pdf-export` | Render 2 varian PDF editorial minimalis (*Executive Brief* & *Full Playbook*) via Jinja2 + Playwright Chromium sesuai standar `docs/sample-output-v1.pdf`, penyimpanan ke `storage/reports/`, metadata di tabel `reports`, dan endpoint download/regenerate tanpa memanggil LLM ulang. | `stage2-analysis-playbook` |
| `hermes-mcp-copilot` | FastMCP Tool Server di FastAPI (`save_entity_brief`, `run_stage1_exa`, `search_exa_extra`, `qc_action`, `run_stage2_analysis`, `revise_playbook`, `export_pdf`), setup Hermes Agent (DeepSeek + `SKILL.md` domain), *Conversational Brief Intake*, *Playbook Q&A/polish*, bridge `WS/POST /api/chat`, serta **isolasi sesi ketat per `entity_id`/`run_id`** (tanpa *Persistent Memory* lintas entitas di v1). | `qc-workflow`, `stage2-analysis-playbook`, `pdf-export` |
| `web-workspace` | Frontend Next.js (App Router + TypeScript) pola **Workspace (Kiri) + Chat Widget (Kanan)** dengan switcher/scope entitas terisolasi: *Entity Brief* preview & konfirmasi, *progress bar*, layar Checkpoint QC (`score_breakdown`), Dashboard Playbook, tab **Agent Trace / Audit**, export 2 varian PDF, dan Chat Widget tersinkronisasi dengan Hermes. | `pdf-export`, `hermes-mcp-copilot` |

## 2. Build Order & Dependency Flow

```text
core-foundation
  → stage1-ingestion-clustering
  → qc-workflow
  → stage2-analysis-playbook
  → pdf-export
  → hermes-mcp-copilot
  → web-workspace
```

*(Catatan: `pdf-export` dan fondasi MCP tools Tahap 1/QC di `hermes-mcp-copilot` dapat dikerjakan berdekatan setelah `stage2-analysis-playbook` stabil, dengan `export_pdf` disambungkan setelah `pdf-export` selesai.)*

## 3. Aturan Lintas Modul (Cross-Cutting Guardrails)

1. **Isolasi Entitas & Sesi (Non-Negotiable):** Setiap query DB, cache, MCP tool call, dan sesi chat Hermes wajib menyertakan scope `entity_id` (dan `run_id` bila relevan). Tidak ada *shared memory* lintas entitas di v1.
2. **Validasi Asumsi Sebelum Implementasi Penuh:**
   - Sebelum implementasi penuh `stage1-ingestion-clustering`, jalankan verifikasi singkat hasil Exa pada domain media Tier 1 Indonesia.
   - Sebelum implementasi penuh `hermes-mcp-copilot`, jalankan verifikasi singkat koneksi Hermes Agent ↔ DeepSeek ↔ FastMCP di Windows lokal.
3. **Kontrak di Batas Modul:** Skema REST API, MCP Tools, dan Pydantic payload antar modul didefinisikan pada spec modul penyedia (*provider*).
