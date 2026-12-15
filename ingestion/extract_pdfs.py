"""Dual-pass PDF extractor: PDFPlumber for tables + PyMuPDF for non-table prose."""

import json
import sys
from pathlib import Path

import pdfplumber
import pymupdf
from download_pdfs import BUDGET_SOURCES

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
PROCESSED_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"


def _clean_cell(value: str | None) -> str:
    """Normalize whitespace inside a table cell."""
    if not value:
        return ""
    return " ".join(str(value).replace("\n", " ").split())


def _table_to_markdown(rows: list[list[str | None]]) -> str:
    """Convert extracted table rows into a clean Markdown table."""
    cleaned = [[_clean_cell(cell) for cell in row] for row in rows if any(row)]
    if not cleaned:
        return ""

    col_count = max(len(r) for r in cleaned)
    normalized = [r + [""] * (col_count - len(r)) for r in cleaned]
    header = normalized[0]
    separator = ["---"] * col_count
    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join(separator) + " |",
    ]
    for row in normalized[1:]:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def _boxes_overlap(
    a: tuple[float, float, float, float],
    b: tuple[float, float, float, float],
    margin: float = 2.0,
) -> bool:
    """Return True if bounding box `a` overlaps with table bbox `b`."""
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    return not (ax1 < bx0 - margin or ax0 > bx1 + margin or ay1 < by0 - margin or ay0 > by1 + margin)


def _detect_heading(text_lines: list[str], current_section: str) -> str:
    """Heuristically pick the most recent short section heading on the page."""
    for line in text_lines:
        clean = " ".join(line.split())
        if 4 <= len(clean) <= 90 and (clean.isupper() or clean.endswith(":")):
            return clean.rstrip(":")
    return current_section


def extract_document(doc_id: str, meta: dict[str, str]) -> list[dict]:
    """Extract page-by-page prose and Markdown tables without duplicate text."""
    pdf_path = RAW_DIR / meta["filename"]
    pages_data: list[dict] = []
    current_section = "General"

    with pymupdf.open(pdf_path) as fitz_doc, pdfplumber.open(pdf_path) as plumber_doc:
        for page_idx in range(len(fitz_doc)):
            fitz_page = fitz_doc[page_idx]
            plumber_page = plumber_doc.pages[page_idx]

            # Pass 1: Extract tables and their bounding boxes with PDFPlumber
            tables_found = plumber_page.find_tables()
            table_bboxes = [t.bbox for t in tables_found]
            markdown_tables: list[str] = []
            for tbl in tables_found:
                md = _table_to_markdown(tbl.extract())
                if md:
                    markdown_tables.append(md)

            # Pass 2: Extract text blocks with PyMuPDF, skipping table regions
            prose_blocks: list[str] = []
            for block in fitz_page.get_text("blocks"):
                # block = (x0, y0, x1, y1, text, block_no, block_type)
                if block[6] != 0:  # skip image blocks
                    continue
                bbox = (block[0], block[1], block[2], block[3])
                if any(_boxes_overlap(bbox, tb) for tb in table_bboxes):
                    continue
                text = block[4].strip()
                if text:
                    prose_blocks.append(" ".join(text.split()))

            prose_text = "\n\n".join(prose_blocks)
            current_section = _detect_heading(prose_blocks, current_section)

            pages_data.append(
                {
                    "doc_id": doc_id,
                    "doc_title": meta["title"],
                    "source_file": meta["filename"],
                    "page": page_idx + 1,
                    "section": current_section,
                    "prose": prose_text,
                    "tables": markdown_tables,
                }
            )

    return pages_data


def save_outputs(doc_id: str, pages_data: list[dict]) -> None:
    """Save JSON (for Phase 2 chunking) and Markdown (for human inspection)."""
    json_path = PROCESSED_DIR / f"{doc_id}.json"
    md_path = PROCESSED_DIR / f"{doc_id}.md"

    json_path.write_text(json.dumps(pages_data, indent=2, ensure_ascii=False), encoding="utf-8")

    md_lines = [f"# {pages_data[0]['doc_title']}\n"]
    for p in pages_data:
        md_lines.append(f"\n---\n## Page {p['page']} | Section: {p['section']}\n")
        if p["prose"]:
            md_lines.append(p["prose"] + "\n")
        for idx, tbl in enumerate(p["tables"], start=1):
            md_lines.append(f"\n### Table {idx} (Page {p['page']})\n{tbl}\n")

    md_path.write_text("\n".join(md_lines), encoding="utf-8")


def main() -> int:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    for doc_id, meta in BUDGET_SOURCES.items():
        print(f"[EXTRACT] {doc_id} ({meta['filename']}) ...")
        pages = extract_document(doc_id, meta)
        save_outputs(doc_id, pages)
        total_tables = sum(len(p["tables"]) for p in pages)
        non_empty_pages = sum(1 for p in pages if p["prose"] or p["tables"])
        print(f"          Pages: {len(pages)} (non-empty: {non_empty_pages}) | Tables: {total_tables}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
