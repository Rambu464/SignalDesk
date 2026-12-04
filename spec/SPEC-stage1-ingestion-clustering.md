# Spec: `stage1-ingestion-clustering` — V1

> **Module ID:** `stage1-ingestion-clustering` (ref: `spec/capability-map.md`)
> **Depends on:** `core-foundation`
> **Status:** Proposed — Menunggu review & approval sebelum masuk ke Phase 2 (Plan).

---

## 1. Objective

Membangun seluruh pipeline **Tahap 1 (Live Search Ingestion, Cleaning, Deduplikasi, Narrative Arc Clustering, & Multi-Factor Issue Scoring)** yang mengubah sebuah `analysis_run` berstatus `draft` menjadi kandidat **Top 8–10 Isu** + klasifikasi **Info vs. Isu** yang siap ditinjau di **Checkpoint QC (`awaiting_qc`)**.

Pipeline ini dijalankan secara asinkron via **FastAPI Background Tasks** (tanpa Redis/Celery), mencatat progres langkah demi langkah di `analysis_runs` (`progress_pct`, `current_step`, `stats`), mematuhi **Budget Guard** Exa, menjaga isolasi ketat per `run_id`/`entity_id`, dan merekam jejak eksekusi ke tabel `agent_traces`.

---

## 2. Tech Stack

- **Exa Client:** `httpx` langsung ke REST API `https://api.exa.ai/search` (terbukti di spike: 5/5 Tier 1 RI & 5/5 Internasional `CLEAN`, 2,3–3,2 detik/query).
- **Local Multilingual Embedding (CPU):** `fastembed` (`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, 384 dimensi — sesuai kolom `articles.embedding Vector(384)` di `core-foundation`, jauh lebih ringan daripada PyTorch di Windows).
- **LLM:** `LLMAdapter(tier="fast")` (`deepseek-chat` dari `core-foundation`) untuk *Query Generation*, identifikasi topik *2nd-Pass Deepening*, *Narrative Arc Clustering*, *Multi-Factor Issue Scoring*, dan auto-revisi Tahap 1.
- **Background Execution:** FastAPI `BackgroundTasks` dengan *in-process semaphore* (maksimal 2 run aktif bersamaan).

---

## 3. Commands

Jalankan dari root proyek `d:\Personal\Binokular\closure_project`:

```powershell
# Install dependency baru (fastembed) setelah disetujui
backend\.venv\Scripts\pip install -e "backend[dev]"

# Focused tests Tahap 1
backend\.venv\Scripts\pytest backend\tests\test_stage1_*.py -v

# Full suite & lint
backend\.venv\Scripts\pytest backend\tests -v
backend\.venv\Scripts\ruff check backend\app backend\tests
```

---

## 4. Project Structure

```text
backend/
├── app/
│   ├── services/
│   │   ├── exa_service.py              # Exa REST client, BudgetGuard, & exa_url_cache (TTL 24h)
│   │   └── embedding_service.py        # FastEmbed multilingual 384-dim wrapper + cosine similarity
│   ├── pipelines/
│   │   ├── __init__.py
│   │   └── stage1/
│   │       ├── __init__.py
│   │       ├── schemas.py              # Pydantic contracts: QueryPlan, DeepeningTopics, ClusterScoreResult
│   │       ├── query_planner.py        # Step 1.1: Multi-Angle 4-bucket query generation
│   │       ├── normalizer.py           # Step 1.3: Canonical URL, Subdomain Media Registry, Quality Gate
│   │       ├── dedup.py                # Step 1.5: Layered dedup (URL, title, embedding + 3-day window)
│   │       ├── cluster_scorer.py       # Step 1.6 & 1.7: Narrative Arc clustering, scoring, & self-correction
│   │       └── runner.py               # Orchestrator Tahap 1 (progress_pct, agent_traces, error handling)
│   └── api/
│       ├── runs.py                     # Tambah POST /api/runs/{run_id}/stage1 (trigger background task)
│       └── traces.py                   # GET /api/runs/{run_id}/traces (audit trail Tahap 1 & seterusnya)
└── tests/
    ├── test_stage1_normalizer.py       # URL canonicalization, subdomain registry lookup, quality gate
    ├── test_stage1_dedup.py            # Syndication dedup vs beda framing, time window, representative pick
    ├── test_stage1_exa_service.py      # Budget guard & exa_url_cache hit/miss (mocked httpx)
    └── test_stage1_pipeline.py         # End-to-end Stage 1 runner (mocked Exa + LLM + fake embedding -> awaiting_qc)
```

---

## 5. Pipeline & Boundary Contracts

### 5.1 REST API Baru (`stage1-ingestion-clustering`)

| Method & Path | Fungsi | Aturan |
|---|---|---|
| `POST /api/runs/{run_id}/stage1` | Memicu pipeline Tahap 1 di background (`202 Accepted`) | Validasi `get_run_scoped_or_404`. Tolak `409 Conflict` jika status bukan `draft`/`failed` atau concurrency limit (2 active runs) penuh. |
| `GET /api/runs/{run_id}/traces` | Mengambil daftar `agent_traces` terurut kronologis untuk `run_id` | Mendukung optional `entity_id` scope (`get_run_scoped_or_404`). |

### 5.2 Detail 7 Langkah Pipeline Tahap 1 (`runner.py`)

1. **Step 1.1 — Multi-Angle Query Generation (`progress_pct = 10`):**
   - `QueryPlannerAgent` (`deepseek-chat`) menyusun 6–10 query natural dari `Entity Brief` & `period_start`–`period_end` ke 4 keranjang:
     - `discovery_tier1` (2–3 query, `includeDomains` Tier 1 RI dari `media_registry`) + `discovery_open` (1 query open web).
     - `agenda_anchors` (1 query per agenda prioritas, max 3 query).
     - `risk_adversarial` (1–2 query kritik/polemik/oposisi/kompetitor).
     - `international` (1–2 query Bahasa Inggris, `includeDomains` media internasional dari `media_registry`).
   - Seluruh query dicatat ke `analysis_runs.executed_queries` dan `agent_traces`.

2. **Step 1.2 — Exa Live Search + Cache & Budget Guard (`progress_pct = 30`):**
   - `ExaService` menjalankan query ke `https://api.exa.ai/search` dengan `category="news"`, `startPublishedDate`, `endPublishedDate`, `contents={"text": True, "highlights": {"numSentences": 3}}`.
   - **Budget Guard:** Maksimal **10 query awal** (max 10 hasil/query) + **5 query 2nd-Pass Deepening** (max 5 hasil/query) per run.
   - **Cache (`exa_url_cache`):** URL kanonis yang sudah pernah diambil dalam 24 jam terakhir memakai payload cache untuk menghemat kuota.

3. **Step 1.3 — Exa Normalizer, Subdomain Media Registry, & Content Quality Gate (`progress_pct = 45`):**
   - **Canonical URL:** Hapus query tracking (`utm_*`, `fbclid`, `gclid`, `page=all`), prefix `www.`/`m.`, suffix `/amp`, dan trailing slash.
   - **Subdomain-to-Root Media Registry Lookup *(hasil spike)*:** Cek exact domain dulu (`asia.nikkei.com`), jika tidak ada strip subdomain bertahap (`nasional.kompas.com` → `kompas.com`, `ekonomi.bisnis.com` → `bisnis.com`). Fallback: `media_tier="Unclassified"`, `scope="Internasional"` jika TLD/bahasa non-ID, selain itu `"Nasional"`.
   - **Lightweight Text Cleaner *(hasil spike)*:** Hapus duplikasi baris judul di awal teks dan baris navigasi boilerplate (misal `## Top Results No results found...`).
   - **Content Quality Gate *(hasil spike)*:**
     - Deteksi marker blokir (`cloudflare`, `just a moment`, `access denied`, `403 forbidden`, `verify you are human`) → kosongkan teks sampah, set `content_status="title_only"`.
     - Jika panjang teks bersih `< 250` karakter → set `content_status="title_only"` *(ambang 250 dipilih agar ringkasan Reuters/Bloomberg/Nikkei ~740–1.000 karakter tetap `clean`)*.
     - Jika `>= 250` karakter bersih → `content_status="clean"`.

4. **Step 1.4 — 2nd-Pass Deepening (`progress_pct = 60`):**
   - `deepseek-chat` meninjau judul & `highlights` hasil Langkah 1.3, lalu memilih 0–5 topik mendadak paling panas yang butuh tanggapan otoritas atau pembanding lintas media.
   - Jika ada, `ExaService` menjalankan maksimal 5 query tambahan (`numResults=5`, `query_bucket="deepening"`), lalu dinormalisasi lewat Langkah 1.3.

5. **Step 1.5 — Local Embedding (`384-dim`) & Layered Deduplication (`progress_pct = 75`):**
   - Hitung embedding (`title + highlights / lead paragraph`) via `EmbeddingService` (FastEmbed CPU) dan simpan ke `articles.embedding`.
   - Deduplikasi berlapis (hanya dalam `run_id` yang sama):
     1. Exact `canonical_url` match.
     2. Fuzzy normalized title similarity (`>= 0.88`) atau embedding cosine similarity (`>= 0.92`) **dalam jendela waktu ≤ 3 hari**.
   - **Duplikat vs. Beda Framing:** Artikel peristiwa sama dengan framing/isi berbeda (`cosine < 0.92` dan title tidak kembar) **tetap `is_canonical=True`** agar perbandingan framing tetap utuh.
   - Artikel duplikat/sindikasi ditandai `is_canonical=False` dengan `duplicate_group_id` sama; representatif dipilih berdasarkan prioritas: `clean` terpanjang → `Media Tier` tertinggi → `published_at` paling awal, dan `syndication_meta` menyimpan daftar media & jumlah sindikasi.

6. **Step 1.6 — Narrative Arc Clustering & Multi-Factor Issue Scoring (`progress_pct = 90`):**
   - Pra-pengelompokan ringan berbasis cosine similarity (`>= 0.70`) pada artikel kanonis agar konteks LLM terstruktur.
   - `ClusterScorerAgent` (`deepseek-chat`) membentuk klaster berbasis **Narrative Arc** (memisahkan berita rutin/seremonial sebagai `info` dari polemik/risiko sebagai `isu`, sambil menyatukan pro & kontra atas peristiwa sama dalam 1 klaster).
   - Setiap klaster mendapat `priority_score` (0–100) + `score_breakdown` JSONB (`media_tier`, `international_coverage`, `tension_polarization`, `agenda_alignment`, `impact_estimate`).
   - Top 8–10 klaster `isu` dengan skor tertinggi diberi `priority_rank` `1..N` dan `is_selected_stage2 = True`.

7. **Step 1.7 — Stage 1 Self-Correction Gate (`progress_pct = 100`, status → `awaiting_qc`):**
   - Pemeriksaan deterministik: (a) tidak ada klaster kosong tanpa artikel, (b) seluruh `article_id` valid milik `run_id` ini, (c) semua klaster `isu` punya `score_breakdown` lengkap, (d) tidak ada judul klaster kembar.
   - Jika gagal validasi, jalankan **maksimal 1x auto-revisi** ke `ClusterScorerAgent`, lalu simpan hasil akhir ke `issue_clusters` & update `articles.cluster_id`, catat `agent_traces`, dan ubah status run menjadi **`awaiting_qc`**.

---

## 6. Code Style

Gunakan fungsi murni (*pure functions*) untuk normalisasi, quality gate, dan deduplikasi agar mudah diuji tanpa DB/jaringan:

```python
from urllib.parse import urlparse


def lookup_media_domain(
    url: str,
    registry_by_domain: dict[str, tuple[str, str, str]],
) -> tuple[str, str, str]:
    host = (urlparse(url).netloc or "").lower().split(":")[0]
    if host.startswith("www."):
        host = host[4:]
    parts = host.split(".")
    for i in range(len(parts) - 1):
        candidate = ".".join(parts[i:])
        if candidate in registry_by_domain:
            return registry_by_domain[candidate]
    scope = "Internasional" if not host.endswith(".id") else "Nasional"
    return (host or "Unknown", "Unclassified", scope)
```

---

## 7. Testing Strategy

- **Unit Tests (cepat, tanpa jaringan / tanpa unduh model ONNX):**
  1. `test_stage1_normalizer.py`: canonical URL (`utm_*`, `/amp`, `m.`), subdomain-to-root lookup (`nasional.kompas.com` → `Kompas.com / Tier 1`, `asia.nikkei.com` → `Nikkei Asia / Tier 1`), boilerplate cleaning, dan Quality Gate (`BLOCKED` → `title_only`, `<250 chars` → `title_only`, `750 chars Reuters` → `clean`).
  2. `test_stage1_dedup.py`: exact URL dedup, syndication dedup dalam 3 hari memilih representatif terbaik & menyimpan `syndication_meta`, berita >3 hari tetap terpisah, dan berita beda framing (`cosine < 0.92`) tetap `is_canonical=True`.
  3. `test_stage1_exa_service.py`: budget guard menolak query melewati batas, `exa_url_cache` mencegah duplicate fetch dalam 24 jam (mocked `httpx`).
- **Integration Test (dengan PostgreSQL lokal + mocked Exa/LLM + fake deterministic 384-dim embedder):**
  4. `test_stage1_pipeline.py`: menjalankan `run_stage1_pipeline` end-to-end hingga status berubah `draft` → `awaiting_qc`, memverifikasi `articles` tersimpan dengan `embedding`, `issue_clusters` memiliki `score_breakdown` & `priority_rank`, `agent_traces` tercatat, `POST /api/runs/{id}/stage1` menolak `409` jika sudah running/selesai, dan data tidak bocor ke entitas lain.

---

## 8. Boundaries

- **Always:**
  - Semua artikel, klaster, dan trace Tahap 1 terikat ketat pada `run_id` milik `entity_id` terkait.
  - Jalankan `pytest` dan `ruff check` setelah setiap slice.
  - Patuhi **Budget Guard** (maks 10 query awal + 5 deepening per run).
- **Ask first:**
  - Menambah dependency `fastembed` ke `backend/pyproject.toml` (butuh konfirmasi di review spec ini).
  - Mengubah ambang batas deduplikasi (`0.92`) atau quality gate (`250` karakter).
- **Never:**
  - Memanggil Exa API atau DeepSeek API sungguhan di dalam unit/integration test otomatis (`pytest`).
  - Mengimplementasikan aksi mutasi Checkpoint QC atau analisis Tahap 2 di modul ini.

---

## 9. Success Criteria

`stage1-ingestion-clustering` dinyatakan selesai apabila:
1. `POST /api/runs/{run_id}/stage1` mengembalikan `202 Accepted` dan menjalankan pipeline di background dengan pembaruan `progress_pct` & `current_step` di PostgreSQL.
2. Seluruh 4 keranjang + *2nd-Pass Deepening* patuh pada **Budget Guard** dan memanfaatkan `exa_url_cache`.
3. Subdomain media Tier 1 RI (`nasional.kompas.com`, `ekonomi.bisnis.com`, dll.) terpetakan akurat ke `media_registry`, dan Quality Gate memisahkan `clean` vs `title_only` sesuai ambang `< 250` karakter + deteksi blokir.
4. Deduplikasi berlapis menggabungkan duplikat/sindikasi (≤ 3 hari) sambil mempertahankan berita beda framing tetap terpisah (`is_canonical=True`).
5. `ClusterScorerAgent` + gerbang auto-revisi (max 1x) menghasilkan kandidat `isu` (Top 8–10 dengan `score_breakdown`) & `info`, memindahkan status run ke `awaiting_qc`, dan mencatat seluruh jejak ke `GET /api/runs/{run_id}/traces`.
6. Seluruh test (`pytest backend/tests -v`) dan `ruff check` lulus 100%.

---

## 10. Out of Scope (Deferred)

- Aksi mutasi Checkpoint QC (edit `title_only`, pindah kategori, merge, reorder, pencarian Exa manual tambahan) → modul `qc-workflow`.
- Bedah mendalam Tahap 2, Taktik Wijaya, Verifier loop, dan Playbook → modul `stage2-analysis-playbook`.
- Export PDF → modul `pdf-export`.
- MCP Tools & Hermes Agent → modul `hermes-mcp-copilot`.

---

## 11. Open Questions

1. **Dependency `fastembed`:** Spec ini memilih `fastembed` (ONNX CPU, ringan di Windows, model `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` 384-dim) dibandingkan `sentence-transformers` (PyTorch ~2GB). Apakah setuju menambahkan `fastembed` ke `backend/pyproject.toml`?
2. **Concurrency Limit (`max 2 active runs`):** Setuju membatasi maksimal 2 pipeline Tahap 1 berjalan bersamaan di lokal (mengembalikan `409 Conflict` jika penuh)?
