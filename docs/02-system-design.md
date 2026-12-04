# System Design & Architecture — Narrative Intelligence & Strategic Comms Playbook Generator (v1)

> **Status:** Baseline v1 Disepakati (Poin 1–6 + Hermes Agent Harness selesai dibahas · Mode Ingestion: **Full Exa Live Search**)

---

## 1. Tech Stack, Pemisahan Service, & Database — ✅ Disepakati

### 1.1 Arsitektur Aplikasi (Separated Frontend, Hermes Agent Harness, & FastAPI Domain Engine)
Sistem memisahkan lapisan antarmuka (Workspace + Chat Widget), lapisan orkestrasi agen (Hermes Agent), dan mesin pemrosesan data deterministik (FastAPI + PostgreSQL):

- **Frontend (Web App):** **Next.js (TypeScript)** — pola **Workspace (Kiri) + Chat Widget (Kanan)**
  - *Sisi Kiri (Workspace Interaktif):* Preview & konfirmasi *Entity Brief*, *progress bar* analisis, layar **Checkpoint QC** (editing, pemindahan Info ↔ Isu, *merge*, urutan Top 8–10 beserta `score_breakdown`), *Dashboard Playbook*, tab **Agent Trace / Audit**, serta export 2 varian PDF.
  - *Sisi Kanan (Chat Widget):* Terhubung langsung ke **Hermes Agent** untuk *trigger brief* awal berbasis percakapan, aksi QC lewat bahasa natural, eksplorasi tambahan ke Exa, serta tanya-jawab/poles *Playbook*.
- **Agent Harness & Chat Gateway:** **Hermes Agent (Nous Research)**
  - Bertindak sebagai otak percakapan, *Interactive Brief Intake* (memetakan chat awal → bertanya kelengkapan), pengelola *Persistent Memory* (`MEMORY.md` / `USER.md`) & *Reusable Domain Skills* (`SKILL.md` untuk Mode Politik/Brand & Metafora Wijaya), serta orkestrator yang memanggil fungsi backend melalui **MCP (Model Context Protocol)**.
  - Mendukung juga aktivasi kanal eksternal bawaan Hermes (**Telegram, WhatsApp, & Cron scheduling**) sejak v1 melalui konfigurasi gateway tanpa mengubah backend inti.
- **Backend Domain Engine & MCP Tool Server:** **Python (FastAPI + FastMCP)**
  - Mengekspos seluruh kapabilitas deterministik sebagai **REST API** (untuk Next.js) dan **MCP Tools** (untuk Hermes Agent).
  - Bertanggung jawab atas *Exa Multi-Angle Live Search*, *Media Registry*, *Content Quality Gate*, deduplikasi & *Local Embedding*, *Rule + Critic Verifier Loop*, pencatatan `agent_traces`, serta pembuatan 2 varian PDF.
- **Database Utama:** **PostgreSQL** (dengan ekstensi `pgvector` untuk deduplikasi & klasterisasi berbasis *embedding*).
  - Menggunakan kolom `JSONB` untuk menyimpan data analisis yang terstruktur namun fleksibel (*Entity Brief*, *score breakdown*, perbandingan *framing*, peta POV, *Playbook*, dan `agent_traces`).

### 1.2 Strategi Environment (Local-First, Cloud-Ready)
- Pada fase initial/pengujian lokal, **belum mengikat ke penyedia hosting tertentu**.
- PostgreSQL dijalankan secara lokal menggunakan **Docker Compose**, sedangkan Next.js dan FastAPI berjalan secara lokal.
- Seluruh kredensial dan konfigurasi (`DATABASE_URL`, `DEEPSEEK_API_KEY`, `EXA_API_KEY`) dikelola melalui `.env` sehingga aplikasi siap dipindahkan ke VPS atau layanan cloud kapan pun tanpa mengubah arsitektur kode.

---

## 2. Pipeline Full Exa Live Search, Klasterisasi, & Eksekusi Asinkron — ✅ Disepakati

### 2.1 Eksekusi Asinkron & Progress Tracking (Tanpa Redis/Celery)
- Untuk menjaga kesederhanaan instalasi lokal dan v1, sistem **tidak menggunakan message broker terpisah (seperti Redis/Celery)**.
- Eksekusi Tahap 1 dan Tahap 2 dijalankan melalui **FastAPI Background Tasks** dengan pelacakan status dan persentase progres yang disimpan langsung di **PostgreSQL** (`analysis_runs`).
- Frontend memantau progres secara *real-time* (via *polling* ringan atau *Server-Sent Events / SSE*) untuk menampilkan *progress bar* per tahap. Karena status tersimpan di database, progres tetap aman meskipun browser di-*refresh*.

### 2.2 Strategi Ingestion Full Exa: 4 Keranjang Utama + 2nd-Pass Deepening
Sumber data v1 sepenuhnya menggunakan **Exa Live Search** (*neural/semantic search*) dengan parameter `category="news"`, `startPublishedDate`–`endPublishedDate` sesuai periode user, `text=True`, dan `highlights=True`.

Berdasarkan **`Entity Brief`** dan **periode pemantauan**, `deepseek-chat` menyusun query natural lintas sudut pandang ke dalam **4 keranjang utama + 1 putaran pendalaman**:
1. **Keranjang 1 — Radar Berita Utama (*Discovery*):** Menangkap isu besar & kejadian mendadak di luar *Entity Brief*. Dijalankan dalam 2 batch: batch media Tier 1 RI (`includeDomains`: Kompas, Tempo, Detik, CNN, CNBC, Antara, Bisnis, Kontan, dll.) + batch *open web* agar media investigatif tetap tertangkap (~20–30 artikel).
2. **Keranjang 2 — Radar Agenda Prioritas (*Entity Anchors*):** 1 query spesifik per agenda/program prioritas dari *Entity Brief* agar isu unggulan selalu terpantau (~15–25 artikel).
3. **Keranjang 3 — Radar Kritik & Polemik (*Risk / Adversarial*):** Menggunakan konteks oposisi/kompetitor/regulator dari *Entity Brief* untuk menangkap kritik, polemik, dan suara pengkritik agar tidak terjebak *echo chamber* berita positif (~15–20 artikel).
4. **Keranjang 4 — Radar Media Internasional (*External Lens*):** Query Bahasa Inggris natural dengan `includeDomains` media internasional kredibel (Reuters, Bloomberg, AFP, CNA, SCMP, Nikkei, Jakarta Post, FT, dll.) + 1 query *open English news* (~10–15 artikel).
5. **Keranjang 5 — Pendalaman Dinamis (*2nd-Pass Deepening*, Jalur Standar):** Setelah Keranjang 1–4 terkumpul (~60–90 artikel), `deepseek-chat` secara otomatis mengidentifikasi 3–5 topik mendadak paling panas lalu menjalankan putaran cepat (max 3–5 query × 5 hasil) untuk mencari tanggapan otoritas & pembanding lintas media agar tiap isu panas selalu kaya sudut pandang. *(Otomatis dilewati hanya jika tidak ada topik panas tambahan yang perlu didalami).*

### 2.3 Exa Normalizer, Media Registry, & Content Quality Gate
- **Skema Kolom Ramping & Kontekstual:** Hasil Exa dinormalisasi ke skema universal (`title`, `url`, `canonical_url`, `published_at`, `media_name`, `media_tier`, `scope`, `content`, `highlights`, `query_bucket`).
- **Media Registry Internal:** File konfigurasi/tabel berisi ~50–100 domain media utama Indonesia dan internasional untuk memetakan `domain` → `Media Name`, `Media Tier` (`Tier 1` / `Tier 2` / `Tier 3`), dan `Scope` (`Nasional` / `Internasional`). Domain yang belum terdaftar otomatis mendapat fallback `Unclassified` (bobot setara Tier 3) dan deteksi `Scope` berbasis bahasa/TLD.
- **Content Quality Gate:** Mendeteksi otomatis artikel dengan konten kosong, terlalu pendek, tidak relevan dengan entitas, atau halaman blokir (*Cloudflare / 403 / boilerplate*). Artikel rusak dibuang teks sampahnya dan ditandai `title_only` (atau dieliminasi bila *noise*).

### 2.4 Strategi Deduplikasi Berlapis
Karena 1 artikel dapat muncul dari beberapa keranjang query atau portal sindikasi berbeda, deduplikasi diterapkan secara berlapis:
1. **Normalisasi URL (*Canonical URL*):** Menghapus parameter tracking (`utm_*`, `?page=all`, `/amp`, subdomain `m.`, variasi protokol).
2. **Normalisasi & Fuzzy Title Matching:** Membersihkan tag/prefix/suffix sindikasi sebelum pencocokan judul.
3. **Kemiripan Isi (*Content Fingerprinting* + Embedding):** Membandingkan kemiripan `highlights`/paragraf awal untuk menangkap berita sindikasi (misal AFP/Reuters atau Antara) yang judulnya berbeda.
4. **Batasan Jendela Waktu (*Time Window*):** Penggabungan duplikat hanya berlaku dalam rentang waktu berdekatan (1–3 hari); berita mirip berjarak jauh dipertahankan sebagai perkembangan kronologis.
5. **Pembedaan *Duplikat* vs. *Beda Framing* & Pemilihan Representatif:**
   - Berita tentang peristiwa sama tetapi memiliki **sudut pandang/framing berbeda tidak digabung sebagai duplikat** — tetap disimpan terpisah dalam klaster isu yang sama agar perbandingan *framing* dan peta POV tetap utuh.
   - Untuk duplikat/sindikasi, dipilih 1 artikel representatif (*canonical*) berdasarkan prioritas *(konten terlengkap → Media Tier tertinggi → terbit paling awal)* sambil menyimpan daftar media & jumlah sindikasi sebagai metadata jangkauan.

### 2.5 Alur Ringkas Tahap 1 (Full Exa + Hybrid Embedding & LLM)
1. **Multi-Angle Query Generation (`deepseek-chat`)** → susun query 4 keranjang utama dari *Entity Brief* & periode.
2. **Exa Live Search (Keranjang 1–4)** → ambil ~60–90 artikel berita + `highlights` secara paralel.
3. **Exa Normalizer, Media Registry, & Quality Gate** → petakan metadata media & saring konten rusak/noise.
4. **2nd-Pass Deepening (Jalur Standar, ber-budget guard)** → `deepseek-chat` identifikasi 3–5 topik mendadak paling panas → 3–5 query Exa tambahan (max 5 hasil/query) untuk memperkaya tanggapan otoritas & pembanding lintas media.
5. **Deduplikasi Berlapis & Klasterisasi Awal (`pgvector` Local Embedding)** → kelompokkan duplikat/sindikasi & topik serupa.
6. **Narrative Arc Clustering & Multi-Factor Issue Scoring (`deepseek-chat`)** → pisahkan/gabungkan klaster berbasis alur cerita (*narrative arc*, agar berita seremonial terpisah dari polemik sementara pro-kontra peristiwa sama tetap menyatu), pilah **Info vs. Isu**, dan hitung **Multi-Factor Issue Scoring** (bobot *Media Tier*/Asing, tensi pro-kontra, keterkaitan agenda *Entity Brief*, dan estimasi dampak) untuk menghasilkan kandidat **Top 8–10 Isu** menuju **Checkpoint QC**.

---

## 3. Strategi LLM, Prompting, & Integrasi Exa — ✅ Disepakati

### 3.1 LLM Adapter & Strategi Tiered Model (DeepSeek)
Sistem menggunakan **LLM Abstraction Layer** (berbasis OpenAI-compatible SDK / LiteLLM) dengan validasi **Structured Output (Pydantic JSON Schema + auto-retry)** sehingga model dapat diganti melalui `.env` tanpa mengubah logika pipeline:
- **Tahap 1 (Cepat & Hemat):** `deepseek-chat` — digunakan untuk *Multi-Angle Query Generation*, identifikasi topik *2nd-Pass Deepening*, *Narrative Arc Clustering*, pemilahan **Info vs. Isu**, dan *Multi-Factor Issue Scoring*.
- **Tahap 2 (Deep Analysis & Strategi):** `deepseek-reasoner` *(dapat dialihkan ke `deepseek-chat` lewat `.env` bila menginginkan latensi lebih rendah)* — digunakan untuk *Claim Decomposition*, bedah *framing* antar media, peta *Stakeholder/POV*, penilaian dampak, pemetaan Taktik Wijaya, penyusunan *Playbook*, dan Resume Eksekutif.
- **Embedding Model (Local-First):** Karena DeepSeek tidak menyediakan endpoint embedding sendiri, sistem menggunakan **Local Multilingual Embedding** di Python (`fastembed` / `sentence-transformers` berbahasa Indonesia & Inggris) secara default. Gratis, berjalan lokal di CPU dalam hitungan detik, dan dibungkus adapter agar mudah diganti bila perlu.

### 3.2 Guardrail Anti-Halusinasi & Penguatan Kualitas Analisis (Tahap 2)
- **Source & Media Tier Weighting:** Artikel sumber diberi bobot prioritas berdasarkan `Media Tier`, `Scope`, dan klasifikasi media internasional dari *Media Registry* sehingga bedah *framing* menyorot *opinion maker*, bukan portal sindikasi.
- **Claim Decomposition & Evidence Check:** Setiap isu final dipecah menjadi klaim inti (pihak kita vs. pengkritik) dan dicek silang terhadap artikel sumber (wajib menyertakan sitasi `article_id`). Apabila klaim/kritik tidak memiliki data pendukung di artikel sumber, prompt melarang LLM mengarang fakta dan mencatatnya secara eksplisit sebagai **`Evidence Gap` / `Data Gap`** di dalam *Data Checklist*.
- **Lightweight Stakeholder / POV Mapping:** Mengekstrak aktor yang bersuara (pihak terkait, otoritas/regulator, pakar/ekonom, oposisi/pengkritik, publik/konsumen, media asing) ke dalam 3 posisi: **`Pro`**, **`Kontra`**, dan **`Netral-Teknis`** (penting sebagai jangkar taktik *Balancing*).

### 3.3 Budget Guard & Caching Exa API
- **Tahap 1 Budget Guard:** Batas tegas jumlah query & hasil per *run* (4 keranjang utama ~8–10 query + *2nd-Pass Deepening* max 3–5 query) dengan caching query/URL di PostgreSQL (`exa_url_cache`) agar run ulang dalam periode berdekatan tidak boros kuota.
- **Tahap 2 — Exa Authority Check (Opsional & Terbatas):** Hanya dijalankan untuk Top 8–10 isu final apabila *Claim Decomposition* mendeteksi *Evidence Gap* terkait pernyataan resmi otoritas/regulator terkait, dengan batas ketat maksimal **1–2 query per isu** (dapat di-*toggle off* di konfigurasi run).

### 3.4 Arsitektur Agent Harness (Hermes Agent + FastAPI MCP Domain Engine)
Sistem menggabungkan fleksibilitas **Hermes Agent** (sebagai *conversational harness*, *memory/skills*, dan *orchestrator*) dengan ketegasan **FastAPI MCP Domain Engine** (Pola A — *Deterministic Spine + Bounded Agentic Loops*):

- **Lapisan Hermes Agent (Chat Gateway, Brief Intake, Memory, & Skills):**
  1. **Interactive Brief Intake (Trigger Chat Awal):** User memulai analisis dengan mengetik santai di Chat Widget (misal *"Buatkan monitoring Prabowo minggu ini, fokus ekonomi & MBG"*). Hermes langsung memetakan field yang sudah jelas, **bertanya balik singkat** untuk melengkapi detail kosong (periode pasti, stakeholder/oposisi khusus, opsi *Authority Check*), menampilkan draf *Entity Brief* ke Workspace UI untuk konfirmasi, lalu menyimpan ke PostgreSQL dan memicu Tahap 1.
  2. **Persistent Memory & Domain Skills:** Menyimpan preferensi gaya bahasa pimpinan/klien di `MEMORY.md` / `USER.md` serta panduan kerangka analisis (*Mode Politik*, *Mode Brand*, *Metafora Wijaya*) sebagai `SKILL.md` yang dapat dipelajari ulang lintas sesi.
  3. **Chat Copilot Lintas Tahap:** Di Checkpoint QC dan Dashboard Playbook, user dapat memberi perintah lewat chat (*merge* isu, cari tambahan berita Exa, poles *Core Message*, tanya kutipan sumber) yang dieksekusi Hermes melalui **MCP Tools** FastAPI dan otomatis menyinkronkan Workspace UI.
- **Lapisan FastAPI Domain Engine (MCP Tools, Bounded Exploration, & Verifier Loop):**
  1. **Sub-Agen Terfokus dengan Kontrak Pydantic:** `QueryPlannerAgent`, `ClusterScorerAgent`, `IssueAnalystAgent`, `PlaybookStrategistAgent`, dan `VerifierAgent`.
  2. **Bounded Exploration ke Exa:** Eksplorasi tambahan terkontrol di 2 titik: *Tahap 1 Adaptive Deepening* (max 3–5 query) dan *Tahap 2 Evidence-Driven Authority Check* (max 1–2 query/isu).
  3. **Per-Stage Self-Correction & Verifier Loop:**
     - *Gerbang Koreksi Tahap 1 (sebelum Checkpoint QC):* Cek *noise*, klaster kembar yang lupa digabung, dan kelengkapan `score_breakdown` → **max 1x auto-revisi**.
     - *Verifier & Critic Loop Tahap 2 (per isu):* Gabungan **Rule Verifier** (validasi Pydantic + validitas sitasi `article_id`) dan **LLM Critic** (`VerifierAgent` memakai `deepseek-chat` untuk cek *Evidence Gap*, konsistensi Taktik Wijaya ↔ *Playbook*, & gaya non-generik) → **max 1–2 putaran revisi terarah** (dengan *warning flag* bila masih ada catatan minor).
     - *Document Consistency Check (sebelum `completed`):* Pastikan seluruh Top 8–10 isu tercatat di **Matriks Rencana Aksi** & selaras dengan **Resume Eksekutif**.
  4. **Tracing & Audit UI (`agent_traces`):** Seluruh jejak eksekusi (agen, versi prompt, tool/MCP calls, query Exa, token, latensi, hasil Verifier, jumlah revisi) direkam ke PostgreSQL dan ditampilkan pada tab **"Agent Trace / Audit"** di Web App.

---

## 4. Arsitektur Data Model & State Checkpoint QC — ✅ Disepakati

### 4.1 Entitas Inti di PostgreSQL
Sistem menyimpan seluruh arsip analisis per klien pada 6 tabel inti (+ 2 tabel pendukung):
1. **`entities` (Entity Brief):** Profil entitas/klien yang dapat digunakan berulang lintas periode (`name`, `domain_type`: `politik` | `brand`, agenda prioritas, konteks ekosistem dalam `JSONB`).
2. **`analysis_runs` (Sesi Analisis):** Mewakili 1 sesi analisis per *Entity* & periode pemantauan (`period_start`, `period_end`, opsi *authority check* Tahap 2, daftar query yang dieksekusi, `status`, `progress_pct`, `current_step`, serta ringkasan statistik).
3. **`articles` (Artikel Hasil Exa & Deduplikasi):** Menyimpan berita hasil *Full Exa Live Search* (`title`, `url`, `canonical_url`, `published_at`, `media_name`, `media_tier`, `scope`, `content`, `highlights`, `query_bucket`, `embedding` `pgvector`, `content_status`: `clean` | `manual_edited` | `title_only`, serta `duplicate_group_id` dan `is_canonical`).
4. **`issue_clusters` (Kandidat Info/Isu & State QC):** Menyimpan klaster hasil Tahap 1 dan hasil penyesuaian QC (`title`, `classification`: `isu` | `info` | `discarded`, `priority_rank` untuk Top 8–10, `priority_score` + `score_breakdown` `JSONB` dari *Multi-Factor Issue Scoring*, `is_selected_stage2`, `is_international_highlight`, serta relasi ke `articles`).
5. **`issue_analyses` (Bedah Tahap 2 per Isu):** Output terstruktur (`JSONB`) per isu terpilih: perbandingan *framing* antar media (berbobot *Media Tier* / *opinion maker*), **Claim Decomposition & Evidence Check**, peta **Stakeholder / POV** (`Pro`, `Kontra`, `Netral-Teknis`) bersitasi `article_id`, Penilaian Dampak, pemetaan Taktik Wijaya (1–2 taktik), dan **Playbook** (*Core Message*, *Talking Points*, *Counter-Narrative & Data Checklist / Evidence Gap*, *Content Angles*, *Do's & Don'ts*).
6. **`reports` (Sintesis Dokumen & Arsip PDF):** Menyimpan **Resume Eksekutif**, **Sorotan Media Internasional** (muncul otomatis jika terdeteksi), **Matriks Rencana Aksi**, serta metadata/path file PDF hasil export.
7. **`media_registry` (Lookup Media):** Daftar domain media utama RI & internasional beserta `media_name`, `media_tier`, dan `scope` (dapat ditambah/diedit analis).
8. **`exa_url_cache` (Utility Cache):** Cache konten URL hasil Exa untuk efisiensi kuota.
9. **`agent_traces` (Audit Trail Agent Harness):** Menyimpan jejak eksekusi tiap langkah agen (`run_id`, `stage`, `agent_name`, `prompt_version`, `tool_calls` `JSONB`, `token_usage`, `latency_ms`, `verifier_status`, `revision_count`, `warning_flags`) untuk transparansi di tab **Agent Trace / Audit** dan evaluasi prompt.

### 4.2 Siklus State & Aksi Checkpoint QC (v1)
Alur status sebuah `analysis_run`:
`draft` → `stage1_running` → **`awaiting_qc`** → `stage2_running` → `completed` *(atau `failed` dengan pesan error)*

- **Revisi Tanpa Ulang Tahap 1:** Seluruh perubahan QC langsung disimpan di PostgreSQL. Analis dapat kembali mengedit hasil QC dan menjalankan ulang **Tahap 2 saja** (atau generate ulang PDF saja) tanpa mengulang pencarian & klasterisasi Tahap 1.
- **Cakupan Aksi QC (v1 — Ringkas & Fokus):**
  1. Edit/tempel manual teks artikel bermasalah (`title_only`).
  2. Pindahkan item antar kategori (**Isu ↔ Info ↔ Buang**).
  3. Gabungkan (**Merge**) 2 atau lebih isu yang serupa.
  4. Ubah judul isu & atur urutan prioritas **Top 8–10 Isu** final *(dilengkapi tampilan transparan `score_breakdown`)*.
  *(Aksi Split / pemecahan isu berada di luar cakupan v1 untuk menjaga UX QC tetap sederhana).*

---

## 5. Mekanisme Export PDF — ✅ Disepakati

### 5.1 Engine & Teknologi Rendering
- **Template:** HTML/CSS berbasis **Jinja2** di backend FastAPI.
- **PDF Engine:** **Playwright Python (Headless Chromium)** — instalasi mulus di Windows maupun Linux/Docker, mendukung presisi CSS modern, *page break* rapi per isu, tautan klik aktif, dan penomoran halaman otomatis (`X / N`) di footer.
- **Penyimpanan:** File PDF hasil export disimpan di direktori lokal (`storage/reports/`) dengan metadata tercatat di tabel `reports`, sehingga dapat diunduh ulang atau di-*regenerate* kapan saja tanpa memanggil ulang LLM.

### 5.2 Gaya Visual (Editorial Minimalis)
Mengacu pada standar visual di [sample-output-v1.pdf](file:///d:/Personal/Binokular/closure_project/docs/sample-output-v1.pdf):
- Format A4 editorial bersih (*Swiss/Executive Editorial*): margin lega, tipografi serif (judul/narasi) + sans-serif (label/tabel), garis rambut (*hairline*), monokrom dengan **1 aksen warna utama** (default marun `#8B1E24`, dapat disesuaikan per *Entity* ke depannya).
- Menghindari elemen bergaya dashboard/SaaS yang ramai (tanpa *badge* pastel, tanpa kartu kotak berlebihan); kotak berlatar tipis ber-border kiri aksen hanya digunakan secara konsisten untuk blok **Strategi Aksi Metafora Wijaya**.
- Sitasi artikel pada PDF ditampilkan dengan superskrip angka editorial (`¹`, `²`) yang merujuk ke daftar *Sumber Liputan* tiap isu (sementara pemetaan `article_id` lengkap tetap tersedia di Dashboard).

### 5.3 Dua Varian Export PDF (Dari 1 Analisis yang Sama)
Tanpa panggilan LLM tambahan, sistem menyediakan 2 opsi unduhan dari data *run* yang sama untuk melayani audiens berbeda:
1. **Executive Brief (~10–12 halaman):** Untuk **Pimpinan / Decision Maker** — mencakup Resume Eksekutif, Pemilahan Info vs. Isu, Bedah Isu & Taktik Wijaya (1 halaman per isu, tanpa halaman *Playbook*), Sorotan Media Internasional (jika terdeteksi), dan Matriks Rencana Aksi.
2. **Full Strategic Playbook (~20–24 halaman):** Untuk **Tim Strategis, Jubir, & Tim Konten** — mencakup seluruh isi *Executive Brief* ditambah 1 halaman **Playbook** per isu (*Core Message & Talking Points*, *Counter-Narrative & Data Checklist* dengan penanda **`Data Gap`**, *Content Angles* per kanal, serta *Do's & Don'ts*).

---

## 6. Autentikasi, Keamanan, & Batasan Operasional v1 — ✅ Disepakati

### 6.1 Autentikasi (Single Workspace di v1)
- Untuk mempercepat pengujian lokal dan penggunaan internal tim, v1 berjalan sebagai **single workspace tanpa login/RBAC berlapis**.
- Struktur database tetap dirancang ramah ekspansi apabila ke depannya diperlukan autentikasi dan pemisahan peran (*Pimpinan*, *Analis*, *Tim Konten*).

### 6.2 Keamanan Dasar Kredensial
- Seluruh API key (`DEEPSEEK_API_KEY`, `EXA_API_KEY`, `DATABASE_URL`) hanya diakses oleh backend melalui `.env` (terlindungi di `.gitignore`) dan tidak pernah dikirim ke Frontend.

### 6.3 Batasan Operasional & Ketahanan Pipeline
- **Concurrency Terbatas:** Eksekusi pipeline berat dibatasi maksimal **1–2 *run* aktif bersamaan** agar penggunaan CPU/RAM lokal (*local embedding* & Playwright PDF) tetap stabil.
- **Retry & Resume per Isu:** Pemanggilan DeepSeek dan Exa dilengkapi *timeout* + *auto-retry*. Pada Tahap 2, hasil analisis tiap isu disimpan satu per satu ke PostgreSQL sehingga apabila terjadi gangguan di tengah proses, isu yang sudah selesai tidak perlu diulang dan token tetap hemat.

---

## 7. Ringkasan Arsitektur, Flowchart, Struktur Proyek, & Kontrak API Utama

### 7.1 Diagram Arsitektur Sistem (Hermes Agent + FastAPI MCP Domain Engine)

```mermaid
flowchart TD
    User(["Pengguna\n(Analis · Pimpinan · Tim Konten)"])

    subgraph FE["1. Frontend — Next.js (Workspace + Chat Widget)"]
        direction TB
        FE_WS["Workspace Panel (Kiri)\nDraft Entity Brief · Progress Bar · Checkpoint QC\nDashboard Playbook · Tab Agent Trace · Export PDF"]
        FE_CHAT["Chat Widget (Kanan)\nTrigger Brief Awal · Perintah QC · Poles Playbook"]
    end

    subgraph HERMES["2. Agent Harness & Gateway — Hermes Agent"]
        direction TB
        H_CORE["Hermes Agent Runtime (DeepSeek)\nBrief Intake Interview · Chat Copilot · MCP Client"]
        H_MEM["Persistent Memory & Skills\n(MEMORY.md · USER.md · SKILL.md Politik/Brand/Wijaya)"]
        H_CORE <--> H_MEM
    end

    subgraph BE["3. Backend Domain Engine — Python FastAPI + FastMCP"]
        direction TB
        API["REST API (Next.js) & MCP Tool Server (Hermes)"]

        subgraph HARNESS["Alur Pipeline Deterministik & Verifier Harness"]
            direction TB
            S1["Tahap 1: Ingestion & Klasterisasi\nQueryPlanner · Exa 4 Buckets + Adaptive Deepening\nMedia Registry · Dedup · ClusterScorer + Self-Correction"]
            S2["Tahap 2: Deep Analysis & Playbook\nTier Weighting · IssueAnalyst · PlaybookStrategist\nVerifierAgent (Rule + Critic Loop) · Sintesis Dokumen"]
            PDF["Tahap 3: PDF Generator\nJinja2 + Playwright Chromium\n(Executive Brief & Full Playbook)"]

            S1 -- "Lolos Checkpoint QC" --> S2
            S2 -- "Run Selesai (completed)" --> PDF
        end

        subgraph SVC["Layanan Pendukung Internal"]
            direction TB
            EMB["Local Multilingual Embedding (CPU)"]
            EXA_SVC["ExaService (Budget Guard & Cache)"]
            LLM_SVC["LLM Adapter (Pydantic JSON + Retry)"]
        end

        API --> S1
        S1 --> EMB
        S1 --> EXA_SVC
        S1 --> LLM_SVC
        S2 --> LLM_SVC
        S2 -. "Opsional Authority Check" .-> EXA_SVC
    end

    subgraph DATA["4. Data Lokal & Layanan Eksternal"]
        direction TB
        PG[("PostgreSQL + pgvector\nentities · runs · articles · clusters · analyses\nreports · media_registry · agent_traces")]
        FS["Local Storage (storage/reports PDF)"]
        EXA["Exa API (Live News + Highlights)"]
        DS["DeepSeek API (chat & reasoner)"]
    end

    User --> FE_WS
    User --> FE_CHAT
    FE_WS <--> API
    FE_CHAT <--> H_CORE
    H_CORE <--> API
    HARNESS <--> PG
    PDF --> FS
    EXA_SVC <--> EXA
    LLM_SVC <--> DS
    H_CORE <--> DS

    classDef actor fill:#18181B,stroke:#18181B,color:#FFFFFF,font-weight:bold
    classDef fe fill:#F8FAFC,stroke:#64748B,color:#0F172A
    classDef hermes fill:#F5F3FF,stroke:#7C3AED,color:#3B0764
    classDef pipe fill:#FEF2F2,stroke:#8B1E24,color:#18181B
    classDef svc fill:#F4F4F5,stroke:#71717A,color:#18181B
    classDef ext fill:#EFF6FF,stroke:#3B82F6,color:#1E3A8A
    classDef db fill:#ECFDF5,stroke:#059669,color:#064E3B

    class User actor
    class FE_WS,FE_CHAT fe
    class H_CORE,H_MEM hermes
    class S1,S2,PDF pipe
    class API,EMB,EXA_SVC,LLM_SVC svc
    class EXA,DS ext
    class PG,FS db
```

### 7.2 Flowchart 1 — Conversational Brief Intake & Chat Copilot (Hermes Agent)

```mermaid
flowchart TD
    StartChat(["User Ketik Trigger di Chat Widget\n(misal: 'Monitoring Prabowo minggu ini, fokus ekonomi & MBG')"])

    subgraph INTAKE["Fase Intake & Klarifikasi Brief (Hermes Agent)"]
        direction TB
        ReadMem["Hermes Baca MEMORY.md & SKILL.md\n(Cek preferensi klien/gaya bahasa sebelumnya)"]
        Extract["Petakan Informasi dari Chat Awal:\nEntitas · Domain (Politik/Brand) · Agenda · Periode"]
        CheckComplete{"Semua Field Kunci\nSudah Lengkap?"}
        AskUser["Hermes Bertanya Balik Singkat:\n(Konfirmasi periode pasti, stakeholder/oposisi,\natau opsi Authority Check)"]
        UserReply["User Menjawab di Chat Widget"]
        SyncUI["Tampilkan Draf Entity Brief Terstruktur\ndi Workspace Panel (Kiri) untuk Konfirmasi"]
        Confirm{"User Setuju &\nMulai Run?"}

        ReadMem --> Extract --> CheckComplete
        CheckComplete -- "Belum Lengkap" --> AskUser --> UserReply --> Extract
        CheckComplete -- "Lengkap" --> SyncUI --> Confirm
        Confirm -- "Minta Ubah" --> AskUser
    end

    SaveRun["Hermes Panggil MCP Tool:\nsave_entity_brief() & run_stage1_exa()\n+ Update MEMORY.md bila ada preferensi baru"]

    subgraph COPILOT["Mode Copilot Selama Run Berjalan (QC & Playbook)"]
        direction TB
        ChatCmd["User Beri Perintah di Chat Widget:\n- 'Gabungkan isu 03 & 06' (QC)\n- 'Cari berita BI tambahan di Exa' (Explorasi)\n- 'Perhalus Core Message Isu 02' (Playbook)"]
        McpExec["Hermes Panggil MCP Tool FastAPI\n-> Update PostgreSQL & Log ke agent_traces"]
        RefreshWS["Workspace Panel (Kiri) Otomatis Sinkron Real-Time"]

        ChatCmd --> McpExec --> RefreshWS
    end

    StartChat --> ReadMem
    Confirm -- "Ya (Mulai Analisis)" --> SaveRun
    SaveRun --> ToPipe(["Masuk ke Flowchart 2: Pipeline Tahap 1 -> QC -> Tahap 2 -> PDF"])
    ToPipe -. "Interaksi Chat Selama QC / Playbook" .-> ChatCmd

    classDef terminal fill:#18181B,stroke:#18181B,color:#FFFFFF,font-weight:bold
    classDef hermes fill:#F5F3FF,stroke:#7C3AED,color:#3B0764
    classDef decision fill:#FFFFFF,stroke:#8B1E24,color:#8B1E24,font-weight:bold
    classDef action fill:#ECFDF5,stroke:#059669,color:#064E3B

    class StartChat,ToPipe terminal
    class ReadMem,Extract,AskUser,UserReply,SyncUI,ChatCmd,McpExec,RefreshWS hermes
    class CheckComplete,Confirm decision
    class SaveRun action
```

### 7.3 Flowchart 2 — Alur Kerja End-to-End Pipeline & Verifier Harness (Mode Full Exa)

```mermaid
flowchart TD
    Start(["MULAI"])

    subgraph P0["0. PERSIAPAN RUN"]
        direction TB
        Brief["Entity Brief Terkonfirmasi\n(via Chat Intake Hermes atau Form Workspace)"]
        Setup["Periode Pemantauan (start - end) & Opsi Authority Check\n-> Mulai Pipeline Tahap 1"]
        Brief --> Setup
    end

    subgraph P1["1. TAHAP 1 — LIVE SEARCH, DEEPENING, & KLASTERISASI (deepseek-chat)"]
        direction TB
        QGen["1.1 Multi-Angle Query Generation (deepseek-chat)\nSusun 6-10 query natural ke 4 keranjang:\nDiscovery · Agenda · Kritik/Polemik · Media Asing"]
        Exa1["1.2 Exa Live Search Paralel (category = news)\nFilter tanggal ketat + text bersih & highlights (~60-90 artikel)"]
        Norm1["1.3 Exa Normalizer, Media Registry, & Quality Gate\nPetakan Media Tier & Scope · Buang noise / tandai title_only"]
        Deep["1.4 2nd-Pass Deepening (Jalur Standar · Budget Guard)\ndeepseek-chat pilih 3-5 topik panas -> Exa cari tanggapan otoritas\n& pembanding media (max 3-5 query) -> normalisasi & gabung"]
        Dedup["1.5 Deduplikasi Berlapis & Embedding (pgvector CPU)\nCanonical URL · Fuzzy Title · Embedding lintas bahasa\n(Berita beda framing tetap terpisah dalam 1 klaster isu)"]
        Score["1.6 Narrative Arc Clustering & Multi-Factor Scoring (ClusterScorerAgent)\nPilah Info vs. Isu · Hitung skor gabungan (Tier/Asing, Tensi, Agenda, Dampak)"]
        S1Gate{"1.7 Harness Gate Tahap 1\nKlaster bersih & skor valid?"}
        S1Fix["Auto-Revisi Klaster/Skor\n(max 1 putaran)"]

        QGen --> Exa1 --> Norm1 --> Deep --> Dedup --> Score --> S1Gate
        S1Gate -- "Perlu Koreksi" --> S1Fix
    end

    subgraph P_QC["2. CHECKPOINT QC — HUMAN-IN-THE-LOOP (awaiting_qc)"]
        direction TB
        QC["Review Analis di Web App (lihat score_breakdown):\n1. Edit manual artikel title_only\n2. Pindah Isu <-> Info <-> Buang\n3. Merge 2+ isu serupa\n4. Ubah judul & urutkan Top 8-10 Isu final"]
        Approve{"Approve Top 8-10\n& Lanjut Tahap 2?"}
        QC --> Approve
        Approve -- "Belum (Edit lagi)" --> QC
    end

    subgraph P2["3. TAHAP 2 — DEEP ANALYSIS, VERIFIER LOOP, & PLAYBOOK (deepseek-reasoner)"]
        direction TB
        TierW["2.1 Source & Media Tier Weighting\nPrioritaskan opinion maker (Tier 1 & Media Internasional)"]
        Claim["2.2 Claim Decomposition & Evidence Check (IssueAnalystAgent)\nPecah klaim kita vs pengkritik · Cek bukti sumber & Evidence Gap"]
        CheckAuth{"Ada Evidence Gap\npernyataan otoritas &\nAuthority Check ON?"}
        ExaAuth["2.2b Exa Authority Check (max 1-2 query/isu)\nCari pernyataan resmi otoritas terkait"]
        Analyze["2.3 Bedah Mendalam & Playbook per Isu (PlaybookStrategistAgent)\nFraming · POV (Pro, Kontra, Netral-Teknis) · Dampak · Wijaya · Playbook"]
        Verify{"2.4 Harness Verifier Loop\n(Rule + VerifierAgent Critic)\nSitasi, Evidence Gap, & Konsistensi OK?"}
        Revise["Targeted Revision per Isu\n(max 1-2 putaran -> log ke agent_traces)"]
        Synth["2.5 Sintesis Dokumen & Consistency Check\nResume Eksekutif · Sorotan Media Asing · Matriks Aksi Wijaya"]

        TierW --> Claim --> CheckAuth
        CheckAuth -- "Ya" --> ExaAuth --> Analyze
        CheckAuth -- "Tidak" --> Analyze
        Analyze --> Verify
        Verify -- "Gagal (<= batas revisi)" --> Revise --> Analyze
        Verify -- "Lulus / Warning Flag" --> Synth
    end

    subgraph P3["4. OUTPUT, AUDIT TRACE, & EXPORT PDF (completed)"]
        direction TB
        Dash["Dashboard Playbook & Tab Agent Trace / Audit"]
        Action{"Aksi Pengguna"}
        PdfExec["Export Executive Brief (~10-12 hal)\nJinja2 + Playwright Chromium"]
        PdfFull["Export Full Playbook (~20-24 hal)\nJinja2 + Playwright Chromium"]

        Dash --> Action
        Action -- "Executive Brief" --> PdfExec
        Action -- "Full Playbook" --> PdfFull
    end

    End(["SELESAI"])

    Start --> Brief
    Setup --> QGen
    S1Gate -- "Lulus" --> QC
    S1Fix --> QC
    Approve -- "Ya (Approve)" --> TierW
    Synth --> Dash
    Action -. "Revisi QC & Ulang Tahap 2" .-> QC
    PdfExec --> End
    PdfFull --> End

    classDef terminal fill:#18181B,stroke:#18181B,color:#FFFFFF,font-weight:bold
    classDef stage1 fill:#F8FAFC,stroke:#475569,color:#0F172A
    classDef qc fill:#FEF2F2,stroke:#8B1E24,color:#7F1D1D,font-weight:bold
    classDef stage2 fill:#FFFBEB,stroke:#B45309,color:#78350F
    classDef decision fill:#FFFFFF,stroke:#8B1E24,color:#8B1E24,font-weight:bold
    classDef output fill:#ECFDF5,stroke:#059669,color:#064E3B

    class Start,End terminal
    class Brief,Setup,QGen,Exa1,Norm1,Deep,Dedup,Score,S1Fix stage1
    class QC qc
    class TierW,Claim,ExaAuth,Analyze,Revise,Synth stage2
    class S1Gate,Approve,CheckAuth,Verify,Action decision
    class Dash,PdfExec,PdfFull output
```

### 7.4 Rencana Struktur Folder (Monorepo Ringkas)

```text
closure_project/
├── docker-compose.yml          # PostgreSQL + pgvector lokal
├── .env                        # API keys & DATABASE_URL (di-ignore Git)
├── .gitignore
├── docs/
│   ├── 01-requirements.md
│   ├── 02-system-design.md
│   └── sample-output-v1.pdf
├── storage/
│   └── reports/                # File PDF hasil generate (Executive & Full)
├── hermes/                     # Konfigurasi Hermes Agent Harness & Gateway
│   ├── config.yaml             # Model DeepSeek & koneksi ke FastAPI MCP Server
│   └── skills/                 # SKILL.md (brief-intake, domain-politik, domain-brand, wijaya)
├── backend/                    # Python FastAPI + FastMCP Domain Engine
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── data/               # media_registry.json (seed media Tier 1/2 & Internasional)
│   │   ├── db/                 # Models (SQLAlchemy/Alembic) & session
│   │   ├── api/                # REST Routes (Next.js): entities, runs, qc, reports, traces
│   │   ├── mcp/                # FastMCP Tool Server (untuk Hermes Agent)
│   │   ├── services/           # llm_adapter, exa_service, embedding_service
│   │   ├── harness/            # orchestrator, budget_guard, verifiers (rule + critic), tracer
│   │   ├── pipelines/          # stage1 (query_plan, exa_ingest, dedup, cluster_score), stage2 (analyze, playbook)
│   │   └── pdf/                # Jinja2 templates & Playwright renderer
│   └── pyproject.toml
└── frontend/                   # Next.js (App Router + TypeScript)
    ├── src/
    │   ├── app/                # Halaman: Workspace (Brief, QC, Playbook, Trace) + Chat Widget
    │   ├── components/         # ChatWidget (Hermes), QCTable, PlaybookView, TraceViewer
    │   └── lib/                # API client & TypeScript types
    └── package.json
```

### 7.5 Kontrak API Utama & MCP Tools (High-Level)

| Domain | Endpoint REST / MCP Tool | Fungsi |
| :--- | :--- | :--- |
| **Chat Gateway** | `WS / POST /api/chat` *(bridge ke Hermes Agent)* | Percakapan *Brief Intake*, perintah QC natural, & poles *Playbook* di Chat Widget |
| **Entity Brief** | `GET / POST / PUT /api/entities` · MCP: `save_entity_brief` | Kelola profil klien (*Politik* / *Brand*), agenda prioritas, & ekosistem |
| **Media Registry** | `GET / POST /api/media-registry` | Lihat atau tambah daftar domain media beserta `Media Tier` & `Scope` |
| **Analysis Run** | `POST /api/runs` · MCP: `run_stage1_exa` | Buat *run* baru (`entity_id`, `period_start`, `period_end`, opsi *authority check*) & mulai Tahap 1 |
| **Progress** | `GET /api/runs/{run_id}` & `/status` | Pantau status, `progress_pct`, `current_step`, query Exa yang berjalan, & statistik *run* |
| **Checkpoint QC** | `GET /api/runs/{run_id}/qc` · MCP: `search_exa_extra` | Ambil kandidat **Isu** (`score_breakdown`), **Info**, `title_only`, atau picu pencarian Exa tambahan |
| **Aksi QC** | `PATCH .../articles/{id}`, `PATCH .../clusters/{id}`, `POST .../clusters/merge` · MCP: `qc_action` | Edit `title_only`, pindah kategori, *merge* isu, ubah judul & urutan Top 8–10 (dari UI atau Chat) |
| **Tahap 2** | `POST /api/runs/{run_id}/stage2` · MCP: `run_stage2_analysis` | Jalankan (atau ulang) Deep Analysis, Verifier Loop, Taktik Wijaya, & Playbook untuk Top 8–10 Isu |
| **Laporan & Poles** | `GET /api/runs/{run_id}/report` · MCP: `revise_playbook` | Ambil hasil Dashboard Playbook atau revisi bagian tertentu lewat Chat Copilot |
| **Agent Trace** | `GET /api/runs/{run_id}/traces` | Ambil log *Agent Harness* (query Exa, token, hasil Verifier, revisi) untuk tab **Agent Trace / Audit** |
| **Export PDF** | `POST /api/runs/{run_id}/export-pdf?variant=executive\|full` · MCP: `export_pdf` | Generate & unduh PDF (*Executive Brief* atau *Full Strategic Playbook*) |
