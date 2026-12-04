# Project Requirements — Narrative Intelligence & Strategic Comms Playbook Generator (v1)

> **Status:** Baseline v1 Disepakati (Poin 1–5 selesai dibahas)

---

## 1. Visi, Peran, & Batas Sistem (v1) — ✅ Disepakati

### 1.1 Posisi Produk
Sistem diposisikan sebagai **Strategic Comms & Narrative Playbook Generator**: alat bantu analisis narasi dan penyusun rekomendasi strategi komunikasi berbasis substansi konten (bukan sekadar volume berita) untuk mendukung tim komunikasi/strategis suatu pihak.

### 1.2 Peran Utama Sistem (In Scope)
Sistem mencakup 3 lapisan fungsi utama:

1. **Lapisan Intelligence (Memahami Medan)**
   - Memilah **Info vs. Isu**: menyaring berita rutin dan mengangkat hanya isu strategis yang memiliki tensi serta dampak reputasional/elektoral.
   - Membedah **substansi & framing** isi berita (bukan hanya menghitung jumlah berita).
   - Memetakan **POV tiap pihak** (pihak yang dibela, pengkritik/lawan, otoritas/regulator, hingga sorotan media internasional) serta poin **pro & kontra**.
2. **Lapisan Strategi (Menentukan Sikap)**
   - Merekomendasikan langkah komunikasi strategis untuk membela atau memposisikan pihak terkait.
   - Mengidentifikasi **risiko komunikasi & celah narasi/pembuktian** dari data yang tersedia.
3. **Lapisan Playbook & Rekomendasi Konten (Amunisi Eksekusi)**
   - **Core Message & Talking Points** untuk juru bicara/pejabat.
   - **Counter-Narrative & Data Checklist**: pemetaan kritik lawan, argumen balasan berbasis fakta, serta daftar data/klarifikasi yang perlu disiapkan.
   - **Content Angles per Kanal**: arahan sudut pandang konten (misal untuk media arus utama vs media sosial).
   - **Do's & Don'ts**: rambu-rambu komunikasi yang harus dihindari agar tidak menjadi bumerang.

### 1.3 Batas Sistem (Out of Scope v1)
- **Bukan Auto-Publisher / Bot Buzzer:** Tidak ada otomasi *posting* massal maupun pengelolaan akun otomatis. Eksekusi tetap *human-in-the-loop*.
- **Tidak Mengarang Fakta (*Evidence-Grounded*):** Narasi dan pembelaan bertumpu pada data, fakta, dan *framing* yang sahih. Jika data pendukung belum tersedia, sistem menandainya sebagai *data gap* yang perlu disiapkan/diklarifikasi.
- **Decision Support:** Output berupa rekomendasi dan *playbook*; keputusan final tetap berada di tim manusia/pimpinan.
- **Belum Termasuk Draf Konten Jadi (Copy-Paste Ready):** Di v1, output konten berhenti pada *strategi, talking points, dan content angles* — tidak menghasilkan draf penuh seperti *thread* media sosial, skrip video, atau rilis pers lengkap.
- **Fokus Live Data (Tanpa Upload Rawdata Excel/CSV di v1):** Di v1, sumber data sepenuhnya berbasis **Exa Live Search** untuk menangkap berita *real-time* nasional & internasional dengan struktur fleksibel. Dukungan upload file rawdata media monitoring (Excel/CSV) berada di luar cakupan v1 dan dapat ditambahkan pada iterasi berikutnya bila diperlukan.

### 1.4 Target Pengguna
- **Pimpinan / Decision Maker:** membutuhkan *Executive Summary*, Top Isu, dampak elektoral, dan matriks aksi cepat.
- **Tim Strategis / Analis:** membutuhkan bedah pro-kontra, perbandingan *framing* antar media, dan POV tiap pihak.
- **Tim Konten / Jubir / Media Relations:** membutuhkan *talking points*, *content angles*, dan *Do's & Don'ts*.

---

## 2. Target Entitas & Cakupan Klien — ✅ Disepakati

### 2.1 Arsitektur Multi-Klien (Configurable Entity Brief)
Sistem dirancang **generik/multi-klien** (tidak di-*hardcode* ke satu tokoh atau instansi). Setiap analisis dijalankan berdasarkan konfigurasi **Entity Brief** yang mencakup:
- **Identitas Pihak:** nama tokoh/institusi/brand yang dibela beserta peran/posisinya.
- **Tipe Domain:** `Politik / Pemerintahan` atau `Brand / Korporasi`.
- **Agenda / Prioritas Utama:** program unggulan, produk utama, atau nilai yang sedang dijaga.
- **Konteks Ekosistem (Opsional):** peta stakeholder relevan (koalisi, oposisi/kompetitor, regulator, target kontestasi/pasar).

### 2.2 Cakupan Domain (Kedua Mode Aktif di v1)
Kedua mode domain aktif sejak v1 dengan mesin inti yang sama, dibedakan melalui **Domain Profile** (lensa dampak & peta POV):

- **Mode Politik / Pemerintahan:**
  - *Lensa Dampak:* Relevansi elektoral & legitimasi politik (dukungan pemilih, stabilitas koalisi/parlemen, persepsi kinerja kebijakan).
  - *Peta POV:* Tokoh/Pemerintah, Oposisi/Pengkritik, Koalisi/Parlemen, Lembaga/Otoritas, Publik/Pemilih, Media Asing.
- **Mode Brand / Korporasi:**
  - *Lensa Dampak:* Relevansi bisnis & reputasi (kepercayaan konsumen, risiko krisis/boikot, sentimen investor/regulator, *brand equity*).
  - *Peta POV:* Perusahaan/Brand, Konsumen/Netizen, Kompetitor, Regulator/Pemerintah, Mitra/Investor, Media Bisnis/Internasional.

---

## 3. Sumber Data & Pipeline Ingestion — ✅ Disepakati

### 3.1 Pendekatan Full Exa Live Search (On-Demand)
Sistem menggunakan **pipeline Full Exa Live Search** yang dijalankan secara **On-Demand** berdasarkan **Entity Brief** dan **periode pemantauan** yang ditentukan user:
- **Multi-Angle Live Search (4 Keranjang Utama + 2nd-Pass Deepening):** Sistem secara otomatis menyusun query pencarian *semantic/neural* lintas sudut pandang — mencakup berita utama nasional (Tier 1 & open web), pantauan agenda prioritas *Entity Brief*, radar kritik/polemik/oposisi, liputan media internasional berbahasa Inggris, serta putaran pendalaman (*2nd-pass deepening*) untuk isu paling panas agar perbandingan *framing* lintas media lebih kaya.
- **Metadata Fleksibel & Media Registry:** Setiap artikel yang ditemukan dilengkapi teks bersih, `highlights` (cuplikan relevan), `query_bucket` (asal keranjang pencarian), serta pemetaan `Media Name`, `Media Tier`, dan `Scope` (Nasional vs. Internasional) melalui *Media Registry* internal berbasis domain.

### 3.2 Normalisasi, Data Cleaning, & Content Quality Gate
- **Content Quality Gate (Anti-Noise / Anti-Block):**
  - Mendeteksi otomatis hasil dengan konten kosong, terlalu pendek, tidak relevan dengan entitas, atau berisi halaman blokir/error (misal *Cloudflare*, *403 Forbidden*, *boilerplate*).
  - Jika konten gagal diambil bersih, teks sampah dibuang dan baris ditandai `title_only` (atau disaring bila benar-benar *noise*) agar tidak merusak analisis.
- **Deduplikasi Lintas Keranjang & Sindikasi:** Mengelompokkan berita kembar/sindikasi yang muncul dari beberapa keranjang query atau lintas portal sindikasi agar analisis berfokus pada substansi narasi (sambil tetap menyimpan daftar media, tier, dan jumlah sindikasi sebagai bobot jangkauan).

---

## 4. Bentuk Output & Alur Kerja Utama — ✅ Disepakati

### 4.1 Bentuk Aplikasi & Format Export (v1)
- **Web App — Workspace Interaktif + Chat Widget:**
  - *Workspace Panel:* Digunakan untuk meninjau & mengonfirmasi *Entity Brief*, memantau *progress bar*, melakukan *Quality Control* (QC), menelusuri *Dashboard Playbook*, serta melihat transparansi proses di tab **Agent Trace / Audit**.
  - *Chat Widget (Conversational Copilot):* Memungkinkan pengguna memulai *Entity Brief* dari percakapan santai (*Brief Intake* — sistem memetakan chat awal lalu bertanya balik untuk melengkapi detail), memberi perintah QC atau pencarian Exa tambahan lewat bahasa natural, serta tanya-jawab/poles *Playbook* sebelum export.
- **Export Laporan:** Fokus ke **Export PDF** terlebih dahulu di v1 (2 varian: *Executive Brief* & *Full Strategic Playbook* dengan tata letak editorial minimalis). Format lain (seperti PPTX/DOCX) berada di luar cakupan v1.

### 4.2 Alur Kerja 2-Tahap dengan Brief Intake & Human-in-the-Loop QC
Eksekusi berjalan terstruktur agar analis memiliki kontrol penuh untuk QC dan koreksi data sebelum laporan final dibentuk:
- **Pra-Tahap 1 — Conversational Brief Intake (atau Form Workspace):**
  User dapat memicu analisis lewat chat awal di *Chat Widget*; agen memetakan informasi kunci (*Entitas, Domain, Agenda, Periode*), bertanya balik untuk melengkapi detail yang kurang, dan menampilkan draf *Entity Brief* di Workspace untuk dikonfirmasi sebelum memulai Tahap 1.
- **Tahap 1 — Live Search Ingestion, Cleaning, & Kandidat Isu:**
  Sistem menjalankan *Full Exa Live Search* (4 keranjang + *2nd-pass deepening*), normalisasi *Media Registry*, *Content Quality Gate*, deduplikasi, *Narrative Arc Clustering*, pemilahan **Info vs. Isu**, *Multi-Factor Issue Scoring*, serta pengecekan koreksi mandiri (*self-correction*) untuk menyusun kandidat isu strategis.
- **Checkpoint QC (Human-in-the-Loop — via UI atau Chat Widget):**
  User/analis dapat melakukan pengecekan & koreksi data, antara lain:
  - Memeriksa/memperbaiki data berita yang bermasalah (`title_only` atau salah klasifikasi).
  - Memindahkan item antara **Info ↔ Isu**, membuang isu yang tidak relevan, menggabungkan isu serupa, atau mengatur urutan prioritas **Top 8–10 Isu** final.
- **Tahap 2 — Deep Analysis, Self-Verification, Playbook, & Report Generation:**
  Berdasarkan data & daftar isu yang sudah lolos QC, sistem menghasilkan bedah mendalam (*framing*, multi-POV, klaim & *Evidence Gap*, penilaian dampak), strategi aksi, dan *playbook* yang telah melewati verifikasi mandiri (*sitasi, Evidence Gap, & konsistensi strategi*), siap ditelusuri di Dashboard dan diekspor ke PDF.

### 4.3 Struktur Utama Output (Dashboard & PDF)
1. **Resume Eksekutif:** Ringkasan situasi utama, periode pemantauan, dan ringkasan cakupan sumber data.
2. **Pemilahan Info vs. Isu:** Klasifikasi transparan antara berita rutin (*Info*) dan isu strategis (*Isu*).
3. **Bedah Top 8–10 Isu Strategis**, per isu memuat:
   - Sumber liputan & perbandingan *framing* antar media
   - Peta Stakeholder/POV tiap pihak (`Pro`, `Kontra`, & `Netral-Teknis`)
   - Penilaian Dampak (*Relevansi Elektoral* untuk Politik / *Relevansi Bisnis & Reputasi* untuk Brand)
   - Rekomendasi Strategi Aksi + **Playbook** (*Core Message / Talking Points*, *Counter-Narrative & Data Checklist*, *Content Angles*, *Do's & Don'ts*)
4. **Sorotan Media Internasional / Eksternal:** Muncul otomatis apabila terdeteksi liputan media asing/eksternal yang signifikan.
5. **Matriks Rencana Aksi:** Ringkasan pemetaan seluruh isu ke kategori taktik strategis.

---

## 5. Kerangka Strategi & Analisis — ✅ Disepakati

### 5.1 Kerangka Taktik Komunikasi (Adaptasi Metafora Wijaya)
Setiap isu strategis dipetakan ke 1–2 taktik komunikasi berbasis fakta (mengacu pada implementasi di contoh PDF, bersifat konfigurabel bila ke depan perlu penyesuaian):
- **Balancing:** Menyelaraskan pesan dengan otoritas/pihak kredibel terkait & menjelaskan dampak nyata bagi publik/konsumen.
- **Shifting:** Menggeser sorotan dari polemik defensif menuju substansi kekuatan, solusi, atau perlindungan publik/konsumen.
- **Blanketing (Counter):** Menutup ruang keraguan dengan mengamplifikasi putusan resmi, data capaian, transparansi pemeriksaan, dan fakta terverifikasi.
- **Dividing:** Memutus konsolidasi resistensi / memisahkan persoalan oknum atau friksi internal agar tidak menyeret institusi utama atau memecah dukungan.
- **Deception (Issue Separation / Fact-Checking):** Membongkar dan memisahkan indikasi motif/sabotase dari kegagalan teknis berdasarkan temuan pemeriksaan yang terkonfirmasi (*evidence-based*, tidak memproduksi informasi palsu).

### 5.2 Kriteria Pemilahan Info vs. Isu
- **Info:** Berita rutin, seremonial, atau publikasi standar tanpa tensi/polemik yang tidak membawa risiko maupun peluang signifikan terhadap elektoral/reputasi.
- **Isu:** Pemberitaan yang memenuhi satu atau lebih kriteria: mengandung tensi/polemik/pro-kontra, berpotensi memicu risiko atribusi negatif, menyangkut agenda/program prioritas, disorot media Tier 1 / media internasional, atau berdampak pada elektoral (Politik) / bisnis & reputasi (Brand).

### 5.3 Skala Penilaian Dampak
Setiap isu dinilai relevansinya (*Relevansi Elektoral* pada Mode Politik; *Relevansi Bisnis & Reputasi* pada Mode Brand) dengan 3 kategori disertai penjelasan singkat:
- **Langsung**
- **Tidak Langsung**
- **Bersyarat** *(berdampak apabila kondisi tertentu terjadi atau berlanjut)*

### 5.4 Mekanisme Penguatan Kualitas & Kredibilitas Analisis
Untuk memastikan hasil analisis lebih *robust*, tajam, dan kredibel (bukan sekadar ringkasan berita), alur 2-tahap dilengkapi 5 mekanisme berikut:
1. **Narrative Arc Clustering *(Tahap 1)*:** Pengelompokan berita berbasis alur cerita (*narrative arc*, bukan sekadar kemiripan kata kunci) agar berita rutin/seremonial tidak tercampur dengan berita polemik atau proses hukum, sementara sudut pandang pro dan kontra atas peristiwa yang sama tetap berada dalam satu klaster isu agar perbandingan *framing* tetap utuh.
2. **Multi-Factor Issue Scoring *(Tahap 1)*:** Prioritisasi kandidat isu menggunakan skor gabungan — bobot *Media Tier* & liputan media internasional, tingkat tensi/polarisasi pro-kontra, keterkaitan dengan agenda prioritas *Entity Brief*, serta estimasi dampak elektoral/reputasi (bukan sekadar jumlah berita).
3. **Claim Decomposition & Evidence Check *(Tahap 2)*:** Setiap isu final dipecah menjadi klaim-klaim inti (pihak kita vs pengkritik), dicek silang terhadap sumber berita (dan opsional pencarian terarah via Exa untuk pernyataan otoritas terkait), serta memetakan **Evidence Gap** yang otomatis menjadi *Data Checklist* pada *Playbook*.
4. **Source & Media Tier Weighting *(Tahap 2)*:** Memanfaatkan metadata `Media Tier`, `Scope`, klasifikasi media internasional, serta status verifikasi media *(dari Media Registry internal)* untuk menyorot perbedaan *framing* dari media paling berpengaruh (*opinion maker*), bukan portal sindikasi.
5. **Lightweight Stakeholder / POV Mapping *(Tahap 2)*:** Mengekstrak kelompok aktor yang bersuara di dalam pemberitaan (pihak terkait, otoritas/regulator, pakar/ekonom, oposisi/pengkritik, publik/konsumen, media asing) beserta posisinya (*pro / kontra / netral-teknis*).
