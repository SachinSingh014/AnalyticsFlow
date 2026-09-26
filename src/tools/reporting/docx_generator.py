# -*- coding: utf-8 -*-
"""
src/tools/reporting/docx_generator.py

Deterministic Word document generator for the Report Agent.

This tool receives a fully structured report object (11 sections)
and compiles it into a styled .docx file saved to scratch/reports/.

This tool does NOT:
  - Perform any analysis
  - Interpret findings
  - Access Global Memory
  - Modify the whiteboard

It only converts structured content into a Word document.
"""

import os
import uuid
from dataclasses import dataclass, field
from typing import List, Optional


REPORT_OUTPUT_DIR = os.path.join("scratch", "reports")


# ---------------------------------------------------------
# Structured Report Content (passed in from Report Agent)
# ---------------------------------------------------------

@dataclass
class ReportContent:
    """The fully structured 11-section report content.
    All fields are populated by the Report Agent LLM.
    """
    title: str
    executive_summary: str
    objective: str
    data_used: str
    method: str
    key_findings: List[str]          # Bulleted list items
    detailed_results: str
    chart_paths: List[str]           # Absolute paths to .png charts from Chart Tool
    interpretation: str
    important_observations: str
    conclusion: str


# ---------------------------------------------------------
# Result Schema (returned to Report Agent node)
# ---------------------------------------------------------

@dataclass
class DocxResult:
    status: str                      # "success" | "error"
    artifact_id: Optional[str] = None
    artifact_path: Optional[str] = None
    title: Optional[str] = None
    error: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "artifact_type": "docx",
            "artifact_id": self.artifact_id,
            "title": self.title,
            "reference": self.artifact_path,
            "error": self.error,
        }


# ---------------------------------------------------------
# Styling Helpers
# ---------------------------------------------------------

def _apply_heading(doc, text: str, level: int):
    """Add a styled heading paragraph."""
    from docx.shared import Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    para = doc.add_heading(text, level=level)
    run = para.runs[0] if para.runs else para.add_run(text)

    if level == 0:
        run.font.size = Pt(20)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0x1E, 0x3A, 0x5F)  # Deep navy
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif level == 1:
        run.font.size = Pt(14)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0x2E, 0x75, 0xB6)  # Professional blue
    elif level == 2:
        run.font.size = Pt(12)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0x40, 0x40, 0x40)

    return para


def _add_body_text(doc, text: str):
    """Add a normal body paragraph with standard styling."""
    from docx.shared import Pt
    para = doc.add_paragraph()
    run = para.add_run(text)
    run.font.size = Pt(11)
    run.font.name = "Calibri"
    return para


def _add_bullet(doc, text: str):
    """Add a styled bullet point."""
    from docx.shared import Pt
    para = doc.add_paragraph(style="List Bullet")
    run = para.add_run(text)
    run.font.size = Pt(11)
    run.font.name = "Calibri"
    return para


def _add_divider(doc):
    """Add a thin horizontal rule via a styled empty paragraph."""
    from docx.shared import Pt, RGBColor
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    para = doc.add_paragraph()
    pPr = para._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "2E75B6")
    pBdr.append(bottom)
    pPr.append(pBdr)
    return para


def _embed_chart(doc, chart_path: str, figure_num: int, title: str = ""):
    """Embed a chart image into the document with a figure caption."""
    from docx.shared import Inches, Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    if not os.path.exists(chart_path):
        _add_body_text(doc, f"[Chart not found: {chart_path}]")
        return

    try:
        doc.add_picture(chart_path, width=Inches(5.5))
        # Caption
        caption_para = doc.add_paragraph()
        caption_run = caption_para.add_run(f"Figure {figure_num}: {title or os.path.basename(chart_path)}")
        caption_run.font.size = Pt(9)
        caption_run.font.italic = True
        caption_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        doc.add_paragraph()  # Spacer
    except Exception as e:
        _add_body_text(doc, f"[Chart embed failed: {e}]")


# ---------------------------------------------------------
# Main Document Builder
# ---------------------------------------------------------

def generate_docx(content: ReportContent) -> DocxResult:
    """
    Main entry point. Converts a ReportContent object into a
    styled .docx file and returns a DocxResult.

    Args:
        content: Fully populated ReportContent with all 11 sections.

    Returns:
        DocxResult with status and artifact_path on success.
    """
    from docx import Document
    from docx.shared import Pt, Inches, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    try:
        os.makedirs(REPORT_OUTPUT_DIR, exist_ok=True)
        artifact_id   = f"report_{uuid.uuid4().hex[:10]}"
        artifact_path = os.path.abspath(
            os.path.join(REPORT_OUTPUT_DIR, f"{artifact_id}.docx")
        )

        doc = Document()

        # ── Page margins ────────────────────────────────────────────────────
        for section in doc.sections:
            section.top_margin    = Inches(1.0)
            section.bottom_margin = Inches(1.0)
            section.left_margin   = Inches(1.2)
            section.right_margin  = Inches(1.2)

        # ── Default font ────────────────────────────────────────────────────
        style = doc.styles["Normal"]
        style.font.name = "Calibri"
        style.font.size = Pt(11)

        # ====================================================================
        # 1. TITLE
        # ====================================================================
        title_para = doc.add_paragraph()
        title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_run = title_para.add_run(content.title)
        title_run.font.size  = Pt(22)
        title_run.font.bold  = True
        title_run.font.name  = "Calibri"
        title_run.font.color.rgb = RGBColor(0x1E, 0x3A, 0x5F)
        doc.add_paragraph()

        _add_divider(doc)
        doc.add_paragraph()

        # ====================================================================
        # 2. EXECUTIVE SUMMARY
        # ====================================================================
        _apply_heading(doc, "Executive Summary", level=1)
        _add_body_text(doc, content.executive_summary)
        doc.add_paragraph()

        # ====================================================================
        # 3. OBJECTIVE
        # ====================================================================
        _apply_heading(doc, "Objective", level=1)
        _add_body_text(doc, content.objective)
        doc.add_paragraph()

        # ====================================================================
        # 4. DATA USED
        # ====================================================================
        _apply_heading(doc, "Data Used", level=1)
        _add_body_text(doc, content.data_used)
        doc.add_paragraph()

        # ====================================================================
        # 5. METHOD / ANALYSIS PERFORMED
        # ====================================================================
        _apply_heading(doc, "Method / Analysis Performed", level=1)
        _add_body_text(doc, content.method)
        doc.add_paragraph()

        # ====================================================================
        # 6. KEY FINDINGS
        # ====================================================================
        _apply_heading(doc, "Key Findings", level=1)
        for finding in content.key_findings:
            _add_bullet(doc, finding)
        doc.add_paragraph()

        # ====================================================================
        # 7. DETAILED RESULTS
        # ====================================================================
        _apply_heading(doc, "Detailed Results", level=1)
        _add_body_text(doc, content.detailed_results)
        doc.add_paragraph()

        # ====================================================================
        # 8. CHARTS / VISUALIZATIONS
        # ====================================================================
        if content.chart_paths:
            _apply_heading(doc, "Charts / Visualizations", level=1)
            for idx, chart_path in enumerate(content.chart_paths, start=1):
                chart_name = os.path.splitext(os.path.basename(chart_path))[0]
                _embed_chart(doc, chart_path, figure_num=idx, title=chart_name)
            doc.add_paragraph()

        # ====================================================================
        # 9. INTERPRETATION
        # ====================================================================
        _apply_heading(doc, "Interpretation", level=1)
        _add_body_text(doc, content.interpretation)
        doc.add_paragraph()

        # ====================================================================
        # 10. IMPORTANT OBSERVATIONS
        # ====================================================================
        _apply_heading(doc, "Important Observations", level=1)
        _add_body_text(doc, content.important_observations)
        doc.add_paragraph()

        # ====================================================================
        # 11. CONCLUSION
        # ====================================================================
        _add_divider(doc)
        doc.add_paragraph()
        _apply_heading(doc, "Conclusion", level=1)
        _add_body_text(doc, content.conclusion)

        # ── Save ─────────────────────────────────────────────────────────────
        doc.save(artifact_path)
        print(f"[DocxGenerator] Report saved -> {artifact_path}")

        return DocxResult(
            status="success",
            artifact_id=artifact_id,
            artifact_path=artifact_path,
            title=content.title,
        )

    except Exception as e:
        error_msg = f"DOCX generation failed: {e}"
        print(f"[DocxGenerator] Error: {error_msg}")
        return DocxResult(status="error", error=error_msg)
