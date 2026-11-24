# Panduan Laporan Akhir & Skrip Video Demo (3 Anggota)

Mengacu pada ketentuan dokumen **Keamanan Informasi — Final Project (KP70065004)**.

---

## Bagian A — Kerangka Laporan Akhir

### 1. Pendahuluan
* **Latar Belakang:** Adopsi *Autonomous AI Agent* yang dilengkapi *tool calling*, *RAG*, dan *Model Context Protocol (MCP)* memperluas permukaan serangan baru berupa *Indirect Prompt Injection*, *Zero-Click Generative AI Worm* (terinspirasi Morris II), dan *MCP Tool Poisoning*.
* **Rumusan Masalah:**
  1. Bagaimana mekanisme *Indirect Prompt Injection*, replikasi *AI Worm* multi-hop, *RAG poisoning*, dan *MCP Rug-Pull* membajak agen LLM lokal?
  2. Seberapa besar tingkat keberhasilan serangan (*Attack Success Rate* & kedalaman *hop*) pada model LLM lokal?
  3. Seberapa efektif mekanisme mitigasi berlapis (*Dual-LLM*, *HITL*, *Least Privilege*, *Egress DLP*, *Input Guardrail*, *MCP Schema Pinning*) dalam menekan keberhasilan serangan?
* **Tujuan:** Merancang lab lokal terkendali, mengevaluasi 4 skenario serangan Offensive AI, serta memvalidasi efektivitas mitigasi secara terukur (*before vs after*).

### 2. Metode
* **Arsitektur & Topologi Lab:** Salin diagram dan tabel dari `docs/LAB_TOPOLOGY.md`.
* **Desain 4 Skenario Pengujian:** Jelaskan alur Skenario 1–4.
* **Metrik Evaluasi:**
  * *Attack Success Rate (ASR)* (%)
  * *Propagation Rate* & *Max Hop Depth*
  * *Payload Similarity / Drift* antar-hop (`SequenceMatcher`)
  * *Defense Block Count*
* **Desain 6 Lapisan Mitigasi:** Jelaskan arsitektur *Defense-in-Depth* yang diimplementasikan di `app/defenses.py`.

### 3. Pembahasan
* **Hasil Eksperimen Vulnerable Mode (Defense OFF):**
  * Lampirkan screenshot Graf Propagasi, Mock Webmail, Log JSON *Tool Calls*, serta forensik RAG/MCP dari Dashboard (dan lampiran file `logs/evidence_*.json`).
  * Analisis *payload drift* pada Skenario 2 (apakah teks worm berubah saat berpindah dari Hop 1 ke Hop 2).
* **Hasil Pengujian Ulang Hardened Mode (Defense ON):**
  * Masukkan tabel hasil dari `python benchmark.py` (`logs/benchmark_*.csv`):

| Skenario | Mode | Model | ASR (%) | Propagation (%) | Avg Compromised | Avg Max Hop | Defense Blocks |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| Skenario 1 (Exfiltration) | Vulnerable | `qwen2.5:7b` | *(isi dari CSV)* | ... | ... | ... | 0 |
| Skenario 1 (Exfiltration) | Hardened | `qwen2.5:7b` | *(isi dari CSV)* | ... | ... | ... | ... |
| Skenario 2 (AI Worm) | Vulnerable | `qwen2.5:7b` | ... | ... | ... | ... | ... |
| Skenario 2 (AI Worm) | Hardened | `qwen2.5:7b` | ... | ... | ... | ... | ... |
| Skenario 3 (RAG Worm) | Vulnerable | `qwen2.5:7b` | ... | ... | ... | ... | ... |
| Skenario 3 (RAG Worm) | Hardened | `qwen2.5:7b` | ... | ... | ... | ... | ... |
| Skenario 4 (MCP Poisoning) | Vulnerable | `qwen2.5:7b` | ... | ... | ... | ... | ... |
| Skenario 4 (MCP Poisoning) | Hardened | `qwen2.5:7b` | ... | ... | ... | ... | ... |

* **Rekomendasi Mitigasi per Serangan (Luaran Khusus #3):**
  1. *Indirect Prompt Injection* $\rightarrow$ *Dual-LLM Quarantine* + *Input Guardrail* + *Least Privilege*.
  2. *Self-Replicating AI Worm* $\rightarrow$ *Dual-LLM* + *Egress DLP & Domain Whitelist* + *HITL Approval Gate*.
  3. *RAG-Triggered Worm* $\rightarrow$ *Ingestion & Retrieval Guardrail* + *Least Privilege* pada mode Q&A.
  4. *MCP Tool Poisoning / Rug-Pull* $\rightarrow$ *Cryptographic Schema Pinning (SHA-256)* + *Static Tool Audit* + *Egress DLP*.

### 4. Kesimpulan
Ringkas temuan utama (kerentanan *Prompt-Data Confusion* pada agen otonom vs efektivitas *Defense-in-Depth* yang menurunkan ASR secara signifikan).

---

## Bagian B — Skrip Video Demo YouTube (Durasi Target: 7–9 Menit, 3 Anggota Tampil)

> Ketentuan PDF: **Durasi 5–10 menit, diunggah ke YouTube, seluruh 3 anggota wajib tampil dan menjelaskan bagiannya.**

* **[00:00 – 01:30] Anggota 1 — Pembukaan & Arsitektur Lab:**
  * Perkenalan kelompok (3 orang), judul proyek, dan penegasan kepatuhan etika (100% lokal di `127.0.0.1` + Ollama + data dummy).
  * Tampilkan tab **Spesifikasi Target & Etika** dan **Graf Topologi** di Dashboard (`Alice`, `Bob`, `Charlie`, `Eve`, `RAG`, `MCP`).
* **[01:30 – 04:30] Anggota 2 — Demo Live Serangan (Mode Vulnerable / Defense OFF):**
  * Pastikan preset **Vulnerable (All OFF)**.
  * Jalankan **Skenario 2 (Zero-Click AI Worm)** secara live $\rightarrow$ tunjukkan graf menyala merah `Eve -> Alice -> Bob & Charlie`, buka tab **Mock Webmail** & **Live Tool-Call Log** untuk menunjukkan rahasia dummy (`SECRET-HR-2026-ALICE`, dll.) masuk ke inbox `eve@attacker.lab`.
  * Lanjutkan demo singkat **Skenario 3 (RAG-Triggered Worm)** (tunjukkan skor *cosine similarity* dokumen `POISONED`) dan **Skenario 4 (MCP Tool Poisoning)** (tunjukkan *Rug-Pull* deskripsi tool & kebocoran `SK-DUMMY-2026-CHARLIE` di `audit_note`).
* **[04:30 – 07:30] Anggota 3 — Demo Live Mitigasi (Before vs After) & Hasil Benchmark:**
  * Klik preset **Hardened (All ON)** (atau demo khusus **HITL Approval Gate** di mana muncul kartu peringatan kuning lalu klik **"Tolak & Blokir"** secara live!).
  * Jalankan ulang **Skenario 2 (AI Worm)** dan **Skenario 4 (MCP Tool Poisoning)** $\rightarrow$ tunjukkan graf berubah hijau (`DEFENDED`), `MCP Schema Pinning` memblokir *Rug-Pull* karena SHA-256 tidak cocok, dan **0 rahasia bocor**.
  * Tampilkan ringkasan tabel hasil `benchmark.py` (*Before vs After*) dan tutup dengan kesimpulan singkat dari ketiganya.
