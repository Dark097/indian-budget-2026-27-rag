"""Download the 4 Indian Union Budget 2026-27 PDFs and verify their year."""

import sys
from pathlib import Path

import pymupdf
import requests

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

BUDGET_SOURCES: dict[str, dict[str, str]] = {
    "budget_speech": {
        "title": "Budget Speech 2026-27",
        "filename": "budget_speech.pdf",
        "url": "https://www.indiabudget.gov.in/doc/budget_speech.pdf",
    },
    "tax_memo": {
        "title": "Memorandum Explaining Finance Bill 2026-27",
        "filename": "memo.pdf",
        "url": "https://www.indiabudget.gov.in/doc/memo.pdf",
    },
    "budget_at_a_glance": {
        "title": "Budget at a Glance 2026-27",
        "filename": "bag1.pdf",
        "url": "https://www.indiabudget.gov.in/doc/Budget_at_Glance/bag1.pdf",
    },
    "fiscal_policy": {
        "title": "FRBM Fiscal Policy Statements 2026-27",
        "filename": "frbm1.pdf",
        "url": "https://www.indiabudget.gov.in/doc/frbm1.pdf",
    },
}


def download_file(url: str, dest: Path) -> None:
    """Download a PDF cleanly via streaming HTTP GET."""
    headers = {"User-Agent": "Mozilla/5.0 (compatible; BudgetRAG/1.0)"}
    with requests.get(url, headers=headers, stream=True, timeout=60) as resp:
        resp.raise_for_status()
        with dest.open("wb") as f:
            for chunk in resp.iter_content(chunk_size=65536):
                if chunk:
                    f.write(chunk)


def verify_pdf_year(pdf_path: Path) -> tuple[int, bool, str]:
    """Return (page_count, contains_2026_27, first_page_snippet)."""
    with pymupdf.open(pdf_path) as doc:
        page_count = len(doc)
        sample_text = "\n".join(doc[i].get_text("text") for i in range(min(3, page_count)))
        has_year = ("2026-27" in sample_text) or ("2026-2027" in sample_text) or ("2026" in sample_text)
        snippet = " ".join(sample_text.split())[:220]
        return page_count, has_year, snippet


def main() -> int:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    all_ok = True

    for doc_id, meta in BUDGET_SOURCES.items():
        dest = RAW_DIR / meta["filename"]
        if dest.exists() and dest.stat().st_size > 10_000:
            print(f"[SKIP] {doc_id}: already exists ({dest.stat().st_size // 1024} KB)")
        else:
            print(f"[DOWN] {doc_id}: fetching {meta['url']} ...")
            download_file(meta["url"], dest)
            print(f"[DONE] {doc_id}: saved {dest.stat().st_size // 1024} KB")

        pages, has_year, snippet = verify_pdf_year(dest)
        status = "OK" if has_year else "WARN (2026-27 not found in first 3 pages)"
        if not has_year:
            all_ok = False
        print(f"       Pages: {pages} | Year check: {status}")
        print(f"       Preview: {snippet}...\n")

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
