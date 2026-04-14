"""
Word (.docx) table generators for cascade analysis output.
Produces Tables 1-5 and Supplementary Tables S1-S7.
"""
from __future__ import annotations
from pathlib import Path
from typing import List
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from backend.analysis.cascade import CascadeResult


def _add_table_title(doc: Document, title: str, table_num: str) -> None:
    p = doc.add_paragraph()
    p.add_run(f"{table_num}. {title}").bold = True
    p.runs[0].font.size = Pt(9)


def _style_header_row(table) -> None:
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    for cell in table.rows[0].cells:
        cell.paragraphs[0].runs[0].bold = True
        cell.paragraphs[0].runs[0].font.size = Pt(8)


def table_cascade(results: List[CascadeResult], out_path: Path,
                  table_num: str = "Table 2") -> None:
    """
    Table 2: Cascade of Care primary results (cross-sectional).
    Columns: Stage | N | % of Prev | 95% CI | % of Prior Stage
    """
    doc = Document()
    _add_table_title(doc, "Cascade of Dementia Care — Cross-Sectional Results", table_num)

    table = doc.add_table(rows=1, cols=5)
    table.style = "Table Grid"
    headers = ["Stage", "N", "% of Prevalent", "95% CI", "% of Prior Stage"]
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.paragraphs[0].add_run(h)

    for r in results:
        row = table.add_row()
        ci = f"{r.pct_ci_lo:.1f}–{r.pct_ci_hi:.1f}"
        values = [r.label, f"{r.n:,}", f"{r.pct_prev:.1f}%", ci,
                  f"{r.pct_of_prior:.1f}%"]
        for i, v in enumerate(values):
            row.cells[i].paragraphs[0].add_run(str(v)).font.size = Pt(8)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out_path)


def table_baseline(baseline_stats: dict, out_path: Path,
                   table_num: str = "Table 1") -> None:
    """Table 1: Baseline characteristics of study population."""
    doc = Document()
    _add_table_title(doc, "Baseline Characteristics of Study Population", table_num)

    table = doc.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    for i, h in enumerate(["Characteristic", "N (%)", "Missing"]):
        table.rows[0].cells[i].paragraphs[0].add_run(h)

    for key, val in baseline_stats.items():
        row = table.add_row()
        row.cells[0].paragraphs[0].add_run(str(key)).font.size = Pt(8)
        row.cells[1].paragraphs[0].add_run(str(val)).font.size = Pt(8)
        row.cells[2].paragraphs[0].add_run("").font.size = Pt(8)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out_path)
