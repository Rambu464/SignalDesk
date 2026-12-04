# Statement of Intent — Narrative Intelligence & Strategic Comms Playbook Generator (v1)

> **Status:** Confirmed (Hasil `interview-me` & `idea-refine`)

## 1. Statement of Intent

- **Outcome:** Web app *Strategic Comms & Narrative Playbook Generator* (Workspace + Chat Widget berbasis Hermes Agent) yang menjalankan *Full Exa Live Search*, Checkpoint QC, bedah Top 8–10 isu (Taktik Wijaya + Playbook), dan export 2 varian PDF (*Executive Brief* & *Full Playbook*).
- **User:** Tim internal untuk demo v1 (mencakup sudut pandang Pimpinan, Analis/Strategis, dan Tim Konten/Jubir).
- **Why now:** Menyiapkan demo fungsional ke tim dalam waktu dekat untuk membuktikan alur *end-to-end* yang tajam — termasuk pengalaman interaktif Hermes Agent + MCP.
- **Success:**
  1. 1 studi kasus *end-to-end* di **Mode Politik** selesai dalam durasi wajar (~3–8 menit).
  2. Menghasilkan Top 8–10 isu bersitasi akurat (tanpa halusinasi, dengan penanda `Evidence Gap` eksplisit).
  3. Menghasilkan PDF editorial rapi setara `docs/sample-output-v1.pdf`.
  4. **Isolasi ketat terverifikasi:** konteks chat Hermes maupun data analisis antar project / entity / run tidak pernah bercampur atau bocor lintas entitas.
- **Constraint:** Berjalan *local-first* di Windows (Docker Compose PostgreSQL + `pgvector`, FastAPI + FastMCP, Next.js, Hermes Agent) menggunakan DeepSeek & Exa API ber-*budget guard*; *single workspace* tanpa login/RBAC.
- **Out of Scope (Deferred ke v2):**
  - *Persistent Memory* Hermes lintas sesi (`MEMORY.md` / `USER.md`) — ditunda untuk mencegah kebocoran konteks lintas entitas dan menjaga fokus v1.
  - Auto-publisher / bot buzzer.
  - Upload rawdata Excel/CSV.
  - Draf konten jadi siap *copy-paste* (thread, skrip video, rilis pers penuh).
  - Aksi Split klaster pada Checkpoint QC.
  - Export PPTX / DOCX.
  - Autentikasi / RBAC berlapis.
  - Pengujian penuh Mode Brand pada demo pertama (Mode Brand tetap didukung di skema & prompt template, namun bukan syarat wajib demo v1).

## 2. Key Assumptions to Validate

Asumsi berisiko tinggi yang wajib divalidasi lebih awal sebelum atau saat awal implementasi:

- [x] **Kualitas Exa Live Search untuk Media Indonesia:** Tervalidasi via spike (5/5 Tier 1 RI `CLEAN` 3.800–11.000 chars; 5/5 Media Internasional `CLEAN` 740–10.450 chars; latensi ~2,3–3,2 detik/query). Temuan untuk `SPEC-stage1`: perlu *subdomain-to-root lookup* (`nasional.kompas.com` → `kompas.com`), *lightweight boilerplate cleaner*, dan ambang `title_only` < 250 chars agar ringkasan Bloomberg/Reuters/Nikkei tetap `clean`.
- [ ] **Stabilitas Hermes Agent + FastMCP di Lokal Windows:** Hermes Agent dapat berjalan stabil di Windows lokal, terhubung ke DeepSeek & FastAPI FastMCP, serta mendukung *session isolation* per `entity_id` / `run_id` — *validasi via spike integrasi sebelum membangun UI Chat penuh*.
- [ ] **Latensi & Kepatuhan JSON `deepseek-reasoner`:** Tahap 2 + Verifier loop untuk 8–10 isu dapat selesai dalam target ~3–8 menit (dengan konkurensi terbatas atau opsi switch ke `deepseek-chat` via `.env`) tanpa kegagalan validasi Pydantic JSON berulang.

## 3. Referensi Dokumen Sebelumnya

- Ide awal: `docs/ide.txt`
- Requirements baseline: `docs/01-requirements.md`
- System design baseline: `docs/02-system-design.md` *(Catatan perubahan dari intent ini: Persistent Memory `MEMORY.md`/`USER.md` di-defer ke v2 dan diganti dengan aturan isolasi ketat per project/entity/run).*
- Benchmark visual PDF: `docs/sample-output-v1.pdf`
