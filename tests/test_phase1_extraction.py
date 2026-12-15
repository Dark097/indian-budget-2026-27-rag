"""Phase 1 verification tests for downloaded PDFs and dual-pass extraction."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"

EXPECTED_DOCS = {
    "budget_speech": ("budget_speech.pdf", 65),
    "tax_memo": ("memo.pdf", 100),
    "budget_at_a_glance": ("bag1.pdf", 5),
    "fiscal_policy": ("frbm1.pdf", 16),
}


def test_raw_pdfs_exist_and_nonempty():
    for filename, _ in EXPECTED_DOCS.values():
        pdf_path = RAW_DIR / filename
        assert pdf_path.exists(), f"Missing {pdf_path}"
        assert pdf_path.stat().st_size > 100_000


def test_processed_outputs_schema_and_counts():
    for doc_id, (_, expected_pages) in EXPECTED_DOCS.items():
        json_path = PROCESSED_DIR / f"{doc_id}.json"
        md_path = PROCESSED_DIR / f"{doc_id}.md"
        assert json_path.exists()
        assert md_path.exists()

        pages = json.loads(json_path.read_text(encoding="utf-8"))
        assert len(pages) == expected_pages
        for page in pages:
            assert set(page.keys()) == {
                "doc_id",
                "doc_title",
                "source_file",
                "page",
                "section",
                "prose",
                "tables",
            }
            assert isinstance(page["page"], int) and page["page"] >= 1
            assert isinstance(page["tables"], list)


def test_budget_2026_27_key_figures_present():
    bag = (PROCESSED_DIR / "budget_at_a_glance.json").read_text(encoding="utf-8")
    assert "2026-2027" in bag or "2026-27" in bag
    assert "53,47,315" in bag
    assert "1695768" in bag
