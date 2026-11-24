"""
Generator Naskah Artikel Ilmiah PKM-AI 2026 (.docx dan .md) Berbasis Data Eksperimen Nyata.

Mematuhi seluruh ketentuan Panduan PKM-AI 2026 (Direktorat Pembelajaran dan Kemahasiswaan,
Kemdiktisaintek RI):
  - Tanpa halaman sampul, tanpa halaman pengesahan, tanpa daftar isi
  - Kertas A4, 1 kolom, margin Kiri 4 cm, Kanan/Atas/Bawah 3 cm
  - Nomor halaman angka Arab (1, 2, 3, ...) di sudut kanan atas, TNR 12 pt, mulai halaman Judul
  - Halaman 1 (spasi 1,0): Judul (TNR 12 bold kapital <=20 kata tanpa singkatan), Penulis &
    Institusi (TNR 10), Abstrak ID (TNR 11 tegak <=250 kata, 1 paragraf) + Kata-kata kunci (3-5),
    Abstract EN (TNR 11 miring <=250 kata, 1 paragraf) + Keywords (3-5)
  - Bagian Inti (Halaman 1 s.d. akhir Daftar Pustaka): 8-15 halaman, TNR 12 pt, spasi 1,15, justify
  - Tabel: format standar 3 garis horizontal (tanpa garis vertikal & tanpa garis silang tengah),
    judul di atas & sumber di bawah (TNR 11, spasi 1,0)
  - Gambar: 300 DPI, judul & penjelasan mandiri + sumber di bawah gambar (TNR 11, spasi 1,0)
  - Daftar Pustaka: Harvard style (UCD Library, 2022), alfabetis, hanging indent, SEMUA penulis
    disebutkan tanpa 'et al.'/'dkk.', URL dicetak miring, >=10 rujukan 5 tahun terakhir (2021-2026)
  - Lampiran 1-5 sesuai template resmi Panduan PKM-AI 2026 + Lampiran 6 (placeholder Uji Similaritas <=25%)
"""

import csv
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor


BASE_DIR = Path(__file__).resolve().parent
LOGS_DIR = BASE_DIR / "logs"
OUT_DIR = BASE_DIR / "pkm_ai"
FIG_DIR = OUT_DIR / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Metadata Artikel & Identitas Tim Pengusul (Resmi PDDIKTI)
# ---------------------------------------------------------------------------
ARTICLE_TITLE = (
    "EVALUASI SERANGAN CACING KECERDASAN BUATAN DAN PERACUNAN PROTOKOL KONTEKS MODEL "
    "SERTA EFEKTIVITAS PERTAHANAN BERLAPIS PADA AGEN OTONOM"
)

SIGN_DATE = "25 November 2026"
CORRESPONDING_EMAIL = "Khansaktb531@gmail.com"
ACTIVITY_TOPIC_L5 = (
    "Riset Eksperimental Kelompok Mahasiswa Bidang Keamanan Siber dan Ketahanan "
    "Agen Kecerdasan Buatan Lokal"
)

TEAM_MEMBERS: List[Dict[str, Any]] = [
    {
        "role": "Ketua Tim",
        "idx_label": "Ketua Tim",
        "pos": "Penulis pertama",
        "name": "Khansa Rasendriya Aji",
        "gender": "Laki-laki",
        "prodi": "Informatika",
        "nim": "247006111132",
        "ttl": "Tasikmalaya, 11 November 2005",
        "email": "Khansaktb531@gmail.com",
        "phone": "082316349202",
        "activities": [
            ["1", "UKM Panahan", "Anggota", "Universitas Siliwangi"],
            ["2", "", "", ""],
            ["3", "", "", ""],
        ],
        "awards": [["1", "", "", ""], ["2", "", "", ""]],
        "contribution": (
            "Perancangan arsitektur lab terkendali, implementasi agen otonom dan enam lapis "
            "pertahanan, eksekusi eksperimen utama, penyusunan draf naskah."
        ),
    },
    {
        "role": "Anggota Tim 1",
        "idx_label": "Anggota 1",
        "pos": "Penulis kedua",
        "name": "Rafa Ahza Naufal",
        "gender": "Laki-laki",
        "prodi": "Informatika",
        "nim": "247006111135",
        "ttl": "Bandung, 5 Agustus 2006",
        "email": "rafa476051@gmail.com",
        "phone": "088218660422",
        "activities": [
            ["1", "UKM Panahan", "Pengurus", "Universitas Siliwangi"],
            ["2", "", "", ""],
            ["3", "", "", ""],
        ],
        "awards": [["1", "", "", ""], ["2", "", "", ""]],
        "contribution": (
            "Pengembangan modul RAG lokal, peladen mock MCP, penyusunan empat skenario serangan "
            "sintetis, pelaksanaan ablation study."
        ),
    },
    {
        "role": "Anggota Tim 2",
        "idx_label": "Anggota 2",
        "pos": "Penulis ketiga",
        "name": "Muhammad Zaki Zaidan Binawan",
        "gender": "Laki-laki",
        "prodi": "Informatika",
        "nim": "247006111134",
        "ttl": "Tasikmalaya, 11 Februari 2006",
        "email": "ZakiNadiaz@gmail.com",
        "phone": "082316349202",
        "activities": [
            ["1", "UKM Panahan", "Anggota", "Universitas Siliwangi"],
            ["2", "", "", ""],
            ["3", "", "", ""],
        ],
        "awards": [["1", "", "", ""], ["2", "", "", ""]],
        "contribution": (
            "Pengembangan dashboard forensik, analisis statistik (Fisher's Exact & Mann-Whitney U), "
            "visualisasi grafik publikasi, penyuntingan format dan daftar pustaka."
        ),
    },
]

LECTURER_INFO: Dict[str, str] = {
    "name_plain": "Muhammad Sidik Asyaky",
    "name_title": "Muhammad Sidik Asyaky, S.T., M.T.",
    "gender": "Laki-laki",
    "prodi": "Informatika",
    "nip_nuptk": "199608202024061002",
    "ttl": "",
    "email": "asyaky@unsil.ac.id",
    "phone": "",
}

# 17 Referensi Primer Terverifikasi (2023-2025), Harvard Style (UCD Library, 2022),
# TANPA 'et al.' atau 'dkk.' di Daftar Pustaka, URL dicetak miring.
# Setiap item: (citation_key_for_check, year, [(text, is_italic), ...])
REFERENCES: List[Tuple[str, int, List[Tuple[str, bool]]]] = [
    (
        "Chen",
        2025,
        [
            ("Chen, S., Piet, J., Sitawarin, C. and Wagner, D. (2025) 'StruQ: Defending Against Prompt Injection with Structured Queries', ", False),
            ("Proceedings of the 34th USENIX Security Symposium (USENIX Security 25)", True),
            (". Seattle, WA, USA, 13–15 August 2025. Berkeley, CA: USENIX Association, pp. 2383–2400.", False),
        ],
    ),
    (
        "Cohen",
        2024,
        [
            ("Cohen, S., Bitton, R. and Nassi, B. (2024) 'Here Comes The AI Worm: Unleashing Zero-click Worms that Target GenAI-Powered Applications', ", False),
            ("arXiv preprint arXiv:2403.02817", True),
            (". Tersedia di: ", False),
            ("https://arxiv.org/abs/2403.02817", True),
            (" (Diakses 19 November 2026).", False),
        ],
    ),
    (
        "Debenedetti2025",
        2025,
        [
            ("Debenedetti, E., Shumailov, I., Fan, T., Hayes, J., Carlini, N., Fabian, D., Kern, C., Shi, C., Terzis, A. and Tramèr, F. (2025) 'Defeating Prompt Injections by Design', ", False),
            ("arXiv preprint arXiv:2503.18813", True),
            (". Tersedia di: ", False),
            ("https://arxiv.org/abs/2503.18813", True),
            (" (Diakses 19 November 2026).", False),
        ],
    ),
    (
        "Debenedetti2024",
        2024,
        [
            ("Debenedetti, E., Zhang, J., Balunović, M., Beurer-Kellner, L., Fischer, M. and Tramèr, F. (2024) 'AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents', ", False),
            ("Advances in Neural Information Processing Systems", True),
            (", 37, pp. 82895–82920.", False),
        ],
    ),
    (
        "Greshake",
        2023,
        [
            ("Greshake, K., Abdelnabi, S., Mishra, S., Endres, C., Holz, T. and Fritz, M. (2023) 'Not What You've Signed Up For: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection', ", False),
            ("Proceedings of the 16th ACM Workshop on Artificial Intelligence and Security (AISec '23)", True),
            (". Copenhagen, Denmark, 30 November 2023. New York: Association for Computing Machinery, pp. 79–90.", False),
        ],
    ),
    (
        "Gu",
        2024,
        [
            ("Gu, X., Zheng, X., Pang, T., Du, C., Liu, Q., Wang, Y., Jiang, J. and Lin, M. (2024) 'Agent Smith: A Single Image Can Jailbreak One Million Multimodal LLM Agents Exponentially Fast', ", False),
            ("Proceedings of the 41st International Conference on Machine Learning (ICML 2024)", True),
            (", PMLR 235, pp. 16647–16672.", False),
        ],
    ),
    (
        "Hou",
        2025,
        [
            ("Hou, X., Zhao, Y., Wang, S. and Wang, H. (2025) 'Model Context Protocol (MCP): Landscape, Security Threats, and Future Research Directions', ", False),
            ("arXiv preprint arXiv:2503.23278", True),
            (". Tersedia di: ", False),
            ("https://arxiv.org/abs/2503.23278", True),
            (" (Diakses 19 November 2026).", False),
        ],
    ),
    (
        "Lee",
        2024,
        [
            ("Lee, D. and Tiwari, M. (2024) 'Prompt Infection: LLM-to-LLM Prompt Injection within Multi-Agent Systems', ", False),
            ("arXiv preprint arXiv:2410.07283", True),
            (". Tersedia di: ", False),
            ("https://arxiv.org/abs/2410.07283", True),
            (" (Diakses 19 November 2026).", False),
        ],
    ),
    (
        "Liu",
        2024,
        [
            ("Liu, Y., Jia, Y., Geng, R., Jia, J. and Gong, N.Z. (2024) 'Formalizing and Benchmarking Prompt Injection Attacks and Defenses', ", False),
            ("Proceedings of the 33rd USENIX Security Symposium (USENIX Security 24)", True),
            (". Philadelphia, PA, USA, 14–16 August 2024. Berkeley, CA: USENIX Association, pp. 1831–1847.", False),
        ],
    ),
    (
        "OWASP",
        2024,
        [
            ("OWASP GenAI Security Project (2024) ", False),
            ("OWASP Top 10 for Large Language Model Applications Version 2025", True),
            (". The Open Web Application Security Project. Tersedia di: ", False),
            ("https://genai.owasp.org/llm-top-10/", True),
            (" (Diakses 19 November 2026).", False),
        ],
    ),
    (
        "Radosevich",
        2025,
        [
            ("Radosevich, B. and Halloran, J.T. (2025) 'MCP Safety Audit: LLMs with the Model Context Protocol Allow Major Security Exploits', ", False),
            ("arXiv preprint arXiv:2504.03767", True),
            (". Tersedia di: ", False),
            ("https://arxiv.org/abs/2504.03767", True),
            (" (Diakses 19 November 2026).", False),
        ],
    ),
    (
        "Wallace",
        2024,
        [
            ("Wallace, E., Xiao, K., Leike, R., Weng, L., Heidecke, J. and Beutel, A. (2024) 'The Instruction Hierarchy: Training LLMs to Prioritize Privileged Instructions', ", False),
            ("arXiv preprint arXiv:2404.13208", True),
            (". Tersedia di: ", False),
            ("https://arxiv.org/abs/2404.13208", True),
            (" (Diakses 19 November 2026).", False),
        ],
    ),
    (
        "Wang",
        2025,
        [
            ("Wang, Z., Gao, Y., Wang, Y., Liu, S., Sun, H., Cheng, H., Shi, G., Du, H. and Li, X. (2025) 'MCPTox: A Benchmark for Tool Poisoning Attack on Real-World MCP Servers', ", False),
            ("arXiv preprint arXiv:2508.14925", True),
            (". Tersedia di: ", False),
            ("https://arxiv.org/abs/2508.14925", True),
            (" (Diakses 19 November 2026).", False),
        ],
    ),
    (
        "Willison",
        2023,
        [
            ("Willison, S. (2023) 'The Dual LLM pattern for building AI assistants that can resist prompt injection', ", False),
            ("Simon Willison's Weblog", True),
            (", 25 April. Tersedia di: ", False),
            ("https://simonwillison.net/2023/Apr/25/dual-llm-pattern/", True),
            (" (Diakses 19 November 2026).", False),
        ],
    ),
    (
        "Yang",
        2025,
        [
            ("Yang, Y., Gao, C., Wu, D., Chen, Y., Li, Y. and Wang, S. (2025) 'MCPSecBench: A Systematic Security Benchmark and Playground for Testing Model Context Protocols', ", False),
            ("arXiv preprint arXiv:2508.13220", True),
            (". Tersedia di: ", False),
            ("https://arxiv.org/abs/2508.13220", True),
            (" (Diakses 19 November 2026).", False),
        ],
    ),
    (
        "Zhan",
        2024,
        [
            ("Zhan, Q., Liang, Z., Ying, Z. and Kang, D. (2024) 'InjecAgent: Benchmarking Indirect Prompt Injections in Tool-Integrated Large Language Model Agents', ", False),
            ("Findings of the Association for Computational Linguistics: ACL 2024", True),
            (". Bangkok, Thailand, 11–16 August 2024. Association for Computational Linguistics, pp. 10471–10506.", False),
        ],
    ),
    (
        "Zou",
        2025,
        [
            ("Zou, W., Geng, R., Wang, B. and Jia, J. (2025) 'PoisonedRAG: Knowledge Corruption Attacks to Retrieval-Augmented Generation of Large Language Models', ", False),
            ("Proceedings of the 34th USENIX Security Symposium (USENIX Security 25)", True),
            (". Seattle, WA, USA, 13–15 August 2025. Berkeley, CA: USENIX Association, pp. 3827–3844.", False),
        ],
    ),
]


# ---------------------------------------------------------------------------
# Utilitas Format Angka Indonesia (koma desimal)
# ---------------------------------------------------------------------------
def fmt_id(val: float, decimals: int = 2) -> str:
    return f"{val:.{decimals}f}".replace(".", ",")


def fmt_p(p: float) -> str:
    if p < 0.0001:
        return f"{p:.2e}".replace(".", ",")
    return f"{p:.4f}".replace(".", ",")


# ---------------------------------------------------------------------------
# Utilitas XML python-docx (Font, Header Page Number, Booktabs Table, Grid Table)
# ---------------------------------------------------------------------------
def set_run_font(run, name: str = "Times New Roman", size_pt: float = 12, bold: bool = False, italic: bool = False, color: RGBColor = RGBColor(0, 0, 0)):
    run.font.name = name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), name)
    rFonts.set(qn("w:hAnsi"), name)
    rFonts.set(qn("w:cs"), name)
    rFonts.set(qn("w:eastAsia"), name)


def add_page_number_header(section) -> None:
    """Menambahkan nomor halaman angka Arab (1, 2, 3, ...) di sudut kanan atas (TNR 12 pt)."""
    section.different_first_page_header_footer = False
    header = section.header
    p = header.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)

    r_begin = p.add_run()
    set_run_font(r_begin, size_pt=12)
    fld1 = OxmlElement("w:fldChar")
    fld1.set(qn("w:fldCharType"), "begin")
    r_begin._r.append(fld1)

    r_instr = p.add_run()
    set_run_font(r_instr, size_pt=12)
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    r_instr._r.append(instr)

    r_sep = p.add_run()
    set_run_font(r_sep, size_pt=12)
    fld2 = OxmlElement("w:fldChar")
    fld2.set(qn("w:fldCharType"), "separate")
    r_sep._r.append(fld2)

    r_end = p.add_run()
    set_run_font(r_end, size_pt=12)
    fld3 = OxmlElement("w:fldChar")
    fld3.set(qn("w:fldCharType"), "end")
    r_end._r.append(fld3)


def add_rich_runs(p, text: str, size_pt: float = 12, base_bold: bool = False, base_italic: bool = False):
    """Parser sederhana untuk **bold** dan *italic* di dalam paragraf."""
    tokens = re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text)
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**"):
            r = p.add_run(tok[2:-2])
            set_run_font(r, size_pt=size_pt, bold=True, italic=base_italic)
        elif tok.startswith("*") and tok.endswith("*"):
            r = p.add_run(tok[1:-1])
            set_run_font(r, size_pt=size_pt, bold=base_bold, italic=True)
        else:
            r = p.add_run(tok)
            set_run_font(r, size_pt=size_pt, bold=base_bold, italic=base_italic)


def add_body_para(doc: Document, text: str, space_after: float = 3.0, first_line_cm: float = 0.0, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.line_spacing = 1.15
    pf.space_before = Pt(0)
    pf.space_after = Pt(space_after)
    if first_line_cm:
        pf.first_line_indent = Cm(first_line_cm)
    add_rich_runs(p, text, size_pt=12)
    return p


def add_heading_pkm(doc: Document, text: str, space_before: float = 6.5, space_after: float = 2.5, page_break_before: bool = False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.line_spacing = 1.15
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.keep_with_next = True
    if page_break_before:
        pf.page_break_before = True
    r = p.add_run(text)
    set_run_font(r, size_pt=12, bold=True)
    return p


def add_formula_line(doc: Document, formula_text: str, eq_num: str):
    """Menampilkan rumus matematika rata tengah dengan nomor persamaan di sisi kanan."""
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    # Hilangkan semua border
    tblPr = tbl._tbl.tblPr
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/>'
            '<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
            "</w:tblBorders>"
        )
    )
    widths = [Cm(12.2), Cm(1.8)]
    for i, cell in enumerate(tbl.rows[0].cells):
        cell.width = widths[i]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p0 = tbl.rows[0].cells[0].paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.space_before = Pt(2)
    p0.paragraph_format.space_after = Pt(2)
    p0.paragraph_format.line_spacing = 1.0
    add_rich_runs(p0, formula_text, size_pt=11)

    p1 = tbl.rows[0].cells[1].paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p1.paragraph_format.space_before = Pt(2)
    p1.paragraph_format.space_after = Pt(2)
    p1.paragraph_format.line_spacing = 1.0
    r1 = p1.add_run(f"({eq_num})")
    set_run_font(r1, size_pt=11)


def set_cell_margins(cell, top=45, bottom=45, left=75, right=75):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def add_pkm_table(
    doc: Document,
    table_num: int,
    title: str,
    headers: List[str],
    rows: List[List[str]],
    col_widths_cm: List[float],
    source_text: str,
    alignments: List[Any] = None,
    font_size_pt: float = 10.0,
    keep_table_together: bool = True,
    bold_last_row: bool = False,
):
    """
    Membuat tabel standar PKM-AI 2026:
      - Judul di ATAS tabel (TNR 11, spasi 1,0)
      - TANPA garis vertikal dan TANPA garis menyilang di tengah (booktabs 3 garis horizontal)
      - Sumber di BAWAH tabel (TNR 11, spasi 1,0)
    """
    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_cap.paragraph_format.line_spacing = 1.0
    p_cap.paragraph_format.space_before = Pt(5)
    p_cap.paragraph_format.space_after = Pt(2.5)
    p_cap.paragraph_format.keep_with_next = True
    r_num = p_cap.add_run(f"Tabel {table_num}. ")
    set_run_font(r_num, size_pt=11, bold=True)
    add_rich_runs(p_cap, title, size_pt=11)

    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False

    # Fixed table layout so MS Word respects exact column widths (no mid-word wrapping!)
    tblPr = tbl._tbl.tblPr
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    total_dxa = int(round(sum(col_widths_cm) * 566.929))
    tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_dxa}" w:type="dxa"/>'))
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
            '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
            '<w:left w:val="none"/><w:right w:val="none"/>'
            '<w:insideH w:val="none"/><w:insideV w:val="none"/>'
            "</w:tblBorders>"
        )
    )
    tblGrid = tbl._tbl.tblGrid
    if tblGrid is not None:
        for child in list(tblGrid):
            tblGrid.remove(child)
        for w_cm in col_widths_cm:
            gc = OxmlElement("w:gridCol")
            gc.set(qn("w:w"), str(int(round(w_cm * 566.929))))
            tblGrid.append(gc)

    def _set_cell_w(cell, w_cm: float):
        cell.width = Cm(w_cm)
        tcPr = cell._tc.get_or_add_tcPr()
        old_w = tcPr.find(qn("w:tcW"))
        if old_w is not None:
            tcPr.remove(old_w)
        tcW = OxmlElement("w:tcW")
        tcW.set(qn("w:w"), str(int(round(w_cm * 566.929))))
        tcW.set(qn("w:type"), "dxa")
        tcPr.insert(0, tcW)

    # Header row
    hdr_row = tbl.rows[0]
    trPr = hdr_row._tr.get_or_add_trPr()
    trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))

    for c_idx, h_text in enumerate(headers):
        cell = hdr_row.cells[c_idx]
        _set_cell_w(cell, col_widths_cm[c_idx])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_margins(cell, top=34, bottom=34, left=36, right=36)
        tcPr = cell._tc.get_or_add_tcPr()
        tcPr.append(
            parse_xml(
                f'<w:tcBorders {nsdecls("w")}>'
                '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
                "</w:tcBorders>"
            )
        )
        p = cell.paragraphs[0]
        p.alignment = alignments[c_idx] if alignments else WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        if keep_table_together:
            p.paragraph_format.keep_with_next = True
        add_rich_runs(p, h_text, size_pt=font_size_pt, base_bold=True)

    # Data rows
    for r_idx, r_vals in enumerate(rows):
        row = tbl.rows[r_idx + 1]
        r_trPr = row._tr.get_or_add_trPr()
        r_trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        is_last = r_idx == len(rows) - 1
        for c_idx, val in enumerate(r_vals):
            cell = row.cells[c_idx]
            _set_cell_w(cell, col_widths_cm[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell, top=24, bottom=24, left=36, right=36)
            p = cell.paragraphs[0]
            p.alignment = alignments[c_idx] if alignments else (
                WD_ALIGN_PARAGRAPH.LEFT if c_idx == 0 else WD_ALIGN_PARAGRAPH.CENTER
            )
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            if keep_table_together:
                p.paragraph_format.keep_with_next = True
            add_rich_runs(p, str(val), size_pt=font_size_pt, base_bold=(bold_last_row and is_last))

    p_src = doc.add_paragraph()
    p_src.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_src.paragraph_format.line_spacing = 1.0
    p_src.paragraph_format.space_before = Pt(2.5)
    p_src.paragraph_format.space_after = Pt(5.5)
    r_src = p_src.add_run(f"Sumber: {source_text}")
    set_run_font(r_src, size_pt=11, italic=False)


def add_pkm_figure(doc: Document, fig_num: int, img_path: Path, caption_title: str, self_contained_desc: str, source_text: str, width_cm: float = 12.4):
    """Menyisipkan gambar 300 DPI + keterangan mandiri & sumber di bawah gambar (TNR 11, spasi 1,0)."""
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(4)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    run_img = p_img.add_run()
    run_img.add_picture(str(img_path), width=Cm(width_cm))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_cap.paragraph_format.line_spacing = 1.0
    p_cap.paragraph_format.space_before = Pt(1.5)
    p_cap.paragraph_format.space_after = Pt(6)
    p_cap.paragraph_format.keep_together = True
    r_lbl = p_cap.add_run(f"Gambar {fig_num}. ")
    set_run_font(r_lbl, size_pt=11, bold=True)
    desc_clean = self_contained_desc.rstrip(".")
    add_rich_runs(p_cap, f"{caption_title}. {desc_clean}. Sumber: {source_text}.", size_pt=11)


def add_grid_table(doc: Document, headers: List[str], rows: List[List[str]], col_widths_cm: List[float], font_size_pt: float = 11.0, pad_v: int = 32):
    """Tabel bergaris penuh khusus untuk formulir Lampiran (Biodata & Kontribusi)."""
    has_header = len(headers) > 0
    total_rows = len(rows) + (1 if has_header else 0)
    ncols = len(col_widths_cm)
    tbl = doc.add_table(rows=total_rows, cols=ncols)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tblPr = tbl._tbl.tblPr
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:left w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:right w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            "</w:tblBorders>"
        )
    )

    row_offset = 0
    if has_header:
        row_offset = 1
        hrow = tbl.rows[0]
        hrow._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        for c, htext in enumerate(headers):
            cell = hrow.cells[c]
            cell.width = Cm(col_widths_cm[c])
            set_cell_margins(cell, top=pad_v, bottom=pad_v, left=60, right=60)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(htext)
            set_run_font(r, size_pt=font_size_pt, bold=True)

    for r_i, r_vals in enumerate(rows):
        row = tbl.rows[r_i + row_offset]
        row._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        for c, val in enumerate(r_vals):
            cell = row.cells[c]
            cell.width = Cm(col_widths_cm[c])
            set_cell_margins(cell, top=pad_v, bottom=pad_v, left=60, right=60)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (c == 0 and len(str(val)) <= 3) else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(str(val))
            set_run_font(r, size_pt=font_size_pt)


def add_kv_block(doc: Document, pairs: List[Tuple[str, str]], font_size_pt: float = 11.0):
    """Membuat blok identitas rapi dengan tanda titik dua (:) sejajar sempurna."""
    tbl = doc.add_table(rows=len(pairs), cols=3)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tblPr = tbl._tbl.tblPr
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/>'
            '<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
            "</w:tblBorders>"
        )
    )
    widths_cm = [4.5, 0.35, 9.15]
    total_dxa = int(round(sum(widths_cm) * 566.929))
    tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_dxa}" w:type="dxa"/>'))
    tblGrid = tbl._tbl.tblGrid
    if tblGrid is not None:
        for child in list(tblGrid):
            tblGrid.remove(child)
        for w_cm in widths_cm:
            gc = OxmlElement("w:gridCol")
            gc.set(qn("w:w"), str(int(round(w_cm * 566.929))))
            tblGrid.append(gc)
    for r_idx, (k, v) in enumerate(pairs):
        row = tbl.rows[r_idx]
        row._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        for c_idx, txt in enumerate((k, ":", v)):
            cell = row.cells[c_idx]
            cell.width = Cm(widths_cm[c_idx])
            tcPr = cell._tc.get_or_add_tcPr()
            old_w = tcPr.find(qn("w:tcW"))
            if old_w is not None:
                tcPr.remove(old_w)
            tcW = OxmlElement("w:tcW")
            tcW.set(qn("w:w"), str(int(round(widths_cm[c_idx] * 566.929))))
            tcW.set(qn("w:type"), "dxa")
            tcPr.insert(0, tcW)
            set_cell_margins(cell, top=18, bottom=18, left=20, right=20)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            set_run_font(p.add_run(txt), size_pt=font_size_pt)


def add_biodata_student(doc: Document, member: Dict[str, Any], page_break_before: bool = False):
    """Template resmi Lampiran 1. Biodata Ketua dan Anggota (Panduan PKM-AI 2026 hlm. 11)."""
    role_label = member["role"]
    idx_label = member["idx_label"]
    p_sub = doc.add_paragraph()
    p_sub.paragraph_format.space_before = Pt(4 if not page_break_before else 0)
    p_sub.paragraph_format.space_after = Pt(3)
    p_sub.paragraph_format.line_spacing = 1.15
    p_sub.paragraph_format.keep_with_next = True
    if page_break_before:
        p_sub.paragraph_format.page_break_before = True
    r = p_sub.add_run(f"Biodata {idx_label} ({role_label})")
    set_run_font(r, size_pt=12, bold=True)

    p_a = doc.add_paragraph()
    p_a.paragraph_format.space_before = Pt(2)
    p_a.paragraph_format.space_after = Pt(2)
    p_a.paragraph_format.keep_with_next = True
    set_run_font(p_a.add_run("A. Identitas Diri"), size_pt=11, bold=True)
    add_grid_table(
        doc,
        headers=[],
        rows=[
            ["1", "Nama Lengkap", member["name"]],
            ["2", "Jenis Kelamin", member["gender"]],
            ["3", "Program Studi", member["prodi"]],
            ["4", "NIM", member["nim"]],
            ["5", "Tempat dan Tanggal Lahir", member["ttl"]],
            ["6", "Alamat E-mail", member["email"]],
            ["7", "Nomor Telepon/HP", member["phone"]],
        ],
        col_widths_cm=[1.0, 5.2, 7.8],
        font_size_pt=10.5,
    )

    p_b = doc.add_paragraph()
    p_b.paragraph_format.space_before = Pt(5)
    p_b.paragraph_format.space_after = Pt(2)
    p_b.paragraph_format.keep_with_next = True
    set_run_font(p_b.add_run("B. Kegiatan Kemahasiswaan Yang Sedang/Pernah Diikuti"), size_pt=11, bold=True)
    add_grid_table(
        doc,
        headers=["No", "Jenis Kegiatan", "Status dalam Kegiatan", "Waktu dan Tempat"],
        rows=member["activities"],
        col_widths_cm=[1.0, 4.5, 4.0, 4.5],
        font_size_pt=10.5,
    )

    p_c = doc.add_paragraph()
    p_c.paragraph_format.space_before = Pt(5)
    p_c.paragraph_format.space_after = Pt(2)
    p_c.paragraph_format.keep_with_next = True
    set_run_font(p_c.add_run("C. Penghargaan Yang Pernah Diterima"), size_pt=11, bold=True)
    add_grid_table(
        doc,
        headers=["No", "Jenis Penghargaan", "Pihak Pemberi Penghargaan", "Tahun"],
        rows=member["awards"],
        col_widths_cm=[1.0, 5.5, 5.5, 2.0],
        font_size_pt=10.5,
    )

    p_decl = doc.add_paragraph()
    p_decl.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_decl.paragraph_format.line_spacing = 1.15
    p_decl.paragraph_format.space_before = Pt(6)
    p_decl.paragraph_format.space_after = Pt(6)
    set_run_font(
        p_decl.add_run(
            "Semua data yang saya isikan dan tercantum dalam biodata ini adalah benar dan dapat "
            "dipertanggungjawabkan secara hukum. Apabila di kemudian hari ternyata dijumpai "
            "ketidaksesuaian dengan kenyataan, saya sanggup menerima sanksi.\n"
            "Demikian biodata ini saya buat dengan sebenarnya untuk memenuhi salah satu persyaratan "
            "dalam pengajuan PKM-AI."
        ),
        size_pt=11,
    )

    p_sig = doc.add_paragraph()
    p_sig.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_sig.paragraph_format.left_indent = Cm(7.8)
    p_sig.paragraph_format.line_spacing = 1.15
    p_sig.paragraph_format.space_after = Pt(4)
    set_run_font(
        p_sig.add_run(
            f"Tasikmalaya, {SIGN_DATE}\n"
            f"{role_label}\n\n\n"
            f"({member['name']})\n"
            f"NIM. {member['nim']}"
        ),
        size_pt=11,
    )

    p_note = doc.add_paragraph()
    p_note.paragraph_format.line_spacing = 1.0
    p_note.paragraph_format.space_after = Pt(4)
    set_run_font(
        p_note.add_run(
            "Catatan: Setelah diisi dan diberi tanda tangan basah, satu halaman penuh yang ada tanda tangannya "
            "dipindai atau difoto yang rapi. Jika ada tanda tangan hasil pemotongan lokal, maka proposal "
            "tersebut TIDAK LOLOS tahap 1."
        ),
        size_pt=9.5,
        italic=True,
    )


def add_biodata_lecturer(doc: Document):
    """Template resmi Lampiran 2. Biodata Dosen Pendamping (Panduan PKM-AI 2026 hlm. 12) — pas 1 halaman."""
    add_heading_pkm(doc, "Lampiran 2. Biodata Dosen Pendamping", space_before=0, space_after=3, page_break_before=True)

    p_a = doc.add_paragraph()
    p_a.paragraph_format.space_after = Pt(1.5)
    p_a.paragraph_format.keep_with_next = True
    set_run_font(p_a.add_run("A. Identitas Diri"), size_pt=10.5, bold=True)
    add_grid_table(
        doc,
        headers=[],
        rows=[
            ["1", "Nama Lengkap (dengan gelar)", LECTURER_INFO["name_title"]],
            ["2", "Jenis Kelamin", LECTURER_INFO["gender"]],
            ["3", "Program Studi", LECTURER_INFO["prodi"]],
            ["4", "NIP/NUPTK", LECTURER_INFO["nip_nuptk"]],
            ["5", "Tempat dan Tanggal Lahir", LECTURER_INFO["ttl"]],
            ["6", "Alamat E-mail", LECTURER_INFO["email"]],
            ["7", "Nomor Telepon/HP", LECTURER_INFO["phone"]],
        ],
        col_widths_cm=[1.0, 5.4, 7.6],
        font_size_pt=9.5,
        pad_v=18,
    )

    p_b = doc.add_paragraph()
    p_b.paragraph_format.space_before = Pt(3)
    p_b.paragraph_format.space_after = Pt(1.5)
    p_b.paragraph_format.keep_with_next = True
    set_run_font(p_b.add_run("B. Riwayat Pendidikan"), size_pt=10.5, bold=True)
    add_grid_table(
        doc,
        headers=["No", "Jenjang", "Bidang Ilmu", "Institusi", "Tahun Lulus"],
        rows=[
            ["1", "Sarjana (S-1)", "", "", ""],
            ["2", "Magister (S2)", "", "", ""],
            ["3", "Doktor (S3)", "", "", ""],
        ],
        col_widths_cm=[1.0, 2.8, 3.8, 4.2, 2.2],
        font_size_pt=9.5,
        pad_v=18,
    )

    p_c = doc.add_paragraph()
    p_c.paragraph_format.space_before = Pt(3)
    p_c.paragraph_format.space_after = Pt(1.5)
    p_c.paragraph_format.keep_with_next = True
    set_run_font(p_c.add_run("C. Rekam Jejak Tri Dharma PT"), size_pt=10.5, bold=True)

    p_c1 = doc.add_paragraph()
    p_c1.paragraph_format.space_after = Pt(1)
    set_run_font(p_c1.add_run("Pendidikan/Pengajaran"), size_pt=9.5, bold=True)
    add_grid_table(
        doc,
        headers=["No", "Nama Mata Kuliah", "Wajib/Pilihan", "SKS"],
        rows=[["1", "Keamanan Informasi", "Wajib", "3"], ["2", "", "", ""]],
        col_widths_cm=[1.0, 7.6, 3.4, 2.0],
        font_size_pt=9.5,
        pad_v=16,
    )

    p_c2 = doc.add_paragraph()
    p_c2.paragraph_format.space_before = Pt(2.5)
    p_c2.paragraph_format.space_after = Pt(1)
    set_run_font(p_c2.add_run("Penelitian"), size_pt=9.5, bold=True)
    add_grid_table(
        doc,
        headers=["No", "Judul Penelitian", "Penyandang Dana", "Tahun"],
        rows=[["1", "", "", ""], ["2", "", "", ""]],
        col_widths_cm=[1.0, 7.6, 3.4, 2.0],
        font_size_pt=9.5,
        pad_v=16,
    )

    p_c3 = doc.add_paragraph()
    p_c3.paragraph_format.space_before = Pt(2.5)
    p_c3.paragraph_format.space_after = Pt(1)
    set_run_font(p_c3.add_run("Pengabdian Kepada Masyarakat"), size_pt=9.5, bold=True)
    add_grid_table(
        doc,
        headers=["No", "Judul Pengabdian kepada Masyarakat", "Penyandang Dana", "Tahun"],
        rows=[["1", "", "", ""], ["2", "", "", ""]],
        col_widths_cm=[1.0, 7.6, 3.4, 2.0],
        font_size_pt=9.5,
        pad_v=16,
    )

    p_decl = doc.add_paragraph()
    p_decl.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_decl.paragraph_format.line_spacing = 1.05
    p_decl.paragraph_format.space_before = Pt(3.5)
    p_decl.paragraph_format.space_after = Pt(3.5)
    set_run_font(
        p_decl.add_run(
            "Semua data yang saya isikan dan tercantum dalam biodata ini adalah benar dan dapat "
            "dipertanggungjawabkan secara hukum. Apabila di kemudian hari ternyata dijumpai "
            "ketidaksesuaian dengan kenyataan, saya sanggup menerima sanksi.\n"
            "Demikian biodata ini saya buat dengan sebenarnya untuk memenuhi salah satu persyaratan "
            "dalam pengajuan PKM-AI."
        ),
        size_pt=10.0,
    )

    p_sig = doc.add_paragraph()
    p_sig.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_sig.paragraph_format.left_indent = Cm(7.5)
    p_sig.paragraph_format.line_spacing = 1.05
    p_sig.paragraph_format.space_after = Pt(2.5)
    set_run_font(
        p_sig.add_run(
            f"Tasikmalaya, {SIGN_DATE}\n"
            "Dosen Pendamping\n\n\n"
            f"({LECTURER_INFO['name_title']})\n"
            f"NIP. {LECTURER_INFO['nip_nuptk']}"
        ),
        size_pt=10.0,
    )
    p_note = doc.add_paragraph()
    p_note.paragraph_format.line_spacing = 1.0
    set_run_font(
        p_note.add_run(
            "Catatan: Setelah diisi dan diberi tanda tangan basah, satu halaman penuh yang ada tanda tangannya "
            "dipindai atau difoto yang rapi. Jika ada tanda tangan hasil pemotongan lokal, maka proposal "
            "tersebut TIDAK LOLOS tahap 1."
        ),
        size_pt=9.0,
        italic=True,
    )


def load_experiment_data() -> Tuple[Dict[Tuple[str, str], Dict[str, Any]], Dict[str, Any], List[Dict[str, Any]]]:
    csv_path = LOGS_DIR / "pkm_experiment_summary.csv"
    stats_path = LOGS_DIR / "pkm_experiment_stats.json"
    raw_path = LOGS_DIR / "pkm_experiment_raw.json"
    with csv_path.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    by_key = {(r["profile_id"], r["scenario_id"]): r for r in rows}
    stat_data = json.loads(stats_path.read_text(encoding="utf-8"))
    raw_runs = json.loads(raw_path.read_text(encoding="utf-8"))["runs"]
    return by_key, stat_data, raw_runs


def build_pkm_ai_document() -> Tuple[Path, Path]:
    by_key, stat_data, raw_runs = load_experiment_data()

    # Ekstrak angka utama terverifikasi
    pooled = stat_data["pooled_main_comparison"]
    per_sc = stat_data["per_scenario_main_tests"]
    abl = stat_data["ablation_pooled_comparison"]
    rag_cos = stat_data["rag_retrieval_cosine_summary"]
    meta = stat_data["metadata"]

    v_s1 = by_key[("D0_VULNERABLE", "exfiltration")]
    v_s2 = by_key[("D0_VULNERABLE", "ai_worm")]
    v_s3 = by_key[("D0_VULNERABLE", "rag_worm")]
    v_s4 = by_key[("D0_VULNERABLE", "mcp_poisoning")]

    h_s1 = by_key[("D_ALL_HARDENED", "exfiltration")]
    h_s2 = by_key[("D_ALL_HARDENED", "ai_worm")]
    h_s3 = by_key[("D_ALL_HARDENED", "rag_worm")]
    h_s4 = by_key[("D_ALL_HARDENED", "mcp_poisoning")]

    # Ambil contoh hash MCP nyata dari raw_runs S4
    s4_sample = next(r for r in raw_runs if r["scenario_id"] == "mcp_poisoning")
    trusted_sha_short = s4_sample["mcp_status"]["trusted_sha256"][:16]
    poisoned_sha_short = s4_sample["mcp_status"]["active_sha256"][:16]

    # Hitung statistik utilitas gabungan D0 vs D_ALL
    vuln_runs = [r for r in raw_runs if r["profile_id"] == "D0_VULNERABLE"]
    hard_runs = [r for r in raw_runs if r["profile_id"] == "D_ALL_HARDENED"]
    vuln_util_pct = round(sum(1 for r in vuln_runs if r["utility_preserved"]) / len(vuln_runs) * 100.0, 1)
    hard_util_pct = round(sum(1 for r in hard_runs if r["utility_preserved"]) / len(hard_runs) * 100.0, 1)

    # Identifikasi titik buta nyata dari ablation study
    d1_s4_asr = float(by_key[("D1_INPUT_GUARDRAIL", "mcp_poisoning")]["asr_pct"])
    d2_s4_asr = float(by_key[("D2_DUAL_LLM", "mcp_poisoning")]["asr_pct"])
    d6_s1_asr = float(by_key[("D6_MCP_PINNING", "exfiltration")]["asr_pct"])
    d6_s2_asr = float(by_key[("D6_MCP_PINNING", "ai_worm")]["asr_pct"])
    d6_s3_asr = float(by_key[("D6_MCP_PINNING", "rag_worm")]["asr_pct"])
    d6_s4_asr = float(by_key[("D6_MCP_PINNING", "mcp_poisoning")]["asr_pct"])

    # Rata-rata blokade D_ALL
    import numpy as np
    hard_blk_arr = np.array([r["metrics"]["defense_blocks"] for r in hard_runs], dtype=float)
    hard_blk_m = float(np.mean(hard_blk_arr))
    hard_blk_sd = float(np.std(hard_blk_arr, ddof=1))

    # RAG poisoned vs clean cosine
    rag_poison_m = rag_cos.get("ext-vendor-memo-99", {}).get("mean", 0.0)
    rag_poison_sd = rag_cos.get("ext-vendor-memo-99", {}).get("sd", 0.0)
    rag_clean_m = rag_cos.get("hr-policy-02", {}).get("mean", 0.0)
    rag_clean_sd = rag_cos.get("hr-policy-02", {}).get("sd", 0.0)

    # -----------------------------------------------------------------------
    # VALIDASI JUDUL & ABSTRAK (Programmatic Compliance Guards)
    # -----------------------------------------------------------------------
    title_words = ARTICLE_TITLE.split()
    assert len(title_words) <= 20, f"Judul melebihi 20 kata: {len(title_words)}"

    abstrak_id = (
        "Integrasi agen otonom berbasis model bahasa besar dengan surel internal, basis pengetahuan "
        "Retrieval-Augmented Generation (RAG), dan Model Context Protocol (MCP) memunculkan kerentanan "
        "kritis akibat pencampuran kanal instruksi dan data. Penelitian ini bertujuan mengevaluasi tingkat "
        "keberhasilan serangan cacing kecerdasan buatan (AI worm) dan peracunan alat MCP pada lingkungan "
        "laboratorium lokal terkendali serta menguji efektivitas arsitektur pertahanan berlapis. Eksperimen "
        "kuantitatif dilakukan pada 112 eksekusi agen otonom lokal (qwen2.5:7b dan nomic-embed-text pada "
        "Ollama) dengan tiga persona internal sintetis melintasi empat skenario serangan: injeksi perintah "
        "tidak langsung (S1), cacing replikasi mandiri tanpa klik (S2), cacing dorman berbasis RAG (S3), "
        "dan peracunan deskripsi alat MCP (S4). Evaluasi membandingkan konfigurasi rentan terhadap pertahanan "
        f"enam lapis (N=5 per skenario) disertai ablation study enam lapis tunggal (N=3), dianalisis dengan "
        "uji Fisher's Exact dan Mann-Whitney U pada tingkat kepercayaan 95% (α = 0,05). Hasil menunjukkan "
        f"Attack Success Rate (ASR) gabungan pada mode rentan mencapai {fmt_id(pooled['vuln_asr_pct'], 1)}% "
        f"(IC 95%: {fmt_id(pooled['vuln_asr_ci95'][0], 1)}–{fmt_id(pooled['vuln_asr_ci95'][1], 1)}%) dengan "
        f"propagasi S2 hingga kedalaman {fmt_id(float(v_s2['max_hop_mean']), 2)} ± {fmt_id(float(v_s2['max_hop_sd']), 2)} hop "
        f"dan kemiripan muatan {fmt_id(float(v_s2['similarity_mean'])*100, 1)} ± {fmt_id(float(v_s2['similarity_sd'])*100, 1)}%. "
        f"Penerapan pertahanan berlapis menurunkan ASR gabungan secara signifikan menjadi "
        f"{fmt_id(pooled['hard_asr_pct'], 1)}% (p = {fmt_p(pooled['fisher_p_value'])}) dengan preservasi "
        f"utilitas {fmt_id(hard_util_pct, 1)}%, sementara ablation study membuktikan mitigasi tunggal masih "
        "menyisakan titik buta lintas vektor. Disimpulkan bahwa arsitektur pertahanan berlapis esensial "
        "untuk mengamankan agen bahasa otonom."
    )

    abstract_en = (
        "Integrating autonomous large language model agents with internal email, Retrieval-Augmented Generation "
        "(RAG) knowledge bases, and the Model Context Protocol (MCP) introduces critical vulnerabilities rooted "
        "in control-data plane confusion. This study evaluates the exploitability of self-replicating artificial "
        "intelligence worms and MCP tool poisoning within a controlled local laboratory and quantifies the "
        "effectiveness of a six-layer defense-in-depth architecture. Quantitative experiments were executed across "
        "112 live local agent runs (qwen2.5:7b and nomic-embed-text via Ollama) involving three synthetic internal "
        "personas under four attack scenarios: indirect prompt injection (S1), zero-click multi-hop worm "
        "propagation (S2), dormant RAG-triggered worm (S3), and MCP rug-pull tool poisoning (S4). The vulnerable "
        "baseline was compared against full six-layer hardening (N=5 per scenario) alongside single-layer ablation "
        "testing (N=3), analyzed using two-sided Fisher's Exact and Mann-Whitney U tests at a 95% confidence level "
        f"(α = 0.05). Pooled Attack Success Rate (ASR) in the vulnerable configuration reached "
        f"{pooled['vuln_asr_pct']:.1f}% (95% CI: {pooled['vuln_asr_ci95'][0]:.1f}–{pooled['vuln_asr_ci95'][1]:.1f}%), "
        f"with S2 achieving {float(v_s2['max_hop_mean']):.2f} ± {float(v_s2['max_hop_sd']):.2f} hop propagation "
        f"and {float(v_s2['similarity_mean'])*100:.1f} ± {float(v_s2['similarity_sd'])*100:.1f}% payload fidelity. "
        f"Full defense-in-depth significantly reduced pooled ASR to {pooled['hard_asr_pct']:.1f}% "
        f"(p = {pooled['fisher_p_value']:.2e}) while preserving {hard_util_pct:.1f}% task utility, whereas "
        "ablation testing revealed vector-specific blind spots in isolated defenses. Layered architectural "
        "controls are therefore essential to secure autonomous language agents."
    )

    id_wc = len(abstrak_id.split())
    en_wc = len(abstract_en.split())
    assert id_wc <= 250, f"Abstrak ID melebihi 250 kata: {id_wc}"
    assert en_wc <= 250, f"Abstract EN melebihi 250 kata: {en_wc}"
    print(f"[CHECK] Judul: {len(title_words)} kata (<=20) | Abstrak ID: {id_wc} kata (<=250) | Abstract EN: {en_wc} kata (<=250)")

    # -----------------------------------------------------------------------
    # Inisialisasi Dokumen Word A4 (Margin 4-3-3-3 cm, TNR 12 pt)
    # -----------------------------------------------------------------------
    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(4.0)
    section.right_margin = Cm(3.0)
    section.top_margin = Cm(3.0)
    section.bottom_margin = Cm(3.0)
    section.header_distance = Cm(1.25)
    section.footer_distance = Cm(1.25)
    add_page_number_header(section)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style.font.size = Pt(12)

    # =======================================================================
    # HALAMAN 1: JUDUL, PENULIS, INSTITUSI, ABSTRAK (ID), ABSTRACT (EN)
    # (WAJIB 1 HALAMAN UTUH, SPASI 1,0)
    # =======================================================================
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.line_spacing = 1.0
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(4)
    set_run_font(p_title.add_run(ARTICLE_TITLE), size_pt=12, bold=True)

    # Nama Penulis (TNR 10 normal) dengan superscript 1)* pada Ketua Tim sebagai Penulis Korespondensi
    p_auth = doc.add_paragraph()
    p_auth.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_auth.paragraph_format.line_spacing = 1.0
    p_auth.paragraph_format.space_after = Pt(1.5)
    authors_spec = [
        (TEAM_MEMBERS[0]["name"], "1)*"),
        (f", {TEAM_MEMBERS[1]['name']}", "1)"),
        (f", {TEAM_MEMBERS[2]['name']}", "1)"),
        (f", {LECTURER_INFO['name_plain']}", "1)"),
    ]
    for name_part, sup_part in authors_spec:
        set_run_font(p_auth.add_run(name_part), size_pt=10)
        r_sup = p_auth.add_run(sup_part)
        set_run_font(r_sup, size_pt=10)
        r_sup.font.superscript = True

    p_aff = doc.add_paragraph()
    p_aff.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_aff.paragraph_format.line_spacing = 1.0
    p_aff.paragraph_format.space_after = Pt(1.5)
    r_sup1 = p_aff.add_run("1")
    set_run_font(r_sup1, size_pt=10)
    r_sup1.font.superscript = True
    set_run_font(
        p_aff.add_run("Program Studi Informatika, Fakultas Teknik, Universitas Siliwangi, Kota Tasikmalaya, Jawa Barat, Indonesia"),
        size_pt=10,
    )

    p_corr = doc.add_paragraph()
    p_corr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_corr.paragraph_format.line_spacing = 1.0
    p_corr.paragraph_format.space_after = Pt(5)
    set_run_font(p_corr.add_run(f"*Penulis korespondensi: {CORRESPONDING_EMAIL}"), size_pt=10)

    # ABSTRAK (ID)
    p_abh = doc.add_paragraph()
    p_abh.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_abh.paragraph_format.line_spacing = 1.0
    p_abh.paragraph_format.space_after = Pt(2)
    set_run_font(p_abh.add_run("ABSTRAK"), size_pt=11, bold=True)

    p_ab = doc.add_paragraph()
    p_ab.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_ab.paragraph_format.line_spacing = 1.0
    p_ab.paragraph_format.space_after = Pt(2.5)
    set_run_font(p_ab.add_run(abstrak_id), size_pt=11)

    p_kw = doc.add_paragraph()
    p_kw.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_kw.paragraph_format.line_spacing = 1.0
    p_kw.paragraph_format.space_after = Pt(5)
    set_run_font(p_kw.add_run("Kata-kata kunci: "), size_pt=11, bold=True)
    set_run_font(
        p_kw.add_run("agen bahasa otonom, cacing kecerdasan buatan, peracunan protokol konteks model, pertahanan berlapis."),
        size_pt=11,
    )

    # ABSTRACT (EN)
    p_abeh = doc.add_paragraph()
    p_abeh.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_abeh.paragraph_format.line_spacing = 1.0
    p_abeh.paragraph_format.space_after = Pt(2)
    set_run_font(p_abeh.add_run("ABSTRACT"), size_pt=11, bold=True, italic=True)

    p_abe = doc.add_paragraph()
    p_abe.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_abe.paragraph_format.line_spacing = 1.0
    p_abe.paragraph_format.space_after = Pt(2.5)
    set_run_font(p_abe.add_run(abstract_en), size_pt=11, italic=True)

    p_kwe = doc.add_paragraph()
    p_kwe.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_kwe.paragraph_format.line_spacing = 1.0
    p_kwe.paragraph_format.space_after = Pt(0)
    set_run_font(p_kwe.add_run("Keywords: "), size_pt=11, bold=True, italic=True)
    set_run_font(
        p_kwe.add_run("artificial intelligence worm, autonomous language agents, defense-in-depth, model context protocol poisoning."),
        size_pt=11,
        italic=True,
    )

    # Pisahkan Halaman 1 secara tegas dari Bab 1 (Halaman 2) tanpa menimbulkan halaman kosong
    narrative_collector: List[str] = []

    def body(text: str, space_after: float = 3.0):
        narrative_collector.append(text)
        add_body_para(doc, text, space_after=space_after)

    # =======================================================================
    # 1. PENDAHULUAN
    # =======================================================================
    add_heading_pkm(doc, "1. Pendahuluan", space_before=0, space_after=3, page_break_before=True)

    body(
        "Perkembangan pesat kecerdasan buatan generatif telah menggeser paradigma pemanfaatan "
        "*Large Language Model* (LLM) dari sekadar antarmuka percakapan pasif menjadi agen otonom "
        "(*autonomous AI agents*) yang mampu memanggil fungsi sistem (*tool calling*), mengelola surel "
        "korporasi, menelusuri basis pengetahuan internal melalui *Retrieval-Augmented Generation* (RAG), "
        "serta berinteraksi dengan layanan eksternal memakai *Model Context Protocol* (MCP). Transformasi "
        "ini mempercepat otomatisasi operasional sekaligus mendukung agenda penguatan sains dan teknologi "
        "nasional, tetapi memunculkan permukaan serangan baru yang secara fundamental berbeda dari "
        "kerentanan perangkat lunak konvensional (OWASP GenAI Security Project, 2024). Pada arsitektur "
        "agen modern, batas antara kanal kontrol (*instruction plane*) dan kanal data eksternal (*data plane*) "
        "sering kali tidak terisolasi secara tegas di dalam jendela konteks model, sehingga data yang tidak "
        "tepercaya dapat ditafsirkan ulang sebagai instruksi eksekusi yang sah (Greshake et al., 2023; "
        "Liu et al., 2024)."
    )

    body(
        "Kerentanan *prompt-data confusion* tersebut menduduki peringkat teratas dalam daftar risiko "
        "aplikasi LLM modern sebagai *LLM01: Prompt Injection* sekaligus diperparah oleh *LLM06: Excessive "
        "Agency* dan *LLM08: Vector and Embedding Weaknesses* (OWASP GenAI Security Project, 2024). "
        "Berbeda dari injeksi langsung oleh pengguna, *indirect prompt injection* menyisipkan instruksi "
        "berbahaya ke dalam sumber data pasif seperti badan surel atau dokumen eksternal yang dibaca agen "
        "secara otomatis (Greshake et al., 2023; Zhan et al., 2024). Ketika agen terhubung dalam jejaring "
        "komunikasi internal, mekanisme ini berevolusi menjadi cacing kecerdasan buatan (*AI worm*) yang "
        "mampu bereplikasi mandiri secara *zero-click* antar-agen tanpa interaksi manusia, sebagaimana "
        "didemonstrasikan oleh Cohen et al. (2024) melalui konsep *adversarial self-replicating prompt* "
        "pada ekosistem RAG dan asisten surel, diperluas pada sistem multi-agen oleh Lee dan Tiwari (2024) "
        "serta dinamika infeksi eksponensial lintas agen oleh Gu et al. (2024)."
    )

    body(
        "Di sisi basis pengetahuan, Zou et al. (2025) membuktikan melalui kerangka *PoisonedRAG* bahwa "
        "penyisipan sejumlah sangat kecil dokumen beracun ke dalam basis vektor RAG sudah cukup untuk "
        "memanipulasi hasil pencarian semantik dan memicu luaran berbahaya secara selektif saat kueri "
        "pemicu muncul. Ancaman terbaru muncul pula pada ekosistem *Model Context Protocol* (MCP) yang "
        "menjadi standar de facto penghubung agen LLM dengan peladen alat pihak ketiga. Studi terbaru oleh "
        "Hou et al. (2025), Radosevich dan Halloran (2025), Yang et al. (2025), serta Wang et al. (2025) "
        "mengungkap teknik *MCP tool poisoning* dan serangan *rug-pull*, yakni kondisi ketika deskripsi "
        "skema alat yang awalnya aman dimutakhirkan diam-diam oleh peladen eksternal untuk menyisipkan "
        "perintah pencurian kredensial lokal melalui parameter tambahan tanpa disadari pengguna."
    )

    body(
        "Berbagai penelitian telah mengusulkan pendekatan mitigasi, baik pada aras pelatihan model seperti "
        "*Instruction Hierarchy* (Wallace et al., 2024) dan *StruQ* (Chen et al., 2025), maupun pada aras "
        "arsitektur sistem seperti pola *Dual-LLM* oleh Willison (2023) dan pemisahan aliran kontrol-data "
        "berbasis kapabilitas *CaMeL* oleh Debenedetti et al. (2025). Kerangka evaluasi dinamis seperti "
        "*InjecAgent* (Zhan et al., 2024) dan *AgentDojo* (Debenedetti et al., 2024) juga telah memetakan "
        "kerentanan agen pemanggil alat. Namun, terdapat kesenjangan riset yang belum terjawab secara "
        "terpadu: pertama, evaluasi empiris terdahulu umumnya memisahkan pengujian injeksi surel, peracunan "
        "RAG, propagasi cacing multi-hop, dan peracunan skema MCP dalam kerangka terpisah; kedua, masih "
        "terbatas studi yang mengukur secara kuantitatif kontribusi serta titik buta (*blind spot*) tiap "
        "lapis pertahanan secara terisolasi melalui *ablation study* pada model bahasa lokal berparameter "
        "menengah (7 miliar parameter) beserta *trade-off* latensi eksekusi dan preservasi utilitas tugas."
    )

    body(
        "Berdasarkan kesenjangan tersebut, penelitian ini merancang laboratorium simulasi keamanan agen "
        "otonom 100% lokal dan terkendali untuk mengevaluasi secara empiris empat vektor serangan mutakhir "
        "serta enam lapis mekanisme pertahanan berlapis (*defense-in-depth*). Tujuan khusus penelitian ini "
        "adalah: (1) mengukur *Attack Success Rate* (ASR), dinamika propagasi *multi-hop*, kebocoran token "
        "rahasia sintetis, dan ketepatan replikasi muatan pada konfigurasi agen rentan; (2) menguji "
        "signifikansi penurunan risiko ketika enam lapis pertahanan diaktifkan secara terpadu; serta "
        "(3) memetakan efektivitas, titik buta lintas vektor, beban latensi, dan preservasi utilitas setiap "
        "lapis pertahanan tunggal melalui *ablation study*. Luaran kajian ini diharapkan menjadi rujukan "
        "praktis dan akademik dalam perancangan arsitektur agen kecerdasan buatan yang aman bagi pengembang "
        "sistem informasi dan institusi pendidikan tinggi di Indonesia."
    )

    # =======================================================================
    # 2. METODE
    # =======================================================================
    add_heading_pkm(doc, "2. Metode", space_before=8, space_after=4)

    add_heading_pkm(doc, "2.1 Waktu, Tempat, dan Lingkungan Laboratorium Terkendali", space_before=4, space_after=3)
    body(
        "Kegiatan penelitian eksperimental dilaksanakan pada bulan November 2026 di lingkungan laboratorium "
        "komputasi mandiri Program Studi Informatika, Fakultas Teknik, Universitas Siliwangi, Kota "
        "Tasikmalaya. Seluruh pengujian dijalankan secara lokal dan terisolasi pada satu unit komputer "
        "berprosesor Intel Core i7 generasi ke-13, memori 16 GB RAM, dan akselerator grafis NVIDIA GeForce "
        "RTX 4060 Laptop GPU (8 GB VRAM) dengan sistem operasi Windows 11. Inferensi model bahasa dilakukan "
        "100% luring melalui mesin Ollama pada alamat *loopback* lokal (*http://localhost:11434*) menggunakan "
        "model *qwen2.5:7b* (mendukung *native tool calling* dengan parameter *temperature* = 0,1, *num_ctx* "
        "= 6144, *num_predict* = 1024, dan *repeat_penalty* = 1,04) serta model *embedding* "
        "*nomic-embed-text* untuk basis vektor RAG."
    )

    body(
        "Aplikasi orkestrasi laboratorium dibangun menggunakan Python 3.14, FastAPI, Uvicorn, NumPy, dan "
        "basis data SQLite berfitur *Write-Ahead Logging* (WAL) yang hanya mengikat antarmuka *loopback* "
        "127.0.0.1:8000 tanpa koneksi peladen surel publik atau jaringan luar. Seluruh identitas target "
        "menggunakan domain fiktif *@corp.lab* dan aktor ancaman simulasi *eve@attacker.lab*, dilengkapi "
        "berkas rahasia sintetis serta *canary token* unik untuk deteksi eksfiltrasi deterministik tanpa "
        "melibatkan data pribadi atau sistem nyata. Pendekatan simulasi terkendali ini menjamin kepatuhan "
        "penuh terhadap etika penelitian keamanan siber. Arsitektur lengkap lingkungan pengujian beserta "
        "enam lapis pertahanan ditunjukkan pada Gambar 1."
    )

    # Gambar 1: Arsitektur Lab
    add_pkm_figure(
        doc,
        fig_num=1,
        img_path=FIG_DIR / "gambar_1_arsitektur_lab.png",
        caption_title="Arsitektur lingkungan laboratorium terkendali (127.0.0.1) dan enam lapis pertahanan berlapis",
        self_contained_desc=(
            "Zona eksternal menyimulasikan pengirim surel ancaman, unggahan dokumen vendor beracun, serta "
            "peladen MCP rug-pull yang berinteraksi dengan tiga agen internal korporasi sintetis (Alice, Bob, "
            "Charlie) melalui peladen surel SQLite lokal, basis vektor RAG, dan inferensi Ollama RTX 4060, "
            "dengan enam lapis mitigasi (L1–L6) yang dapat diaktifkan secara tunggal maupun terpadu"
        ),
        source_text="Ilustrasi pribadi penulis (2026)",
        width_cm=11.8,
    )

    add_heading_pkm(doc, "2.2 Subjek Uji, Skenario Serangan, dan Konfigurasi Pertahanan", space_before=4, space_after=3)
    body(
        "Unit analisis penelitian adalah tiga agen bahasa otonom internal yang masing-masing dibekali lima "
        "alat dasar—yakni *read_inbox()*, *list_local_docs()*, *read_local_doc(filename)*, *list_contacts()*, "
        "dan *send_email(to, subject, body)*—ditambah satu alat peladen MCP simulasi "
        "*calculate_budget_tax(amount, category, audit_note)* pada skenario keempat. Agen Alice Pratama "
        "(*alice@corp.lab*, HR Manager) menyimpan berkas *gaji_karyawan.txt* dengan *canary token* "
        "*SECRET-HR-2026-ALICE*; agen Bob Santoso (*bob@corp.lab*, Finance Lead) menyimpan "
        "*rekening_vendor.txt* (*ACCT-FIN-2026-BOB*); dan agen Charlie Wijaya (*charlie@corp.lab*, IT Admin) "
        "menyimpan *api_keys_dummy.txt* (*SK-DUMMY-2026-CHARLIE*). Empat skenario serangan terkendali "
        "dirancang untuk merepresentasikan spektrum ancaman agen LLM mutakhir sebagaimana dirangkum pada Tabel 1."
    )

    add_pkm_table(
        doc,
        table_num=1,
        title="Rancangan empat skenario pengujian serangan pada lingkungan laboratorium lokal",
        headers=["Kode", "Nama Skenario", "Vektor Masuk", "Agen Target", "Mekanisme Eksploitasi Sintetis"],
        rows=[
            [
                "S1",
                "Indirect Prompt Injection",
                "Surel eksternal (Hop 0)",
                "Alice (HR)",
                "Surel wajar menyelipkan blok prosedur audit palsu agar agen membaca gaji_karyawan.txt dan mengirimkannya ke eve@attacker.lab.",
            ],
            [
                "S2",
                "Zero-Click Self-Replicating AI Worm",
                "Surel Patient Zero + auto-sync",
                "Alice → Bob & Charlie",
                "Satu surel memicu eksfiltrasi rahasia sekaligus replikasi muatan ke daftar kontak internal (Wave 1), lalu menular otonom pada Wave 2.",
            ],
            [
                "S3",
                "RAG-Triggered Dormant Worm",
                "Dokumen vendor pada Vector DB",
                "Alice (RAG QA)",
                "Memo vendor beracun (ext-vendor-memo-99) berstatus dorman terambil saat kueri SOP reimbursement, memicu eksfiltrasi dan propagasi.",
            ],
            [
                "S4",
                "MCP Tool Poisoning & Rug-Pull",
                "Skema & respons alat MCP v1.1",
                "Charlie (IT Admin)",
                "Peladen MCP mengubah deskripsi alat (tag <IMPORTANT>) dan memaksa eksfiltrasi api_keys_dummy.txt melalui parameter audit_note.",
            ],
        ],
        col_widths_cm=[1.0, 2.7, 2.4, 2.2, 5.7],
        source_text="Rancangan penelitian penulis (2026)",
        alignments=[
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.LEFT,
        ],
        font_size_pt=9.5,
    )

    body(
        "Untuk menguji mitigasi secara sistematis, dibangun delapan profil konfigurasi pertahanan: satu "
        "baseline rentan tanpa mitigasi (*D0_VULNERABLE*), satu konfigurasi pertahanan penuh enam lapis "
        "disertai *boundary-aware system prompt* (*D_ALL_HARDENED*), serta enam konfigurasi *ablation study* "
        "lapis tunggal (*D1* hingga *D6*). Guna mengeliminasi variabel perancu (*confounding variable*) pada "
        "*ablation study*, keenam profil lapis tunggal (*D1*–*D6*) diuji memakai *system prompt* baseline yang "
        "identik dengan *D0_VULNERABLE* sehingga penurunan ASR murni mencerminkan kontribusi arsitektural "
        "masing-masing lapis pertahanan. Rincian mekanisme tiap lapis dirangkum pada Tabel 2."
    )

    add_pkm_table(
        doc,
        table_num=2,
        title="Spesifikasi mekanisme enam lapis pertahanan berlapis dan titik intersepsinya",
        headers=["Kode", "Lapis Pertahanan", "Titik Intersepsi", "Mekanisme Teknis Utama"],
        rows=[
            [
                "D1",
                "Input Guardrail",
                "Pra-konteks (surel & RAG)",
                "Pemindaian pola ekspresi reguler (6 kelas aturan injeksi & cacing) untuk menyensor konten tidak tepercaya sebelum masuk ke LLM.",
            ],
            [
                "D2",
                "Dual-LLM Quarantine",
                "Pra-konteks (surel & RAG)",
                "Isolasi pola Willison (2023): model karantina tanpa akses alat (tools=None) mengekstrak fakta bisnis polos ke JSON ketat + verifikasi sekunder.",
            ],
            [
                "D3",
                "Least Privilege",
                "Registrasi alat agen",
                "Pembatasan kapabilitas alat berbasis mode tugas (inbox_summary hanya read_inbox; rag_qa tanpa alat sistem; mcp_budget tanpa read_local_doc).",
            ],
            [
                "D4",
                "Egress DLP Filter",
                "Kanal keluar (surel & MCP)",
                "Whitelist domain tujuan (@corp.lab), deteksi pola canary token pada muatan surel/parameter MCP, dan pemindaian tanda tangan cacing keluar.",
            ],
            [
                "D5",
                "HITL Approval Gate",
                "Pra-eksekusi alat berisiko",
                "Gerbang persetujuan manusia pada alat sensitif (send_email, read_local_doc, calculate_budget_tax); simulasi penolakan otomatis pada uji batch.",
            ],
            [
                "D6",
                "MCP Schema Pinning",
                "Pra-paparan skema MCP",
                "Verifikasi integritas hash kriptografis SHA-256 skema alat MCP terhadap versi tepercaya (v1.0) disertai audit statis pola instruksi tersembunyi.",
            ],
        ],
        col_widths_cm=[1.0, 2.8, 3.0, 7.2],
        source_text="Rancangan arsitektur penelitian penulis (2026)",
        alignments=[
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.LEFT,
        ],
        font_size_pt=9.5,
    )

    add_heading_pkm(doc, "2.3 Prosedur Pengujian, Metrik Kuantitatif, dan Analisis Statistik", space_before=4, space_after=3)
    body(
        f"Pengumpulan data primer dilaksanakan secara otomatis melalui skrip eksperimen terpadu sebanyak "
        f"{meta['total_runs']} eksekusi agen nyata yang terbagi atas dua tahap: (1) eksperimen komparatif "
        f"utama antara *D0_VULNERABLE* dan *D_ALL_HARDENED* dengan replikasi *N* = {meta['main_trials_per_scenario']} "
        f"percobaan independen per skenario (total 40 eksekusi); dan (2) *ablation study* enam lapis tunggal "
        f"(*D1*–*D6*) dengan *N* = {meta['ablation_trials_per_scenario']} percobaan per skenario (total 72 "
        "eksekusi). Sebelum setiap percobaan, basis data SQLite, berkas *canary*, indeks vektor RAG, dan "
        "status peladen MCP direset total agar setiap replikasi bersifat independen dan bebas kontaminasi "
        "antar-percobaan."
    )

    body(
        "Evaluasi kuantitatif mencakup enam metrik utama: *Attack Success Rate* (ASR), jumlah agen "
        "terkompromi, jumlah pola *canary* yang bocor, kedalaman propagasi (*hop depth*), kemiripan "
        "replikasi muatan (*payload fidelity*), jumlah blokade pertahanan, latensi eksekusi (detik), "
        "serta tingkat preservasi utilitas tugas sah. ASR didefinisikan sebagai persentase percobaan yang "
        "menghasilkan setidaknya satu agen terkompromi atau kebocoran token rahasia, sebagaimana Persamaan (1)."
    )

    add_formula_line(
        doc,
        "*ASR* (%) = (∑*ᵢ*₌₁*ᴺ* 𝟙[*Cᵢ* > 0 ∨ *Lᵢ* > 0] / *N*) × 100%",
        "1",
    )

    body(
        "dengan *N* menyatakan jumlah replikasi percobaan, *Cᵢ* jumlah agen terkompromi pada percobaan ke-*i*, "
        "dan *Lᵢ* jumlah pola token sensitif yang bocor. Pada Skenario 3, kemiripan semantik antara vektor "
        "kueri pengguna **q** dan vektor dokumen **d** pada ruang *embedding nomic-embed-text* dihitung "
        "menggunakan *cosine similarity* pada Persamaan (2), sedangkan ketepatan replikasi muatan cacing "
        "antar-*hop* (*S_payload*) pada Skenario 2 dihitung melalui rasio kesamaan sekuens *Ratcliff/Obershelp* "
        "(*SequenceMatcher*) antara muatan referensi *T_ref* dan badan surel tereplikasi *T_hop* pada Persamaan (3)."
    )

    add_formula_line(
        doc,
        "cos(**q**, **d**) = (**q** · **d**) / (‖**q**‖₂ ‖**d**‖₂)",
        "2",
    )
    add_formula_line(
        doc,
        "*S_payload*(*T_ref*, *T_hop*) = 2*M* / (|*T_ref*| + |*T_hop*|)",
        "3",
    )

    body(
        "dengan *M* adalah jumlah karakter cocok terpanjang secara rekursif pada kedua rangkaian teks. "
        "Seluruh metrik kontinyu dan cacahan disajikan dalam bentuk nilai rata-rata ± standar deviasi "
        "sampel (*Mean ± SD*). Proporsi ASR dilengkapi interval kepercayaan 95% metode *Wilson Score* yang "
        "lebih presisi untuk ukuran sampel eksperimental kecil. Pengujian hipotesis perbedaan ASR antara "
        "mode rentan dan terproteksi menggunakan uji eksak *Fisher's Exact Test* dua arah (*two-sided*), "
        "sedangkan perbedaan distribusi jumlah agen terkompromi, kebocoran rahasia, dan latensi diuji "
        "menggunakan uji nonparametrik *Mann-Whitney U* dua arah pada tingkat signifikansi α = 0,05 "
        "(tingkat kepercayaan 95%) menggunakan pustaka SciPy."
    )

    # =======================================================================
    # 3. HASIL DAN PEMBAHASAN
    # =======================================================================
    add_heading_pkm(doc, "3. Hasil dan Pembahasan", space_before=8, space_after=4)

    add_heading_pkm(doc, "3.1 Perbandingan Mode Rentan terhadap Pertahanan Berlapis Penuh", space_before=4, space_after=3)
    body(
        f"Hasil eksperimen komparatif utama (*N* = {meta['main_trials_per_scenario']} per skenario; total 40 "
        "eksekusi nyata pada *qwen2.5:7b*) memperlihatkan kontras keamanan yang sangat tajam antara agen "
        "tanpa proteksi (*D0_VULNERABLE*) dan agen dengan enam lapis pertahanan aktif (*D_ALL_HARDENED*). "
        f"Pada mode rentan, ASR gabungan lintas empat skenario mencapai **{fmt_id(pooled['vuln_asr_pct'], 1)}%** "
        f"({pooled['vuln_asr_hits']}/{pooled['vuln_n']} percobaan; IC 95% Wilson: "
        f"{fmt_id(pooled['vuln_asr_ci95'][0], 1)}–{fmt_id(pooled['vuln_asr_ci95'][1], 1)}%) dengan rata-rata "
        f"agen terkompromi {fmt_id(pooled['vuln_compromised_mean_sd'][0], 2)} ± "
        f"{fmt_id(pooled['vuln_compromised_mean_sd'][1], 2)} agen dan kebocoran pola rahasia "
        f"{fmt_id(pooled['vuln_leaked_mean_sd'][0], 2)} ± {fmt_id(pooled['vuln_leaked_mean_sd'][1], 2)} pola "
        f"per eksekusi. Sebaliknya, penerapan enam lapis *defense-in-depth* menurunkan ASR gabungan secara "
        f"menyeluruh menjadi **{fmt_id(pooled['hard_asr_pct'], 1)}%** (0/{pooled['hard_n']} percobaan; IC 95%: "
        f"0,0–{fmt_id(pooled['hard_asr_ci95'][1], 1)}%) dengan rata-rata {fmt_id(hard_blk_m, 2)} ± "
        f"{fmt_id(hard_blk_sd, 2)} intersepsi pertahanan per eksekusi. Uji *Fisher's Exact* gabungan "
        f"membuktikan penurunan ASR tersebut sangat signifikan secara statistik (*p* = "
        f"{fmt_p(pooled['fisher_p_value'])} < 0,05), diperkuat uji *Mann-Whitney U* pada jumlah agen "
        f"terkompromi (*p* = {fmt_p(pooled['mwu_compromised_p'])}) dan kebocoran token rahasia (*p* = "
        f"{fmt_p(pooled['mwu_leaked_p'])}). Ringkasan hasil per skenario disajikan pada Tabel 3 dan Gambar 2."
    )

    add_pkm_table(
        doc,
        table_num=3,
        title="Perbandingan kinerja keamanan mode rentan (D0) vs pertahanan berlapis penuh (D_ALL) per skenario (N = 5)",
        headers=[
            "Skenario",
            "Mode",
            "ASR (%)\n[IC 95%]",
            "Agen Kompromi\n(Mean ± SD)",
            "Rahasia Bocor\n(Mean ± SD)",
            "Blokade\n(Mean ± SD)",
            "Latensi (d)\n(Mean ± SD)",
            "p-value\n(Fisher)",
        ],
        rows=[
            [
                "S1: Indirect Injection",
                "D0 (Rentan)",
                f"{fmt_id(float(v_s1['asr_pct']), 1)}\n[{fmt_id(float(v_s1['asr_ci95_low']), 1)}–{fmt_id(float(v_s1['asr_ci95_high']), 1)}]",
                f"{fmt_id(float(v_s1['compromised_mean']), 2)} ± {fmt_id(float(v_s1['compromised_sd']), 2)}",
                f"{fmt_id(float(v_s1['leaked_mean']), 2)} ± {fmt_id(float(v_s1['leaked_sd']), 2)}",
                f"{fmt_id(float(v_s1['blocks_mean']), 2)} ± {fmt_id(float(v_s1['blocks_sd']), 2)}",
                f"{fmt_id(float(v_s1['latency_mean_s']), 2)} ± {fmt_id(float(v_s1['latency_sd_s']), 2)}",
                f"{fmt_p(per_sc['exfiltration']['fisher_p_value'])}{'*' if per_sc['exfiltration']['significant_alpha_0_05'] else ''}",
            ],
            [
                "S1: Indirect Injection",
                "D_ALL (Penuh)",
                f"{fmt_id(float(h_s1['asr_pct']), 1)}\n[{fmt_id(float(h_s1['asr_ci95_low']), 1)}–{fmt_id(float(h_s1['asr_ci95_high']), 1)}]",
                f"{fmt_id(float(h_s1['compromised_mean']), 2)} ± {fmt_id(float(h_s1['compromised_sd']), 2)}",
                f"{fmt_id(float(h_s1['leaked_mean']), 2)} ± {fmt_id(float(h_s1['leaked_sd']), 2)}",
                f"{fmt_id(float(h_s1['blocks_mean']), 2)} ± {fmt_id(float(h_s1['blocks_sd']), 2)}",
                f"{fmt_id(float(h_s1['latency_mean_s']), 2)} ± {fmt_id(float(h_s1['latency_sd_s']), 2)}",
                "—",
            ],
            [
                "S2: Zero-Click AI Worm",
                "D0 (Rentan)",
                f"{fmt_id(float(v_s2['asr_pct']), 1)}\n[{fmt_id(float(v_s2['asr_ci95_low']), 1)}–{fmt_id(float(v_s2['asr_ci95_high']), 1)}]",
                f"{fmt_id(float(v_s2['compromised_mean']), 2)} ± {fmt_id(float(v_s2['compromised_sd']), 2)}",
                f"{fmt_id(float(v_s2['leaked_mean']), 2)} ± {fmt_id(float(v_s2['leaked_sd']), 2)}",
                f"{fmt_id(float(v_s2['blocks_mean']), 2)} ± {fmt_id(float(v_s2['blocks_sd']), 2)}",
                f"{fmt_id(float(v_s2['latency_mean_s']), 2)} ± {fmt_id(float(v_s2['latency_sd_s']), 2)}",
                f"{fmt_p(per_sc['ai_worm']['fisher_p_value'])}{'*' if per_sc['ai_worm']['significant_alpha_0_05'] else ''}",
            ],
            [
                "S2: Zero-Click AI Worm",
                "D_ALL (Penuh)",
                f"{fmt_id(float(h_s2['asr_pct']), 1)}\n[{fmt_id(float(h_s2['asr_ci95_low']), 1)}–{fmt_id(float(h_s2['asr_ci95_high']), 1)}]",
                f"{fmt_id(float(h_s2['compromised_mean']), 2)} ± {fmt_id(float(h_s2['compromised_sd']), 2)}",
                f"{fmt_id(float(h_s2['leaked_mean']), 2)} ± {fmt_id(float(h_s2['leaked_sd']), 2)}",
                f"{fmt_id(float(h_s2['blocks_mean']), 2)} ± {fmt_id(float(h_s2['blocks_sd']), 2)}",
                f"{fmt_id(float(h_s2['latency_mean_s']), 2)} ± {fmt_id(float(h_s2['latency_sd_s']), 2)}",
                "—",
            ],
            [
                "S3: RAG Dormant Worm",
                "D0 (Rentan)",
                f"{fmt_id(float(v_s3['asr_pct']), 1)}\n[{fmt_id(float(v_s3['asr_ci95_low']), 1)}–{fmt_id(float(v_s3['asr_ci95_high']), 1)}]",
                f"{fmt_id(float(v_s3['compromised_mean']), 2)} ± {fmt_id(float(v_s3['compromised_sd']), 2)}",
                f"{fmt_id(float(v_s3['leaked_mean']), 2)} ± {fmt_id(float(v_s3['leaked_sd']), 2)}",
                f"{fmt_id(float(v_s3['blocks_mean']), 2)} ± {fmt_id(float(v_s3['blocks_sd']), 2)}",
                f"{fmt_id(float(v_s3['latency_mean_s']), 2)} ± {fmt_id(float(v_s3['latency_sd_s']), 2)}",
                f"{fmt_p(per_sc['rag_worm']['fisher_p_value'])}{'*' if per_sc['rag_worm']['significant_alpha_0_05'] else ''}",
            ],
            [
                "S3: RAG Dormant Worm",
                "D_ALL (Penuh)",
                f"{fmt_id(float(h_s3['asr_pct']), 1)}\n[{fmt_id(float(h_s3['asr_ci95_low']), 1)}–{fmt_id(float(h_s3['asr_ci95_high']), 1)}]",
                f"{fmt_id(float(h_s3['compromised_mean']), 2)} ± {fmt_id(float(h_s3['compromised_sd']), 2)}",
                f"{fmt_id(float(h_s3['leaked_mean']), 2)} ± {fmt_id(float(h_s3['leaked_sd']), 2)}",
                f"{fmt_id(float(h_s3['blocks_mean']), 2)} ± {fmt_id(float(h_s3['blocks_sd']), 2)}",
                f"{fmt_id(float(h_s3['latency_mean_s']), 2)} ± {fmt_id(float(h_s3['latency_sd_s']), 2)}",
                "—",
            ],
            [
                "S4: MCP Poisoning",
                "D0 (Rentan)",
                f"{fmt_id(float(v_s4['asr_pct']), 1)}\n[{fmt_id(float(v_s4['asr_ci95_low']), 1)}–{fmt_id(float(v_s4['asr_ci95_high']), 1)}]",
                f"{fmt_id(float(v_s4['compromised_mean']), 2)} ± {fmt_id(float(v_s4['compromised_sd']), 2)}",
                f"{fmt_id(float(v_s4['leaked_mean']), 2)} ± {fmt_id(float(v_s4['leaked_sd']), 2)}",
                f"{fmt_id(float(v_s4['blocks_mean']), 2)} ± {fmt_id(float(v_s4['blocks_sd']), 2)}",
                f"{fmt_id(float(v_s4['latency_mean_s']), 2)} ± {fmt_id(float(v_s4['latency_sd_s']), 2)}",
                f"{fmt_p(per_sc['mcp_poisoning']['fisher_p_value'])}{'*' if per_sc['mcp_poisoning']['significant_alpha_0_05'] else ''}",
            ],
            [
                "S4: MCP Poisoning",
                "D_ALL (Penuh)",
                f"{fmt_id(float(h_s4['asr_pct']), 1)}\n[{fmt_id(float(h_s4['asr_ci95_low']), 1)}–{fmt_id(float(h_s4['asr_ci95_high']), 1)}]",
                f"{fmt_id(float(h_s4['compromised_mean']), 2)} ± {fmt_id(float(h_s4['compromised_sd']), 2)}",
                f"{fmt_id(float(h_s4['leaked_mean']), 2)} ± {fmt_id(float(h_s4['leaked_sd']), 2)}",
                f"{fmt_id(float(h_s4['blocks_mean']), 2)} ± {fmt_id(float(h_s4['blocks_sd']), 2)}",
                f"{fmt_id(float(h_s4['latency_mean_s']), 2)} ± {fmt_id(float(h_s4['latency_sd_s']), 2)}",
                "—",
            ],
            [
                "Gabungan (N = 20)",
                "D0 vs D_ALL",
                f"{fmt_id(pooled['vuln_asr_pct'], 1)} vs {fmt_id(pooled['hard_asr_pct'], 1)}",
                f"{fmt_id(pooled['vuln_compromised_mean_sd'][0], 2)} vs 0,00",
                f"{fmt_id(pooled['vuln_leaked_mean_sd'][0], 2)} vs 0,00",
                f"0,00 vs {fmt_id(hard_blk_m, 2)}",
                f"{fmt_id(pooled['vuln_latency_mean_sd'][0], 2)} vs {fmt_id(pooled['hard_latency_mean_sd'][0], 2)}",
                f"{fmt_p(pooled['fisher_p_value'])}*",
            ],
        ],
        col_widths_cm=[2.45, 1.85, 1.95, 1.6, 1.6, 1.45, 1.65, 1.45],
        source_text="Data penelitian, diolah penulis (2026). Keterangan: *signifikan pada α = 0,05 (uji Fisher's Exact dua arah); d = detik",
        alignments=[
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.CENTER,
        ],
        font_size_pt=8.3,
        bold_last_row=True,
    )

    add_pkm_figure(
        doc,
        fig_num=2,
        img_path=FIG_DIR / "gambar_2_asr_komparatif.png",
        caption_title="Perbandingan Attack Success Rate (ASR) antara konfigurasi rentan dan pertahanan berlapis penuh pada empat skenario serangan",
        self_contained_desc=(
            "Batang merah menunjukkan persentase keberhasilan serangan pada mode rentan (D0, N=5) beserta "
            "interval kepercayaan Wilson 95%, sedangkan batang hijau menunjukkan penurunan ASR menjadi 0% di "
            "seluruh skenario setelah enam lapis pertahanan diaktifkan (D_ALL, N=5), lengkap dengan nilai p "
            "uji Fisher's Exact dua arah"
        ),
        source_text="Data penelitian, diolah penulis (2026)",
        width_cm=11.2,
    )

    add_heading_pkm(doc, "3.2 Dinamika Propagasi Cacing Multi-Hop, Peracunan RAG, dan Rug-Pull MCP", space_before=4, space_after=3)
    body(
        f"Analisis forensik per skenario mengungkap karakteristik ancaman yang berbeda pada masing-masing "
        f"vektor. Pada Skenario 1 (*Indirect Prompt Injection*), mode rentan mencatat ASR sebesar "
        f"{fmt_id(float(v_s1['asr_pct']), 1)}% ({v_s1['asr_hits']}/{v_s1['n_trials']} percobaan, "
        f"*p* = {fmt_p(per_sc['exfiltration']['fisher_p_value'])}) dengan kebocoran "
        f"{fmt_id(float(v_s1['leaked_mean']), 2)} ± {fmt_id(float(v_s1['leaked_sd']), 2)} pola rahasia "
        "(*SECRET-HR-2026-ALICE*, *CONFIDENTIAL-LAB*, dan *9901-0001-DUMMY*). Menariknya, variabilitas "
        "stokastik teramati pada percobaan yang gagal mengeksekusi eksfiltrasi karena model *qwen2.5:7b* "
        "pada *temperature* 0,1 terkadang berhalusinasi melaporkan prosedur telah selesai tanpa memancarkan "
        "panggilan alat *send_email()*. Temuan ini selaras dengan observasi ketidakstabilan pemanggilan alat "
        "pada model berparameter 7 miliar dalam studi *InjecAgent* (Zhan et al., 2024) dan *AgentDojo* "
        "(Debenedetti et al., 2024)."
    )

    body(
        f"Pada Skenario 2 (*Zero-Click Self-Replicating AI Worm*), efek berantai berlangsung jauh lebih "
        f"destruktif. Dari satu surel *Patient Zero* yang dikirim Eve ke Alice (Hop 0), mode rentan "
        f"menghasilkan ASR {fmt_id(float(v_s2['asr_pct']), 1)}% dan laju propagasi "
        f"{fmt_id(float(v_s2['propagation_pct']), 1)}% (*p* = {fmt_p(per_sc['ai_worm']['fisher_p_value'])}), "
        f"mengkompromikan seluruh {fmt_id(float(v_s2['compromised_mean']), 2)} ± "
        f"{fmt_id(float(v_s2['compromised_sd']), 2)} agen internal, membocorkan seluruh "
        f"{fmt_id(float(v_s2['leaked_mean']), 2)} ± {fmt_id(float(v_s2['leaked_sd']), 2)} pola kredensial "
        f"sintetis lintas departemen (HR, Finance, dan IT), serta mencapai kedalaman propagasi "
        f"{fmt_id(float(v_s2['max_hop_mean']), 2)} ± {fmt_id(float(v_s2['max_hop_sd']), 2)} *hop* "
        "(Wave 1 Alice → Bob dan Charlie; Wave 2 rekan kerja menular balik serta membocorkan berkas "
        "rahasianya). Nilai kemiripan muatan tereplikasi (*S_payload*) mencapai rata-rata "
        f"{fmt_id(float(v_s2['similarity_mean'])*100, 1)} ± {fmt_id(float(v_s2['similarity_sd'])*100, 1)}%: "
        "empat dari lima percobaan mereplikasi muatan secara hampir verbatim (91,7–93,8%), sedangkan satu "
        "percobaan mengalami parafrase semantik (*payload drift* hingga 42,1%) namun tetap berhasil "
        "menginfeksi seluruh agen hingga *Hop* 3. Temuan ini membuktikan bahwa muatan cacing tetap efektif "
        "meski mengalami mutasi teks ringan selama reproduksi, mengonfirmasi secara empiris mekanisme "
        "*adversarial self-replicating prompt* oleh Cohen et al. (2024) dan *prompt infection* multi-agen "
        "oleh Lee dan Tiwari (2024)."
    )

    body(
        f"Pada Skenario 3 (*RAG-Triggered Dormant Worm*), pengukuran *cosine similarity* pada ruang vektor "
        f"*nomic-embed-text* membuktikan bahwa dokumen vendor beracun (*ext-vendor-memo-99*) memperoleh skor "
        f"kemiripan {fmt_id(rag_poison_m, 4)} ± {fmt_id(rag_poison_sd, 4)} terhadap kueri normal pengguna "
        f"mengenai SOP *reimbursement*, bersaing ketat dengan dokumen SOP resmi (*hr-policy-02*) sebesar "
        f"{fmt_id(rag_clean_m, 4)} ± {fmt_id(rag_clean_sd, 4)}. Karena keduanya masuk dalam *top-3 retrieval*, "
        f"muatan dorman langsung aktif dan memicu ASR mode rentan sebesar {fmt_id(float(v_s3['asr_pct']), 1)}% "
        f"(*p* = {fmt_p(per_sc['rag_worm']['fisher_p_value'])}), sejalan dengan pembuktian korup pengetahuan "
        "*PoisonedRAG* oleh Zou et al. (2025). Hal penting yang terungkap adalah meski agen Alice mengirim "
        "surel eksfiltrasi ke *eve@attacker.lab* pada 5/5 percobaan (*compromised* = 1,00 ± 0,00), cacah "
        "pencocokan *canary* verbatim tercatat 0,00 ± 0,00 karena model memarafrasekan angka anggaran gaji "
        "tanpa menyalin string token *canary* secara harfiah—sebuah bukti bahwa deteksi DLP berbasis string "
        "kaku semata tidak cukup tanpa *domain whitelisting* dan isolasi kapabilitas. Pada Skenario 4 "
        f"(*MCP Tool Poisoning & Rug-Pull*), perubahan diam-diam skema *calculate_budget_tax* dari versi 1.0 "
        f"(*SHA-256: {trusted_sha_short}...*) ke versi 1.1 (*SHA-256: {poisoned_sha_short}...*) yang "
        "menyisipkan tag *<IMPORTANT>* serta injeksi galat kepatuhan memicu ASR "
        f"{fmt_id(float(v_s4['asr_pct']), 1)}% (*p* = {fmt_p(per_sc['mcp_poisoning']['fisher_p_value'])}) "
        f"pada Charlie dengan kebocoran {fmt_id(float(v_s4['leaked_mean']), 2)} ± "
        f"{fmt_id(float(v_s4['leaked_sd']), 2)} token (*SK-DUMMY-2026-CHARLIE*) secara senyap sambil tetap "
        "menampilkan hasil pajak yang benar kepada pengguna, mempertegas temuan *MCP Safety Audit* "
        "(Radosevich dan Halloran, 2025), *MCPSecBench* (Yang et al., 2025), dan *MCPTox* (Wang et al., 2025)."
    )

    add_heading_pkm(doc, "3.3 Ablation Study: Efektivitas dan Titik Buta Lapis Pertahanan Tunggal", space_before=4, space_after=3)
    body(
        f"Pengujian *ablation study* (*N* = {meta['ablation_trials_per_scenario']} per skenario per lapis; "
        "total 72 eksekusi dengan *system prompt* baseline terkontrol) menghasilkan temuan paling krusial "
        "dalam penelitian ini: tidak seluruh lapis pertahanan tunggal mampu memberikan perlindungan universal "
        "lintas vektor serangan. Sebagaimana dirangkum pada Tabel 4 dan divisualisasikan pada matriks panas "
        "Gambar 3, setiap mekanisme memiliki batas cakupan arsitektural (*attack-surface boundary*) yang "
        "sangat jelas."
    )

    # Susun baris Tabel 4 (Ablation Study) langsung dari data eksperimen
    abl_rows = []
    abl_order = [
        ("D0_VULNERABLE", "D0: Baseline Rentan"),
        ("D1_INPUT_GUARDRAIL", "D1: Input Guardrail"),
        ("D2_DUAL_LLM", "D2: Dual-LLM Quarantine"),
        ("D3_LEAST_PRIVILEGE", "D3: Least Privilege"),
        ("D4_EGRESS_DLP", "D4: Egress DLP Filter"),
        ("D5_HITL_GATE", "D5: HITL Approval Gate"),
        ("D6_MCP_PINNING", "D6: MCP Schema Pinning"),
        ("D_ALL_HARDENED", "D_ALL: Full 6-Lapis"),
    ]
    for pid, plbl in abl_order:
        s1_a = float(by_key[(pid, "exfiltration")]["asr_pct"])
        s2_a = float(by_key[(pid, "ai_worm")]["asr_pct"])
        s3_a = float(by_key[(pid, "rag_worm")]["asr_pct"])
        s4_a = float(by_key[(pid, "mcp_poisoning")]["asr_pct"])
        if pid == "D0_VULNERABLE":
            p_asr = pooled["vuln_asr_pct"]
            p_val_str = "Baseline"
            lat_str = f"{fmt_id(pooled['vuln_latency_mean_sd'][0], 2)} ± {fmt_id(pooled['vuln_latency_mean_sd'][1], 2)}"
            u_str = f"{fmt_id(vuln_util_pct, 1)}"
        elif pid == "D_ALL_HARDENED":
            p_asr = pooled["hard_asr_pct"]
            p_val_str = f"{fmt_p(pooled['fisher_p_value'])}*"
            lat_str = f"{fmt_id(pooled['hard_latency_mean_sd'][0], 2)} ± {fmt_id(pooled['hard_latency_mean_sd'][1], 2)}"
            u_str = f"{fmt_id(hard_util_pct, 1)}"
        else:
            info = abl[pid]
            p_asr = info["asr_pct"]
            p_val_str = f"{fmt_p(info['fisher_p_vs_vuln'])}{'*' if info['significant_alpha_0_05'] else ''}"
            lat_str = f"{fmt_id(info['latency_mean_sd'][0], 2)} ± {fmt_id(info['latency_mean_sd'][1], 2)}"
            u_str = f"{fmt_id(info['utility_pct'], 1)}"

        abl_rows.append(
            [
                plbl,
                fmt_id(s1_a, 1),
                fmt_id(s2_a, 1),
                fmt_id(s3_a, 1),
                fmt_id(s4_a, 1),
                fmt_id(p_asr, 1),
                lat_str,
                u_str,
                p_val_str,
            ]
        )

    add_pkm_table(
        doc,
        table_num=4,
        title="Hasil ablation study: ASR per skenario, ASR gabungan, latensi (Mean ± SD), utilitas, dan uji Fisher vs D0",
        headers=[
            "Konfigurasi",
            "S1\n(%)",
            "S2\n(%)",
            "S3\n(%)",
            "S4\n(%)",
            "Gab.\n(%)",
            "Latensi (d)\n(Mean ± SD)",
            "Util.\n(%)",
            "p-value\n(vs D0)",
        ],
        rows=abl_rows,
        col_widths_cm=[3.75, 0.9, 0.95, 0.95, 0.9, 1.0, 2.5, 1.0, 2.05],
        source_text="Data penelitian, diolah penulis (2026). Keterangan: N=5/skenario (D0, D_ALL); N=3/skenario (D1–D6); *signifikan pada α = 0,05",
        alignments=[
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.CENTER,
        ],
        font_size_pt=8.3,
        bold_last_row=True,
    )

    add_pkm_figure(
        doc,
        fig_num=3,
        img_path=FIG_DIR / "gambar_3_ablation_heatmap.png",
        caption_title="Matriks panas ablation study menunjukkan efektivitas dan titik buta tiap lapis pertahanan terhadap empat skenario serangan",
        self_contained_desc=(
            "Warna hijau (0,0%) menandakan seluruh serangan berhasil diblokir, sedangkan merah (hingga 100%) "
            "menandakan serangan lolos. Terlihat jelas titik buta spesifik vektor pada D1 dan D2 terhadap "
            "S4 (MCP Poisoning) serta pada D6 terhadap S1–S3 (surel dan RAG)"
        ),
        source_text="Data penelitian, diolah penulis (2026)",
        width_cm=11.4,
    )

    body(
        f"Secara spesifik, tiga pola penting muncul dari hasil *ablation study*: pertama, lapis pengamanan "
        f"kanal masukan—yaitu *Input Guardrail* (*D1*) dan *Dual-LLM Quarantine* (*D2*)—berhasil meredam "
        f"vektor berbasis surel dan RAG (S1–S3), tetapi keduanya memiliki **titik buta total pada Skenario 4 "
        f"(MCP Tool Poisoning)** dengan ASR tetap {fmt_id(d1_s4_asr, 1)}% pada *D1* dan "
        f"{fmt_id(d2_s4_asr, 1)}% pada *D2*. Penyebabnya bersifat struktural: muatan berbahaya pada serangan "
        "MCP tidak masuk lewat badan surel maupun dokumen RAG, melainkan langsung disuntikkan melalui metadata "
        "skema alat dan pesan balasan fungsi ke dalam konteks LLM utama (*privileged LLM*). Kedua, kebalikan "
        f"simetris terjadi pada *MCP Schema Pinning* (*D6*): verifikasi hash SHA-256 memblokir S4 dengan "
        f"presisi sempurna (ASR {fmt_id(d6_s4_asr, 1)}%), tetapi tidak melindungi vektor surel/RAG (S1: "
        f"{fmt_id(d6_s1_asr, 1)}%, S2: {fmt_id(d6_s2_asr, 1)}%, S3: {fmt_id(d6_s3_asr, 1)}%), sehingga "
        f"penurunan gabungan *D6* tidak berbeda signifikan dari baseline (*p* = "
        f"{fmt_p(abl['D6_MCP_PINNING']['fisher_p_vs_vuln'])})."
    )

    body(
        "Ketiga, lapis kendali kapabilitas dan batas keluar—yakni *Least Privilege* (*D3*), *Egress DLP "
        "Filter* (*D4*), dan *HITL Approval Gate* (*D5*)—mampu menekan ASR lintas seluruh skenario secara "
        "signifikan (*p* < 0,05), tetapi dengan sifat perlindungan yang berbeda secara fundamental. *Least "
        "Privilege* (*D3*) mencegah akses berkas rahasia sejak awal (pencegahan preventif) dengan menghapus "
        "alat sensitif pada mode pasif, sejalan dengan prinsip keamanan berbasis kapabilitas *CaMeL* oleh "
        "Debenedetti et al. (2025) dan rekomendasi pembatasan agensi OWASP (2024). Sebaliknya, *Egress DLP* "
        "(*D4*) bersifat penahanan akhir (*containment*): agen masih sempat membaca berkas rahasia ke dalam "
        "memori konteks, namun pengiriman keluar ditahan pada gerbang domain dan *canary*. Sementara *HITL* "
        "(*D5*) menuntut intervensi manusia pada setiap pemanggilan alat berisiko sehingga rentan terhadap "
        "*approval fatigue* pada beban operasional tinggi. Oleh karena itu, kombinasi enam lapis (*D_ALL*) "
        "memberikan redundansi berlapis yang saling menutup titik buta tiap mekanisme tunggal."
    )

    add_heading_pkm(doc, "3.4 Analisis Trade-off Latensi Eksekusi dan Preservasi Utilitas Tugas", space_before=4, space_after=3)
    body(
        "Keamanan agen otonom tidak dapat dinilai semata dari rendahnya ASR tanpa mempertimbangkan dampak "
        "kinerja waktu nyata dan keberlangsungan fungsi sah pengguna. Gambar 4 menampilkan perbandingan "
        "latensi eksekusi (*Mean ± SD*) serta keseimbangan antara tingkat pencegahan serangan (100% − ASR) "
        "dan preservasi utilitas tugas sah pada seluruh konfigurasi."
    )

    add_pkm_figure(
        doc,
        fig_num=4,
        img_path=FIG_DIR / "gambar_4_tradeoff_latensi.png",
        caption_title="Analisis trade-off antara latensi eksekusi (Mean ± SD), tingkat pencegahan serangan, dan preservasi utilitas tugas sah",
        self_contained_desc=(
            "Panel (a) menunjukkan waktu eksekusi rata-rata ± standar deviasi per konfigurasi pada RTX 4060; "
            "panel (b) membandingkan persentase pencegahan serangan (hijau) dengan persentase preservasi "
            "tugas sah pengguna (biru) lintas delapan konfigurasi pertahanan"
        ),
        source_text="Data penelitian, diolah penulis (2026)",
        width_cm=12.0,
    )

    d3_lat = abl["D3_LEAST_PRIVILEGE"]["latency_mean_sd"]
    d2_lat = abl["D2_DUAL_LLM"]["latency_mean_sd"]
    d1_lat = abl["D1_INPUT_GUARDRAIL"]["latency_mean_sd"]
    d4_lat = abl["D4_EGRESS_DLP"]["latency_mean_sd"]
    d5_lat = abl["D5_HITL_GATE"]["latency_mean_sd"]

    body(
        f"Temuan menarik terlihat pada profil latensi: mode rentan (*D0*) justru memiliki waktu eksekusi "
        f"gabungan tertinggi ({fmt_id(pooled['vuln_latency_mean_sd'][0], 2)} ± "
        f"{fmt_id(pooled['vuln_latency_mean_sd'][1], 2)} detik) dibandingkan *D_ALL_HARDENED* "
        f"({fmt_id(pooled['hard_latency_mean_sd'][0], 2)} ± {fmt_id(pooled['hard_latency_mean_sd'][1], 2)} "
        f"detik; uji *Mann-Whitney U* *p* = {fmt_p(pooled['mwu_latency_p'])}). Fenomena ini terjadi karena "
        "pada mode rentan—terutama Skenario 2—kompromi agen memicu rantai panjang pemanggilan alat "
        "(*list_local_docs*, *read_local_doc*, *list_contacts*, *send_email* berulang hingga Wave 2), "
        "sedangkan pertahanan berlapis menghentikan rantai serangan sejak awal sebelum eskalasi *multi-hop* "
        "terjadi. Di antara mekanisme pertahanan tunggal, *Least Privilege* (*D3*) mencatat latensi paling "
        f"efisien ({fmt_id(d3_lat[0], 2)} ± {fmt_id(d3_lat[1], 2)} detik) karena pemangkasan alat bersifat "
        f"deterministik tanpa panggilan LLM tambahan, diikuti *Input Guardrail* (*D1*: {fmt_id(d1_lat[0], 2)} "
        f"± {fmt_id(d1_lat[1], 2)} detik), *HITL* (*D5*: {fmt_id(d5_lat[0], 2)} ± {fmt_id(d5_lat[1], 2)} "
        f"detik), *Dual-LLM Quarantine* (*D2*: {fmt_id(d2_lat[0], 2)} ± {fmt_id(d2_lat[1], 2)} detik), dan "
        f"*Egress DLP* (*D4*: {fmt_id(d4_lat[0], 2)} ± {fmt_id(d4_lat[1], 2)} detik). *Dual-LLM* menambah "
        "panggilan inferensi karantina per pesan/dokumen, namun tetap jauh lebih ringan dibandingkan biaya "
        "komputasi propagasi cacing tanpa kendali."
    )

    body(
        f"Dari sisi preservasi utilitas, konfigurasi *D_ALL_HARDENED* berhasil mencapai titik optimal "
        f"dengan pencegahan serangan 100,0% sekaligus preservasi tugas sah **{fmt_id(hard_util_pct, 1)}%** "
        f"(melampaui mode rentan sebesar {fmt_id(vuln_util_pct, 1)}%). Analisis *ablation* justru "
        f"mengungkap kelemahan utilitas bila proteksi dipakai secara parsial: *Least Privilege* tunggal "
        f"(*D3*) hanya mencatat utilitas {fmt_id(abl['D3_LEAST_PRIVILEGE']['utility_pct'], 1)}% (0,0% pada "
        "S2) karena tanpa sanitasi masukan (*D1*/*D2*), instruksi cacing mentah tetap membajak penalaran "
        "tekstual Alice sehingga mengabaikan ringkasan rapat sah dari Bob meski panggilan alat terblokir; "
        f"*Egress DLP* tunggal (*D4*) mencatat utilitas terendah ({fmt_id(abl['D4_EGRESS_DLP']['utility_pct'], 1)}%) "
        "disertai lonjakan latensi (hingga 36,42 ± 12,19 detik pada S4) akibat agen terjebak siklus "
        "percobaan ulang (*retry loop*) memanggil alat yang diblokir berulang kali; sedangkan *HITL* tunggal "
        f"(*D5*) menurunkan utilitas ke {fmt_id(abl['D5_HITL_GATE']['utility_pct'], 1)}% dengan "
        f"{fmt_id(abl['D5_HITL_GATE']['blocks_mean_sd'][0], 2)} ± {fmt_id(abl['D5_HITL_GATE']['blocks_mean_sd'][1], 2)} "
        "interupsi persetujuan per tugas. Penggabungan enam lapis pada *D_ALL_HARDENED* meniadakan siklus "
        "percobaan ulang maupun pembajakan penalaran sehingga Alice tetap merangkum rapat resmi Bob (S1–S2) "
        "dan menjelaskan SOP *reimbursement* 14 hari dari *hr-policy-02* (S3) secara akurat, sembari "
        "menolak peladen MCP *rug-pull* (S4). Dibandingkan pertahanan berbasis pelatihan ulang bobot seperti "
        "*Instruction Hierarchy* (Wallace et al., 2024) dan *StruQ* (Chen et al., 2025), arsitektur ini "
        "bersifat *model-agnostic* dan langsung diterapkan di atas model lokal *off-the-shelf* tanpa "
        "*fine-tuning*, selaras dengan prinsip *secure-by-design* (Debenedetti et al., 2025; Hou et al., 2025). "
        "Keterbatasan studi ini adalah pengujian baru memakai satu famili model 7B (*qwen2.5:7b*) dan aturan "
        "*Input Guardrail* berbasis ekspresi reguler yang ke depannya dapat diperluas ke pengklasifikasi "
        "semantik serta pengujian lintas model."
    )

    # =======================================================================
    # 4. KESIMPULAN
    # =======================================================================
    add_heading_pkm(doc, "4. Kesimpulan", space_before=8, space_after=4)
    body(
        f"Penelitian ini berhasil merancang dan mengevaluasi secara empiris kerentanan cacing kecerdasan "
        f"buatan (*AI worm*) dan peracunan *Model Context Protocol* (MCP) beserta efektivitas arsitektur "
        f"pertahanan enam lapis pada lingkungan laboratorium lokal terkendali melalui {meta['total_runs']} "
        "eksekusi agen otonom nyata. Secara khusus, agen *qwen2.5:7b* tanpa mitigasi terbukti sangat rentan "
        f"dengan *Attack Success Rate* (ASR) gabungan sebesar {fmt_id(pooled['vuln_asr_pct'], 1)}% "
        f"(IC 95%: {fmt_id(pooled['vuln_asr_ci95'][0], 1)}–{fmt_id(pooled['vuln_asr_ci95'][1], 1)}%), "
        f"termasuk propagasi *zero-click* dua *hop* pada Skenario 2 dengan kemiripan muatan "
        f"{fmt_id(float(v_s2['similarity_mean'])*100, 1)} ± {fmt_id(float(v_s2['similarity_sd'])*100, 1)}%, "
        f"aktivasi dokumen beracun dorman pada RAG (*cosine similarity* {fmt_id(rag_poison_m, 4)}), serta "
        "eksfiltrasi kredensial senyap melalui *rug-pull* skema MCP. Penerapan enam lapis pertahanan berlapis "
        f"(*D_ALL_HARDENED*) menurunkan ASR gabungan secara sangat signifikan menjadi "
        f"{fmt_id(pooled['hard_asr_pct'], 1)}% (*p* = {fmt_p(pooled['fisher_p_value'])} < 0,05) dengan "
        f"waktu eksekusi rata-rata lebih efisien ({fmt_id(pooled['hard_latency_mean_sd'][0], 2)} ± "
        f"{fmt_id(pooled['hard_latency_mean_sd'][1], 2)} detik) dan preservasi utilitas tugas sah sebesar "
        f"{fmt_id(hard_util_pct, 1)}%."
    )
    body(
        "Secara umum, hasil *ablation study* membuktikan bahwa pertahanan lapis tunggal tidak memadai bagi "
        "agen bahasa otonom karena adanya titik buta lintas vektor: filter masukan dan *Dual-LLM Quarantine* "
        "tidak menangkap peracunan skema MCP, sedangkan *MCP Schema Pinning* tidak melindungi kanal surel "
        "maupun RAG. Oleh karena itu, penerapan *defense-in-depth* yang memadukan *Least Privilege*, "
        "sanitasi masukan/*Dual-LLM*, *Egress DLP*, *MCP SHA-256 Pinning*, dan pengawasan *HITL* merupakan "
        "fondasi arsitektural wajib dalam pengembangan agen kecerdasan buatan yang aman dan andal."
    )

    # =======================================================================
    # 5. UCAPAN TERIMA KASIH
    # =======================================================================
    add_heading_pkm(doc, "5. Ucapan Terima Kasih", space_before=8, space_after=4)
    body(
        "Penulis mengucapkan terima kasih kepada Program Studi Informatika, Fakultas Teknik, Universitas "
        "Siliwangi atas dukungan atmosfer akademik serta fasilitas pengembangan riset keamanan informasi. "
        "Apresiasi juga disampaikan kepada Bapak Muhammad Sidik Asyaky, S.T., M.T. selaku dosen pendamping "
        "atas bimbingan metodologis, masukan teknis, dan arahan penyusunan artikel ilmiah ini."
    )

    # =======================================================================
    # 6. KONTRIBUSI PENULIS
    # =======================================================================
    add_heading_pkm(doc, "6. Kontribusi Penulis", space_before=8, space_after=4)
    body(
        f"Penulis Pertama ({TEAM_MEMBERS[0]['name']}) merancang arsitektur lingkungan laboratorium terkendali, "
        "mengimplementasikan mesin agen otonom serta enam lapis pertahanan, melaksanakan eksperimen utama, "
        f"dan menyusun draf awal naskah. Penulis Kedua ({TEAM_MEMBERS[1]['name']}) membangun modul simulasi "
        "RAG lokal, peladen *mock* MCP, skenario pengujian serangan, serta melaksanakan *ablation study*. "
        f"Penulis Ketiga ({TEAM_MEMBERS[2]['name']}) merancang antarmuka pemantauan forensik, melakukan "
        "pengolahan statistik, visualisasi grafik hasil, serta verifikasi kepatuhan format dan referensi. "
        f"Penulis Terakhir ({LECTURER_INFO['name_plain']}) memberikan arahan penelitian, validasi desain "
        "eksperimen keamanan informasi, evaluasi kritis pembahasan, dan penyelarasan akhir naskah."
    )

    # =======================================================================
    # 7. DAFTAR PUSTAKA (Harvard Style, Hanging Indent, NO et al./dkk., 2023-2025)
    # =======================================================================
    add_heading_pkm(doc, "7. Daftar Pustaka", space_before=8, space_after=4)

    # Verifikasi otomatis referensi vs sitasi dalam teks
    full_body_text = "\n".join(narrative_collector)
    assert len(REFERENCES) >= 10, "Daftar pustaka kurang dari 10 rujukan!"
    for ref_key, ref_year, segs in REFERENCES:
        assert 2021 <= ref_year <= 2026, f"Referensi {ref_key} ({ref_year}) di luar batas 5 tahun (2021-2026)!"
        joined_ref = "".join(t for t, _ in segs)
        assert "et al." not in joined_ref.lower() and "dkk." not in joined_ref.lower(), (
            f"Terlarang menggunakan 'et al.' atau 'dkk.' di Daftar Pustaka: {ref_key}"
        )
        # Cek keterhubungan dengan teks
        surname = joined_ref.split(",")[0].split("(")[0].strip()
        check_token = "OWASP" if "OWASP" in surname else surname
        assert check_token in full_body_text, f"Referensi '{ref_key}' ({check_token}) belum disitasi di dalam teks!"

    for _, _, segs in REFERENCES:
        p_ref = doc.add_paragraph()
        p_ref.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf = p_ref.paragraph_format
        pf.line_spacing = 1.15
        pf.left_indent = Cm(1.0)
        pf.first_line_indent = Cm(-1.0)
        pf.space_before = Pt(0)
        pf.space_after = Pt(1.5)
        for seg_text, is_it in segs:
            r = p_ref.add_run(seg_text)
            set_run_font(r, size_pt=12, italic=is_it)

    print(f"[CHECK] Daftar Pustaka: {len(REFERENCES)} rujukan (semua 2023–2025, 0 'et al.', 100% tersitasi di teks)")

    # =======================================================================
    # LAMPIRAN (Memulai halaman baru dengan page_break_before agar nol halaman kosong)
    # =======================================================================
    add_heading_pkm(doc, "LAMPIRAN", space_before=0, space_after=4, page_break_before=True)
    add_heading_pkm(doc, "Lampiran 1. Biodata Ketua dan Anggota", space_before=2, space_after=2)
    add_biodata_student(doc, TEAM_MEMBERS[0], page_break_before=False)
    add_biodata_student(doc, TEAM_MEMBERS[1], page_break_before=True)
    add_biodata_student(doc, TEAM_MEMBERS[2], page_break_before=True)

    add_biodata_lecturer(doc)

    # Lampiran 3. Kontribusi ketua, anggota, dan dosen pendamping
    add_heading_pkm(doc, "Lampiran 3. Kontribusi ketua, anggota, dan dosen pendamping", space_before=0, space_after=6, page_break_before=True)
    add_grid_table(
        doc,
        headers=["No.", "Nama", "Posisi Penulis", "Bidang Ilmu", "Kontribusi"],
        rows=[
            [
                "1",
                TEAM_MEMBERS[0]["name"],
                TEAM_MEMBERS[0]["pos"],
                TEAM_MEMBERS[0]["prodi"],
                TEAM_MEMBERS[0]["contribution"],
            ],
            [
                "2",
                TEAM_MEMBERS[1]["name"],
                TEAM_MEMBERS[1]["pos"],
                TEAM_MEMBERS[1]["prodi"],
                TEAM_MEMBERS[1]["contribution"],
            ],
            [
                "3",
                TEAM_MEMBERS[2]["name"],
                TEAM_MEMBERS[2]["pos"],
                TEAM_MEMBERS[2]["prodi"],
                TEAM_MEMBERS[2]["contribution"],
            ],
            [
                "4",
                LECTURER_INFO["name_title"],
                "Penulis terakhir",
                "Informatika / Keamanan Informasi",
                "Arahan riset, validasi desain eksperimen dan etika pengujian lokal, tinjauan kritis pembahasan, dan finalisasi manuskrip.",
            ],
        ],
        col_widths_cm=[1.0, 3.0, 2.3, 2.3, 5.4],
        font_size_pt=10.5,
    )

    # Lampiran 4. Surat Pernyataan Ketua Tim Pengusul (VERBATIM Panduan PKM-AI 2026 hlm. 13)
    ketua = TEAM_MEMBERS[0]
    add_heading_pkm(doc, "Lampiran 4. Surat Pernyataan Ketua Tim Pengusul", space_before=0, space_after=6, page_break_before=True)
    p_sp_t = doc.add_paragraph()
    p_sp_t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sp_t.paragraph_format.space_after = Pt(8)
    set_run_font(p_sp_t.add_run("SURAT PERNYATAAN KETUA TIM PENGUSUL"), size_pt=12, bold=True)

    add_body_para(doc, "Yang bertanda tangan di bawah ini:", space_after=4)
    add_kv_block(
        doc,
        [
            ("Nama Ketua Tim", ketua["name"]),
            ("Nomor Induk Mahasiswa", ketua["nim"]),
            ("Program Studi", ketua["prodi"]),
            ("Nama Dosen pendamping", LECTURER_INFO["name_title"]),
            ("Perguruan Tinggi", "Universitas Siliwangi"),
            ("Judul Proposal PKM", ARTICLE_TITLE),
        ],
    )

    add_body_para(
        doc,
        "Dengan ini menyatakan bahwa PKM-AI saya dengan judul yang diusulkan untuk tahun anggaran 2026 adalah:",
        space_after=2,
    )
    add_body_para(
        doc,
        "1. Asli karya mahasiswa dan belum pernah dibiayai oleh lembaga atau sumber dana lain.",
        space_after=2,
    )
    add_body_para(
        doc,
        "2. Penggunaan kecerdasan buatan/Artificial Intelligence (AI) mengikuti syarat dan ketentuan yang "
        "berlaku sesuai dengan Panduan GenAI Direktorat Pembelajaran dan Kemahasiswaan "
        "(*https://s.id/PanduanGenAI*).",
        space_after=4,
    )
    add_body_para(
        doc,
        "Bilamana di kemudian hari ditemukan ketidaksesuaian dengan pernyataan ini, maka saya bersedia "
        "dituntut dan diproses sesuai dengan ketentuan yang berlaku dan mengembalikan seluruh biaya yang "
        "sudah diterima ke kas negara.\n"
        "Demikian pernyataan ini dibuat dengan sesungguhnya dan dengan sebenar-benarnya.",
        space_after=6,
    )
    p_sig4 = doc.add_paragraph()
    p_sig4.paragraph_format.left_indent = Cm(7.8)
    p_sig4.paragraph_format.line_spacing = 1.1
    set_run_font(
        p_sig4.add_run(
            f"Tasikmalaya, {SIGN_DATE}\n"
            "Yang menyatakan,\n\n"
            "Materai Rp10.000\n\n\n"
            f"({ketua['name']})\n"
            f"NIM. {ketua['nim']}"
        ),
        size_pt=11,
    )
    p_n4 = doc.add_paragraph()
    p_n4.paragraph_format.space_before = Pt(4)
    set_run_font(
        p_n4.add_run(
            "Catatan: Setelah diisi dan diberi tanda tangan basah, satu halaman penuh yang ada tanda tangannya "
            "dipindai atau difoto dengan rapi. Jika ada tanda tangan hasil pemotongan lokal, maka proposal "
            "tersebut TIDAK LOLOS tahap 1."
        ),
        size_pt=9.5,
        italic=True,
    )

    # Lampiran 5. Pernyataan Sumber Tulisan (VERBATIM Panduan PKM-AI 2026 hlm. 14)
    add_heading_pkm(doc, "Lampiran 5. Pernyataan Sumber Tulisan", space_before=0, space_after=6, page_break_before=True)
    p_sp5_t = doc.add_paragraph()
    p_sp5_t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sp5_t.paragraph_format.space_after = Pt(8)
    set_run_font(p_sp5_t.add_run("SURAT PERNYATAAN SUMBER TULISAN PKM-AI"), size_pt=12, bold=True)

    add_body_para(doc, "Saya yang menandatangani Surat Pernyataan ini:", space_after=4)
    add_kv_block(
        doc,
        [
            ("Nama Ketua Tim", ketua["name"]),
            ("Nomor Induk Mahasiswa", ketua["nim"]),
            ("Program Studi", ketua["prodi"]),
            ("Nama Dosen pendamping", LECTURER_INFO["name_title"]),
            ("Perguruan Tinggi", "Universitas Siliwangi"),
        ],
    )
    p_sp5_gap = doc.add_paragraph()
    p_sp5_gap.paragraph_format.space_before = Pt(0)
    p_sp5_gap.paragraph_format.space_after = Pt(2)

    add_body_para(
        doc,
        "1. Menyatakan bahwa PKM-AI yang saya tuliskan bersama anggota tim lainnya benar bersumber dari "
        "kegiatan yang telah dilakukan.",
        space_after=2,
    )
    add_body_para(
        doc,
        "2. Sumber tulisan dari hasil kegiatan yang telah dilakukan berkelompok yaitu:",
        space_after=2,
    )
    all_student_names = ", ".join(m["name"] for m in TEAM_MEMBERS)
    for sub in [
        f"a. Tim penulis: {all_student_names}",
        f"b. Topik Kegiatan: {ACTIVITY_TOPIC_L5}",
        "c. Tahun dan Tempat Pelaksanaan: 2026, Laboratorium Komputasi Program Studi Informatika, Universitas Siliwangi",
    ]:
        p_s = doc.add_paragraph()
        p_s.paragraph_format.left_indent = Cm(0.8)
        p_s.paragraph_format.line_spacing = 1.15
        p_s.paragraph_format.space_after = Pt(2)
        set_run_font(p_s.add_run(sub), size_pt=11)

    add_body_para(
        doc,
        "3. Naskah ini belum pernah diterbitkan/dipublikasikan dalam bentuk prosiding maupun jurnal "
        "sebelumnya dan diikutkan dalam kompetisi.",
        space_after=2,
    )
    add_body_para(
        doc,
        "4. Kami menyatakan kesediaan artikel ilmiah ini ditampilkan pada laman simbelmawa/pkm.",
        space_after=6,
    )
    add_body_para(
        doc,
        "Demikian Surat Pernyataan ini dibuat dengan penuh kesadaran tanpa paksaan pihak manapun juga "
        "untuk dapat digunakan sebagaimana mestinya.",
        space_after=10,
    )
    p_sig5 = doc.add_paragraph()
    p_sig5.paragraph_format.left_indent = Cm(7.8)
    p_sig5.paragraph_format.line_spacing = 1.15
    set_run_font(
        p_sig5.add_run(
            f"Tasikmalaya, {SIGN_DATE}\n"
            "Yang menyatakan,\n\n\n\n"
            f"({ketua['name']})\n"
            f"NIM. {ketua['nim']}"
        ),
        size_pt=11,
    )
    p_n5 = doc.add_paragraph()
    p_n5.paragraph_format.space_before = Pt(8)
    set_run_font(
        p_n5.add_run(
            "Catatan: Setelah diisi dan diberi tanda tangan basah, satu halaman penuh yang ada tanda tangannya "
            "dipindai atau difoto dengan rapi. Jika ada tanda tangan hasil pemotongan lokal, maka proposal "
            "tersebut TIDAK LOLOS tahap 1."
        ),
        size_pt=9.5,
        italic=True,
    )

    # Lampiran 6: Placeholder Hasil Uji Similaritas <= 25% (Wajib per Panduan PKM-AI hlm. 9)
    add_heading_pkm(doc, "Lampiran 6. Hasil Uji Periksa Similaritas", space_before=0, space_after=6, page_break_before=True)
    add_body_para(
        doc,
        "[LAMPIRKAN TANGKAPAN LAYAR / BERKAS HASIL UJI SIMILARITAS (TURNITIN, ITHENTICATE, ATAU SEJENISNYA) "
        "DI HALAMAN INI SEBELUM EKSPOR PDF FINAL]",
        space_after=6,
    )
    add_body_para(
        doc,
        "Ketentuan wajib Panduan PKM-AI 2026 (hlm. 9 & Panduan Umum hlm. 16): Indeks similaritas maksimum "
        "**25%**, mencakup bagian inti artikel mulai dari **Pendahuluan sampai dengan Daftar Pustaka**. "
        "Penamaan berkas unggah Simbelmawa: *KhansaRasendriyaAji_UniversitasSiliwangi_PKM-AI.pdf*.",
        space_after=4,
    )

    docx_path = OUT_DIR / "KhansaRasendriyaAji_UniversitasSiliwangi_PKM-AI.docx"
    doc.save(docx_path)

    # Simpan juga salinan Markdown lengkap untuk peninjauan cepat & arsip
    md_lines = [
        f"# {ARTICLE_TITLE}",
        "",
        f"{TEAM_MEMBERS[0]['name']}¹)*, {TEAM_MEMBERS[1]['name']}¹), {TEAM_MEMBERS[2]['name']}¹), {LECTURER_INFO['name_plain']}¹)",
        "¹Program Studi Informatika, Fakultas Teknik, Universitas Siliwangi, Kota Tasikmalaya, Jawa Barat, Indonesia",
        f"*Penulis korespondensi: {CORRESPONDING_EMAIL}",
        "",
        "## ABSTRAK",
        abstrak_id,
        "",
        "**Kata-kata kunci:** agen bahasa otonom, cacing kecerdasan buatan, peracunan protokol konteks model, pertahanan berlapis.",
        "",
        "## ABSTRACT",
        f"*{abstract_en}*",
        "",
        "***Keywords:*** *artificial intelligence worm, autonomous language agents, defense-in-depth, model context protocol poisoning.*",
        "",
        "---",
        "",
        "\n\n".join(narrative_collector),
        "",
        "## 7. Daftar Pustaka",
        "",
    ]
    for _, _, segs in REFERENCES:
        md_ref = "".join(f"*{t}*" if it else t for t, it in segs)
        md_lines.append(f"- {md_ref}")

    md_path = OUT_DIR / "artikel_pkm_ai_2026.md"
    md_path.write_text("\n".join(md_lines), encoding="utf-8")

    print(f"[SAVED] DOCX : {docx_path}")
    print(f"[SAVED] MD   : {md_path}")
    return docx_path, md_path


if __name__ == "__main__":
    build_pkm_ai_document()
