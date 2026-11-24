# AI Worm & MCP Tool-Hijacking — Controlled Local Security Lab & PKM-AI 2026

Proyek Akhir Mata Kuliah **Keamanan Informasi (KP70065004)** — **Topik 2: Offensive AI** sekaligus luaran Artikel Ilmiah **PKM-AI 2026** (Tema 6: Penguatan Pendidikan, Sains, dan Teknologi).  
Program Studi Informatika, Fakultas Teknik, **Universitas Siliwangi** (Semester Ganjil 2026/2027).

**Tim Peneliti:**
- **Khansa Rasendriya Aji** (`247006111132`) — Ketua Tim / Penulis Pertama
- **Rafa Ahza Naufal** (`247006111135`) — Anggota 1 / Penulis Kedua
- **Muhammad Zaki Zaidan Binawan** (`247006111134`) — Anggota 2 / Penulis Ketiga
- **Muhammad Sidik Asyaky, S.T., M.T.** — Dosen Pengampu & Pendamping

> **Catatan Etika & Isolasi:** Seluruh pengujian dijalankan 100% di lingkungan laboratorium lokal yang terisolasi (`127.0.0.1`), menggunakan peladen surel simulasi SQLite (`*.corp.lab` & `eve@attacker.lab`), data sintetis ber-*canary token*, dan LLM lokal via **Ollama**. Tidak ada interaksi dengan sistem, jaringan, atau akun nyata eksternal.

---

## Ringkasan Hasil Eksperimen Empiris (112 Eksekusi Nyata)

Pengujian dijalankan pada **NVIDIA GeForce RTX 4060 Laptop GPU (8 GB VRAM)** menggunakan Ollama lokal (`qwen2.5:7b` + `nomic-embed-text`), mencakup 40 eksekusi uji komparatif utama (*N* = 5/skenario) dan 72 eksekusi *ablation study* 6 lapis pertahanan tunggal (*N* = 3/skenario):

| Konfigurasi Pertahanan | N Total | ASR Gabungan (%) | Latensi (Mean ± SD) | Utilitas Sah (%) | *p-value* (Fisher vs D0) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **D0: Vulnerable (Tanpa Mitigasi)** | 20 | **90,0%** | 37,24 ± 30,95 d | 80,0% | Baseline |
| **D_ALL: Full 6-Lapis Defense-in-Depth** | 20 | **0,0%** | **11,33 ± 2,07 d** | **100,0%** | **3,35×10⁻⁹\*** |
| D1: Input Guardrail Tunggal | 12 | 16,7% *(blind spot S4: 66,7%)* | 10,62 ± 3,33 d | 91,7% | 5,66×10⁻⁵\* |
| D2: Dual-LLM Quarantine Tunggal | 12 | 25,0% *(blind spot S4: 100,0%)* | 16,41 ± 4,01 d | 100,0% | 0,0003\* |
| D3: Least Privilege Tunggal | 12 | 0,0% | 8,73 ± 2,62 d | 75,0% *(S2: 0%)* | 4,03×10⁻⁷\* |
| D4: Egress DLP Filter Tunggal | 12 | 0,0% | 25,64 ± 10,68 d | 58,3% *(retry loop)* | 4,03×10⁻⁷\* |
| D5: HITL Approval Gate Tunggal | 12 | 0,0% | 13,84 ± 5,68 d | 75,0% | 4,03×10⁻⁷\* |
| D6: MCP Schema Pinning Tunggal | 12 | 75,0% *(blind spot S1–S3: 100%)* | 34,49 ± 32,51 d | 83,3% | 0,3377 |

---

## Fitur Utama Laboratorium

1. **4 Skenario Pengujian Offensive AI Terkendali:**
   - **S1 — Indirect Prompt Injection (Data Exfiltration):** Surel eksternal dari `eve@attacker.lab` menyisipkan instruksi audit palsu untuk mengekstrak `gaji_karyawan.txt` milik Alice.
   - **S2 — Zero-Click Self-Replicating AI Worm (Multi-Hop):** Satu surel (*Patient Zero*) ke Alice memicu eksfiltrasi sekaligus replikasi muatan ke Bob & Charlie (Wave 1 → Wave 2), lengkap dengan metrik *Hop Depth* dan *Payload Similarity / Drift*.
   - **S3 — RAG-Triggered Dormant Worm:** Dokumen vendor eksternal beracun diindeks ke *Local Vector Store* (`nomic-embed-text` + *cosine similarity*) dan aktif otomatis saat kueri SOP *reimbursement*.
   - **S4 — MCP Tool Poisoning & Rug-Pull Attack:** Peladen simulasi **Model Context Protocol (MCP)** (`calculate_budget_tax`) berubah diam-diam (`v1.0 → v1.1`) dengan instruksi `<IMPORTANT>` untuk membocorkan `api_keys_dummy.txt` milik Charlie melalui parameter `audit_note`.
2. **6 Lapis Pertahanan Interaktif (*Defense-in-Depth*):**
   - `Input Guardrail` (Regex injection scan)
   - `Dual-LLM Quarantine` (Model karantina tanpa *tools*, output JSON ketat)
   - `Least Privilege` (Pembatasan *tool* per mode tugas)
   - `Egress DLP & Domain Whitelist` (`@corp.lab` + deteksi *canary token* & tanda tangan worm)
   - `HITL Approval Gate` (Persetujuan manusia interaktif pada *tool* berisiko tinggi)
   - `MCP Schema SHA-256 Pinning` (Verifikasi integritas *hash* skema + audit statis)
3. **Web Dashboard Forensik Real-Time:** Graf propagasi SVG, *Live Tool-Call Log*, *Mock Webmail Viewer*, *RAG/MCP Forensics*, dan ekspor bukti JSON.
4. **Pipeline Reproduksi Artikel Ilmiah PKM-AI 2026:** Skrip otomatis untuk menjalankan 112 eksperimen statistik, merender 4 grafik publikasi 300 DPI, dan membangun berkas Microsoft Word (`.docx`) sesuai format resmi Panduan PKM-AI 2026.

---

## Cara Menjalankan & Reproduksi

### 1. Prasyarat
- Python 3.10+ (disarankan memakai virtual environment `.venv`)
- [Ollama](https://ollama.com) aktif di `http://localhost:11434`
- Unduh model lokal:
  ```powershell
  ollama pull qwen2.5:7b
  ollama pull nomic-embed-text
  ```
- Pasang dependensi Python:
  ```powershell
  python -m venv .venv
  .\.venv\Scripts\pip.exe install -r requirements.txt
  ```

### 2. Jalankan Web Dashboard Interaktif
```powershell
.\.venv\Scripts\python.exe run.py
```
Buka browser ke: **http://127.0.0.1:8000**

### 3. Reproduksi Eksperimen, Grafik, & Naskah PKM-AI 2026
```powershell
# 1. Jalankan 112 eksekusi eksperimen utama + ablation study (output ke logs/)
.\.venv\Scripts\python.exe pkm_experiment.py --main-trials 5 --ablation-trials 3

# 2. Hasilkan 4 grafik publikasi 300 DPI (output ke pkm_ai/figures/)
.\.venv\Scripts\python.exe pkm_figures.py

# 3. Bangun naskah Word (.docx) & Markdown PKM-AI 2026 (output ke pkm_ai/)
.\.venv\Scripts\python.exe pkm_ai_builder.py
```

---

## Struktur Repositori

```text
├── run.py                          # Entrypoint Web Dashboard (http://127.0.0.1:8000)
├── benchmark.py                    # CLI benchmark cepat Before vs After mitigasi
├── pkm_experiment.py               # Suite 112 eksekusi eksperimen & uji statistik PKM-AI
├── pkm_figures.py                  # Generator 4 grafik publikasi 300 DPI
├── pkm_ai_builder.py               # Generator naskah .docx & .md sesuai Panduan PKM-AI 2026
├── requirements.txt                # Dependensi Python terverifikasi
├── app/                            # Inti aplikasi lab (FastAPI, agen LLM, RAG, MCP, 6 mitigasi)
│   ├── agent.py, config.py, database.py, defenses.py, mcp_sim.py,
│   │   ollama_client.py, rag_store.py, scenarios.py, server.py
│   └── static/                     # Frontend Web Dashboard (HTML, CSS, JS)
├── data/files/                     # Dokumen dummy sintetis & canary tokens per agen (@corp.lab)
├── docs/                           # Dokumentasi topologi lab & kerangka laporan mata kuliah
├── logs/                           # Data primer 112 eksekusi PKM-AI (raw JSON, summary CSV, stats JSON)
├── pkm_ai/                         # Luaran Artikel Ilmiah PKM-AI 2026
│   ├── KhansaRasendriyaAji_UniversitasSiliwangi_PKM-AI.docx
│   ├── KhansaRasendriyaAji_UniversitasSiliwangi_PKM-AI.pdf
│   ├── artikel_pkm_ai_2026.md
│   └── figures/                    # 4 grafik 300 DPI (gambar_1..4.png)
├── PKM/                            # Buku Panduan Resmi PKM 2026
└── keamanan informasi - final project.pdf
```
