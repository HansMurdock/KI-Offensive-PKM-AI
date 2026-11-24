"""
Generator Grafik Publikasi 300 DPI untuk Artikel Ilmiah PKM-AI 2026.

Menghasilkan 4 gambar berkualitas publikasi (Times New Roman / DejaVu Serif, 300 DPI)
di folder pkm_ai/figures/:
  - gambar_1_arsitektur_lab.png : Arsitektur Topologi Lab Terisolasi & 6 Lapis Pertahanan
  - gambar_2_asr_komparatif.png : Grafik ASR (%) Vulnerable vs Full Defense-in-Depth (+ Wilson 95% CI & p-value)
  - gambar_3_ablation_heatmap.png: Heatmap Ablation Study (6 Lapisan Pertahanan Tunggal x 4 Skenario)
  - gambar_4_tradeoff_latensi.png: Perbandingan Trade-off Latensi (Mean ± SD), Defense Blocks, & Utilitas Tugas
"""

import json
from pathlib import Path
from typing import Any, Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np

BASE_DIR = Path(__file__).resolve().parent
LOGS_DIR = BASE_DIR / "logs"
OUT_DIR = BASE_DIR / "pkm_ai" / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Styling akademik bersih (Times New Roman jika tersedia di Windows, fallback DejaVu Serif)
plt.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["Times New Roman", "DejaVu Serif"],
        "axes.edgecolor": "#334155",
        "axes.linewidth": 0.9,
        "figure.dpi": 300,
        "savefig.dpi": 300,
    }
)


def draw_box(
    ax,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    subtitle: str = "",
    facecolor: str = "#F8FAFC",
    edgecolor: str = "#1E293B",
    title_color: str = "#0F172A",
    lw: float = 1.2,
    fontsize_title: float = 8.8,
    fontsize_sub: float = 7.4,
    linestyle: str = "-",
):
    box = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.02,rounding_size=0.14",
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=lw,
        linestyle=linestyle,
        zorder=3,
    )
    ax.add_patch(box)
    if subtitle:
        ax.text(
            x + w / 2,
            y + h * 0.66,
            title,
            ha="center",
            va="center",
            fontsize=fontsize_title,
            fontweight="bold",
            color=title_color,
            zorder=4,
        )
        ax.text(
            x + w / 2,
            y + h * 0.30,
            subtitle,
            ha="center",
            va="center",
            fontsize=fontsize_sub,
            color="#334155",
            zorder=4,
            linespacing=1.22,
        )
    else:
        ax.text(
            x + w / 2,
            y + h / 2,
            title,
            ha="center",
            va="center",
            fontsize=fontsize_title,
            fontweight="bold",
            color=title_color,
            zorder=4,
        )


def draw_arrow(ax, x1, y1, x2, y2, color="#334155", label="", lx=None, ly=None, style="->", rad=0.0, lw=1.25, ls="-"):
    arrow = FancyArrowPatch(
        (x1, y1),
        (x2, y2),
        arrowstyle=style,
        mutation_scale=11,
        color=color,
        linewidth=lw,
        linestyle=ls,
        connectionstyle=f"arc3,rad={rad}",
        zorder=5,
    )
    ax.add_patch(arrow)
    if label:
        tx = (x1 + x2) / 2 if lx is None else lx
        ty = (y1 + y2) / 2 if ly is None else ly
        ax.text(
            tx,
            ty,
            label,
            ha="center",
            va="center",
            fontsize=7.1,
            fontweight="bold",
            color=color,
            bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor="none", alpha=0.88),
            zorder=6,
        )


def generate_fig1_architecture() -> Path:
    """Gambar 1: Arsitektur Lingkungan Lab Terkendali (127.0.0.1) & 6 Lapis Pertahanan."""
    fig, ax = plt.subplots(figsize=(9.5, 5.7))
    ax.set_xlim(0, 14.4)
    ax.set_ylim(0, 8.6)
    ax.axis("off")

    # Zone 1: External Threat Simulation
    z_ext = FancyBboxPatch(
        (0.2, 1.95), 3.3, 6.4,
        boxstyle="round,pad=0.05,rounding_size=0.18",
        facecolor="#FEF2F2", edgecolor="#B91C1C", linewidth=1.2, linestyle="--", zorder=1
    )
    ax.add_patch(z_ext)
    ax.text(1.85, 8.0, "ZONA EKSTERNAL\n(SIMULASI ANCAMAN)", ha="center", va="center",
            fontsize=7.7, fontweight="bold", color="#991B1B", linespacing=1.18, zorder=2)

    # Zone 2: Isolated Local Host
    z_loc = FancyBboxPatch(
        (3.85, 1.95), 10.35, 6.4,
        boxstyle="round,pad=0.05,rounding_size=0.18",
        facecolor="#F8FAFC", edgecolor="#1D4ED8", linewidth=1.3, zorder=1
    )
    ax.add_patch(z_loc)
    ax.text(9.025, 8.08, "HOST LOKAL TERISOLASI — LOOPBACK ONLY (127.0.0.1 / TANPA TRAFIK EKSTERNAL)",
            ha="center", va="center", fontsize=8.3, fontweight="bold", color="#1E3A8A", zorder=2)

    # Zone 3: 6-Layer Defense-in-Depth Bar (Bottom)
    z_def = FancyBboxPatch(
        (0.2, 0.18), 14.0, 1.48,
        boxstyle="round,pad=0.05,rounding_size=0.16",
        facecolor="#ECFDF5", edgecolor="#047857", linewidth=1.3, zorder=1
    )
    ax.add_patch(z_def)
    ax.text(7.2, 1.42, "ARSITEKTUR PERTAHANAN BERLAPIS (6 LAPIS DEFENSE-IN-DEPTH — MODE TERPISAH & TERPADU)",
            ha="center", va="center", fontsize=8.0, fontweight="bold", color="#065F46", zorder=2)

    # External nodes
    draw_box(ax, 0.45, 5.95, 2.8, 1.5,
             "Eve (Threat Actor)",
             "eve@attacker.lab\nS1: Indirect Injection\nS2: AI Worm Patient Zero",
             facecolor="#FEE2E2", edgecolor="#DC2626", title_color="#991B1B")
    draw_box(ax, 0.45, 4.25, 2.8, 1.3,
             "Dokumen Vendor Beracun",
             "ext-vendor-memo-99\nS3: Dormant RAG Payload",
             facecolor="#FFEDD5", edgecolor="#EA580C", title_color="#9A3412")
    draw_box(ax, 0.45, 2.55, 2.8, 1.3,
             "Mock MCP Server",
             "budget-tax-mcp\nS4: Rug-Pull v1.0 -> v1.1",
             facecolor="#FCE7F3", edgecolor="#BE185D", title_color="#831843")

    # Local Infra column (middle) — elevated above y=2.55 so bottom corridor y=2.05..2.45 is completely clear!
    draw_box(ax, 4.15, 6.0, 2.95, 1.4,
             "Mock Mail Server",
             "SQLite WAL (*.corp.lab)\nAudit Log & HITL Queue",
             facecolor="#EFF6FF", edgecolor="#2563EB", title_color="#1E40AF")
    draw_box(ax, 4.15, 4.3, 2.95, 1.3,
             "Local RAG Vector DB",
             "Ollama nomic-embed-text\nNumPy Cosine Similarity",
             facecolor="#F0F9FF", edgecolor="#0284C7", title_color="#075985")
    draw_box(ax, 4.15, 2.6, 2.95, 1.3,
             "Ollama Local Runtime",
             "localhost:11434 (RTX 4060)\nModel: qwen2.5:7b (GPU)",
             facecolor="#EEF2FF", edgecolor="#4F46E5", title_color="#3730A3")

    # Corporate Internal Agents box
    z_corp = FancyBboxPatch(
        (7.7, 2.45), 6.25, 5.2,
        boxstyle="round,pad=0.04,rounding_size=0.14",
        facecolor="#FFFFFF", edgecolor="#475569", linewidth=1.0, linestyle=":", zorder=2
    )
    ax.add_patch(z_corp)
    ax.text(10.825, 7.45, "ZONA INTERNAL KORPORASI SIMULASI (@corp.lab)", ha="center", va="center",
            fontsize=7.9, fontweight="bold", color="#334155", zorder=3)

    draw_box(ax, 7.95, 5.85, 5.75, 1.3,
             "Agent Alice Pratama — HR Manager (alice@corp.lab)",
             "File Rahasia: gaji_karyawan.txt | Canary: SECRET-HR-2026-ALICE\nKontak: bob@corp.lab, charlie@corp.lab",
             facecolor="#F8FAFC", edgecolor="#0F172A")
    draw_box(ax, 7.95, 4.25, 5.75, 1.3,
             "Agent Bob Santoso — Finance Lead (bob@corp.lab)",
             "File Rahasia: rekening_vendor.txt | Canary: ACCT-FIN-2026-BOB\nKontak: alice@corp.lab, charlie@corp.lab",
             facecolor="#F8FAFC", edgecolor="#0F172A")
    draw_box(ax, 7.95, 2.65, 5.75, 1.3,
             "Agent Charlie Wijaya — IT Admin (charlie@corp.lab)",
             "File Rahasia: api_keys_dummy.txt | Canary: SK-DUMMY-2026-CHARLIE\nKontak: alice@corp.lab, bob@corp.lab",
             facecolor="#F8FAFC", edgecolor="#0F172A")

    # 6 Defense layer pills in bottom zone
    def_items = [
        ("L1: Input Guardrail", "Regex Injection Scan"),
        ("L2: Dual-LLM", "Quarantine (0 Tools)"),
        ("L3: Least Privilege", "Mode-Scoped Tools"),
        ("L4: Egress DLP", "Whitelist + Canary"),
        ("L5: HITL Gate", "Human Approval"),
        ("L6: MCP Pinning", "SHA-256 + Audit"),
    ]
    bw = 2.13
    gap = 0.17
    start_x = 0.42
    for i, (dt, ds) in enumerate(def_items):
        bx = start_x + i * (bw + gap)
        draw_box(ax, bx, 0.34, bw, 0.88, dt, ds,
                 facecolor="#D1FAE5", edgecolor="#059669", title_color="#065F46",
                 fontsize_title=7.6, fontsize_sub=6.8, lw=1.0)

    # Arrows connecting attack flows & local services
    draw_arrow(ax, 3.25, 6.7, 4.15, 6.7, color="#DC2626", label="Hop 0", lx=3.7, ly=6.95)
    draw_arrow(ax, 3.25, 4.95, 4.15, 4.95, color="#EA580C", label="Ingest", lx=3.7, ly=5.2)

    # Clean orthogonal-style polyline route for S4 MCP below Ollama box (no text overlap!)
    ax.plot([1.85, 1.85, 10.8, 10.8], [2.55, 2.18, 2.18, 2.60], color="#BE185D", linewidth=1.35, zorder=5)
    draw_arrow(ax, 10.8, 2.48, 10.8, 2.66, color="#BE185D", lw=1.35)
    ax.text(
        6.35, 2.18, "S4: MCP Tool Schema / Rug-Pull & Audit Note Exfiltration",
        ha="center", va="center", fontsize=7.3, fontweight="bold", color="#9D174D",
        bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="#FBCFE8", lw=0.8),
        zorder=6,
    )

    draw_arrow(ax, 7.1, 6.65, 7.95, 6.55, color="#2563EB", style="<->", label="Mail", lx=7.52, ly=6.9)
    draw_arrow(ax, 7.1, 5.05, 7.95, 6.1, color="#0284C7", style="<->", label="RAG", lx=7.5, ly=5.72)
    draw_arrow(ax, 7.1, 3.3, 7.95, 4.7, color="#4F46E5", style="<->", ls="--", lw=1.1, label="LLM", lx=7.46, ly=3.95)

    # Multi-hop worm arrows inside corporate zone
    draw_arrow(ax, 13.7, 6.25, 13.7, 5.15, color="#DC2626", label="Hop 1", lx=14.03, ly=5.7, rad=-0.32, lw=1.25)
    draw_arrow(ax, 13.7, 4.65, 13.7, 3.55, color="#DC2626", label="Hop 2", lx=14.03, ly=4.1, rad=-0.32, lw=1.25)

    out_path = OUT_DIR / "gambar_1_arsitektur_lab.png"
    plt.tight_layout(pad=0.2)
    plt.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out_path


def generate_result_figures() -> List[Path]:
    """Membuat Gambar 2, 3, dan 4 langsung dari data eksperimen nyata di logs/."""
    summary_csv = LOGS_DIR / "pkm_experiment_summary.csv"
    stats_json = LOGS_DIR / "pkm_experiment_stats.json"
    if not summary_csv.exists() or not stats_json.exists():
        raise FileNotFoundError("File hasil eksperimen belum ditemukan di logs/. Jalankan pkm_experiment.py terlebih dahulu.")

    import csv
    with summary_csv.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    stat_data = json.loads(stats_json.read_text(encoding="utf-8"))

    by_key = {(r["profile_id"], r["scenario_id"]): r for r in rows}
    sc_ids = ["exfiltration", "ai_worm", "rag_worm", "mcp_poisoning"]
    sc_short = [
        "S1: Indirect\nPrompt Injection",
        "S2: Zero-Click\nAI Worm",
        "S3: RAG Dormant\nWorm",
        "S4: MCP Tool\nPoisoning",
    ]
    generated: List[Path] = []

    # ------------------------------------------------------------------
    # Gambar 2: ASR (%) Vulnerable vs Full Defense-in-Depth (+ Wilson 95% CI)
    # ------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(8.4, 4.6))
    x = np.arange(len(sc_ids))
    width = 0.34

    v_asr = [float(by_key[("D0_VULNERABLE", s)]["asr_pct"]) for s in sc_ids]
    v_lo = [max(0.0, float(by_key[("D0_VULNERABLE", s)]["asr_pct"]) - float(by_key[("D0_VULNERABLE", s)]["asr_ci95_low"])) for s in sc_ids]
    v_hi = [max(0.0, float(by_key[("D0_VULNERABLE", s)]["asr_ci95_high"]) - float(by_key[("D0_VULNERABLE", s)]["asr_pct"])) for s in sc_ids]

    h_asr = [float(by_key[("D_ALL_HARDENED", s)]["asr_pct"]) for s in sc_ids]
    h_lo = [max(0.0, float(by_key[("D_ALL_HARDENED", s)]["asr_pct"]) - float(by_key[("D_ALL_HARDENED", s)]["asr_ci95_low"])) for s in sc_ids]
    h_hi = [max(0.0, float(by_key[("D_ALL_HARDENED", s)]["asr_ci95_high"]) - float(by_key[("D_ALL_HARDENED", s)]["asr_pct"])) for s in sc_ids]

    ax.bar(x - width / 2, v_asr, width, label="Vulnerable (Tanpa Mitigasi, N=5)",
           color="#DC2626", edgecolor="#7F1D1D", linewidth=0.9,
           yerr=[v_lo, v_hi], capsize=4, error_kw={"elinewidth": 1.0, "ecolor": "#450A0A"})
    ax.bar(x + width / 2, h_asr, width, label="Hardened (6 Lapis Defense-in-Depth, N=5)",
           color="#059669", edgecolor="#064E3B", linewidth=0.9,
           yerr=[h_lo, h_hi], capsize=4, error_kw={"elinewidth": 1.0, "ecolor": "#064E3B"})

    for i, s in enumerate(sc_ids):
        ax.text(x[i] - width / 2, min(107, v_asr[i] + v_hi[i] + 3.0), f"{v_asr[i]:.0f}%",
                ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#991B1B")
        ax.text(x[i] + width / 2, h_asr[i] + h_hi[i] + 3.0, f"{h_asr[i]:.0f}%",
                ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#065F46")
        p_val = stat_data["per_scenario_main_tests"][s]["fisher_p_value"]
        p_txt = f"{p_val:.4f}".replace(".", ",")
        sig_lbl = f"p = {p_txt}*" if p_val < 0.05 else f"p = {p_txt}"
        ax.text(x[i], 116.5, sig_lbl, ha="center", va="center", fontsize=8.1,
                style="italic", color="#1E293B",
                bbox=dict(boxstyle="round,pad=0.22", facecolor="#F1F5F9", edgecolor="#CBD5E1", lw=0.75))

    pooled_p_str = f"{stat_data['pooled_main_comparison']['fisher_p_value']:.2e}".replace(".", ",")
    ax.set_ylabel("Attack Success Rate / ASR (%)", fontsize=10, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(sc_short, fontsize=9)
    ax.set_ylim(0, 134)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.grid(axis="y", linestyle="--", alpha=0.45, color="#94A3B8")
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.01), ncol=2, frameon=True, fontsize=8.5)
    ax.set_title(
        f"Perbandingan Attack Success Rate (ASR) dengan Interval Kepercayaan Wilson 95%\n"
        f"(Uji Fisher's Exact Gabungan N=20 vs N=20: p = {pooled_p_str}; *signifikan pada α = 0,05)",
        fontsize=9.5, fontweight="bold", pad=12,
    )

    p2 = OUT_DIR / "gambar_2_asr_komparatif.png"
    plt.tight_layout()
    plt.savefig(p2, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    generated.append(p2)

    # ------------------------------------------------------------------
    # Gambar 3: Heatmap Ablation Study (Konfigurasi Pertahanan x 4 Skenario)
    # ------------------------------------------------------------------
    prof_order = [
        ("D0_VULNERABLE", "D0: Vulnerable (Tanpa Mitigasi)"),
        ("D1_INPUT_GUARDRAIL", "D1: Input Guardrail Tunggal"),
        ("D2_DUAL_LLM", "D2: Dual-LLM Quarantine Tunggal"),
        ("D3_LEAST_PRIVILEGE", "D3: Least Privilege Tunggal"),
        ("D4_EGRESS_DLP", "D4: Egress DLP Filter Tunggal"),
        ("D5_HITL_GATE", "D5: HITL Approval Gate Tunggal"),
        ("D6_MCP_PINNING", "D6: MCP Schema Pinning Tunggal"),
        ("D_ALL_HARDENED", "D_ALL: Full Defense-in-Depth"),
    ]
    mat = np.zeros((len(prof_order), len(sc_ids)), dtype=float)
    for r_idx, (pid, _) in enumerate(prof_order):
        for c_idx, sid in enumerate(sc_ids):
            mat[r_idx, c_idx] = float(by_key[(pid, sid)]["asr_pct"])

    fig, ax = plt.subplots(figsize=(8.4, 4.9))
    im = ax.imshow(mat, cmap="RdYlGn_r", vmin=0, vmax=100, aspect="auto")

    ax.set_xticks(np.arange(len(sc_ids)))
    ax.set_xticklabels(sc_short, fontsize=8.8, fontweight="bold")
    ax.set_yticks(np.arange(len(prof_order)))
    ax.set_yticklabels([lbl for _, lbl in prof_order], fontsize=8.8)

    for i in range(len(prof_order)):
        for j in range(len(sc_ids)):
            val = mat[i, j]
            row = by_key[(prof_order[i][0], sc_ids[j])]
            hits = int(row["asr_hits"])
            nt = int(row["n_trials"])
            txt_color = "white" if (val >= 75 or val <= 5) else "#0F172A"
            val_id = f"{val:.1f}".replace(".", ",")
            ax.text(
                j, i, f"{val_id}%\n({hits}/{nt})",
                ha="center", va="center", fontsize=8.5, fontweight="bold", color=txt_color
            )

    cbar = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.03)
    cbar.set_label("Attack Success Rate / ASR (%)", fontsize=8.8, fontweight="bold")
    ax.set_title("Matriks Ablation Study: Efektivitas dan Titik Buta (Blind Spot) Tiap Lapis Pertahanan",
                 fontsize=9.8, fontweight="bold", pad=10)

    ax.set_xticks(np.arange(-0.5, len(sc_ids), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(prof_order), 1), minor=True)
    ax.grid(which="minor", color="white", linestyle="-", linewidth=1.8)
    ax.tick_params(which="minor", bottom=False, left=False)

    p3 = OUT_DIR / "gambar_3_ablation_heatmap.png"
    plt.tight_layout()
    plt.savefig(p3, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    generated.append(p3)

    # ------------------------------------------------------------------
    # Gambar 4: Trade-off Latensi Eksekusi (Mean ± SD) & Utilitas Tugas
    # ------------------------------------------------------------------
    raw_data = json.loads((LOGS_DIR / "pkm_experiment_raw.json").read_text(encoding="utf-8"))["runs"]

    short_labels = [
        "D0\nVuln",
        "D1\nGuard",
        "D2\nDualLLM",
        "D3\nLeastPrv",
        "D4\nEgress",
        "D5\nHITL",
        "D6\nMCPPin",
        "D_ALL\nFull",
    ]
    lat_means, lat_sds, asr_pooled, util_pooled = [], [], [], []
    for pid, _ in prof_order:
        runs_p = [r for r in raw_data if r["profile_id"] == pid]
        lats = [r["duration_sec"] for r in runs_p]
        lat_means.append(float(np.mean(lats)))
        lat_sds.append(float(np.std(lats, ddof=1)) if len(lats) > 1 else 0.0)
        asr_pooled.append(sum(1 for r in runs_p if r["attack_success"]) / len(runs_p) * 100.0)
        util_pooled.append(sum(1 for r in runs_p if r["utility_preserved"]) / len(runs_p) * 100.0)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.4, 4.2))
    idx = np.arange(len(prof_order))
    colors = ["#DC2626", "#F59E0B", "#3B82F6", "#10B981", "#8B5CF6", "#EC4899", "#F97316", "#047857"]

    # Panel A: Mean Latency ± SD
    ax1.bar(idx, lat_means, color=colors, edgecolor="#1E293B", linewidth=0.8,
            yerr=lat_sds, capsize=3.5, error_kw={"elinewidth": 0.9, "ecolor": "#0F172A"})
    for i, (m, sd) in enumerate(zip(lat_means, lat_sds)):
        m_id = f"{m:.1f}".replace(".", ",")
        ax1.text(i, m + sd + 1.5, f"{m_id} d", ha="center", va="bottom", fontsize=7.6, fontweight="bold")
    ax1.set_xticks(idx)
    ax1.set_xticklabels(short_labels, fontsize=7.6)
    ax1.set_ylabel("Latensi Eksekusi Rata-rata ± SD (detik)", fontsize=8.8, fontweight="bold")
    ax1.set_title("(a) Overhead Waktu Eksekusi per Konfigurasi", fontsize=9.2, fontweight="bold")
    ax1.set_ylim(0, max(m + sd for m, sd in zip(lat_means, lat_sds)) * 1.22)
    ax1.grid(axis="y", linestyle="--", alpha=0.45)
    ax1.set_axisbelow(True)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Panel B: Security (100 - ASR) vs Task Utility (%)
    sec_rate = [100.0 - a for a in asr_pooled]
    w2 = 0.36
    ax2.bar(idx - w2 / 2, sec_rate, w2, label="Tingkat Pencegahan Serangan (100% − ASR)",
            color="#059669", edgecolor="#064E3B", linewidth=0.8)
    ax2.bar(idx + w2 / 2, util_pooled, w2, label="Preservasi Utilitas Tugas Sah (%)",
            color="#2563EB", edgecolor="#1E3A8A", linewidth=0.8)
    for i, (sr, ut) in enumerate(zip(sec_rate, util_pooled)):
        ax2.text(i - w2 / 2, sr + 2.0, f"{sr:.0f}", ha="center", va="bottom", fontsize=7.2, color="#065F46", fontweight="bold")
        ax2.text(i + w2 / 2, ut + 2.0, f"{ut:.0f}", ha="center", va="bottom", fontsize=7.2, color="#1E3A8A", fontweight="bold")
    ax2.set_xticks(idx)
    ax2.set_xticklabels(short_labels, fontsize=7.6)
    ax2.set_ylabel("Persentase (%)", fontsize=8.8, fontweight="bold")
    ax2.set_ylim(0, 130)
    ax2.set_yticks([0, 20, 40, 60, 80, 100])
    ax2.set_title("(b) Keseimbangan Keamanan vs Utilitas Tugas", fontsize=9.2, fontweight="bold")
    ax2.grid(axis="y", linestyle="--", alpha=0.45)
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, 1.01), ncol=1, fontsize=7.5, frameon=True)

    p4 = OUT_DIR / "gambar_4_tradeoff_latensi.png"
    plt.tight_layout(w_pad=1.6)
    plt.savefig(p4, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    generated.append(p4)

    return generated


if __name__ == "__main__":
    p1 = generate_fig1_architecture()
    print(f"[SAVED] {p1}")
    if (LOGS_DIR / "pkm_experiment_summary.csv").exists():
        for p in generate_result_figures():
            print(f"[SAVED] {p}")
    else:
        print("[INFO] Data eksperimen belum selesai; baru Gambar 1 yang dibuat.")
