"""Heading-aware chunker for extracted Budget 2026-27 prose and Markdown tables."""

import json
import sys
from pathlib import Path

PROCESSED_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"
DOC_IDS = ("budget_speech", "tax_memo", "budget_at_a_glance", "fiscal_policy")


def split_prose(text: str, max_chars: int = 750, overlap: int = 120) -> list[str]:
    """Split prose into overlapping chunks along sentence/space boundaries."""
    clean = " ".join(text.split())
    if not clean:
        return []
    if len(clean) <= max_chars:
        return [clean]

    chunks: list[str] = []
    start = 0
    while start < len(clean):
        end = min(start + max_chars, len(clean))
        if end < len(clean):
            # Prefer breaking at sentence end or word boundary
            split_at = max(clean.rfind(". ", start + max_chars // 2, end), clean.rfind(" ", start + max_chars // 2, end))
            if split_at > start:
                end = split_at + 1
        chunk = clean[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(clean):
            break
        start = max(end - overlap, start + 1)
    return chunks


def split_markdown_table(table_md: str, max_chars: int = 1400) -> list[str]:
    """Keep tables intact when small; repeat header row if split across chunks."""
    lines = [ln for ln in table_md.splitlines() if ln.strip()]
    if len(lines) <= 2 or len(table_md) <= max_chars:
        return [table_md]

    header = lines[:2]
    data_rows = lines[2:]
    header_len = sum(len(h) + 1 for h in header)

    chunks: list[str] = []
    current_rows: list[str] = []
    current_len = header_len

    for row in data_rows:
        if current_rows and current_len + len(row) + 1 > max_chars:
            chunks.append("\n".join(header + current_rows))
            current_rows = [row]
            current_len = header_len + len(row) + 1
        else:
            current_rows.append(row)
            current_len += len(row) + 1

    if current_rows:
        chunks.append("\n".join(header + current_rows))
    return chunks


def build_chunks() -> list[dict]:
    """Create metadata-rich chunks from all extracted document JSONs."""
    all_chunks: list[dict] = []
    chunk_id = 0

    for doc_id in DOC_IDS:
        pages = json.loads((PROCESSED_DIR / f"{doc_id}.json").read_text(encoding="utf-8"))
        for page_obj in pages:
            prefix = f"[{page_obj['doc_title']} | {page_obj['section']} | Page {page_obj['page']}]"

            for prose_piece in split_prose(page_obj.get("prose", "")):
                if len(prose_piece) < 30:
                    continue
                all_chunks.append(
                    {
                        "chunk_id": chunk_id,
                        "doc_id": page_obj["doc_id"],
                        "doc_title": page_obj["doc_title"],
                        "source_file": page_obj["source_file"],
                        "page": page_obj["page"],
                        "section": page_obj["section"],
                        "content_type": "text",
                        "text": f"{prefix}\n{prose_piece}",
                    }
                )
                chunk_id += 1

            for table_md in page_obj.get("tables", []):
                for tbl_piece in split_markdown_table(table_md):
                    all_chunks.append(
                        {
                            "chunk_id": chunk_id,
                            "doc_id": page_obj["doc_id"],
                            "doc_title": page_obj["doc_title"],
                            "source_file": page_obj["source_file"],
                            "page": page_obj["page"],
                            "section": page_obj["section"],
                            "content_type": "table",
                            "text": f"{prefix}\n{tbl_piece}",
                        }
                    )
                    chunk_id += 1

    return all_chunks


def main() -> int:
    chunks = build_chunks()
    out_path = PROCESSED_DIR / "chunks.json"
    out_path.write_text(json.dumps(chunks, indent=2, ensure_ascii=False), encoding="utf-8")

    text_count = sum(1 for c in chunks if c["content_type"] == "text")
    table_count = sum(1 for c in chunks if c["content_type"] == "table")
    avg_len = round(sum(len(c["text"]) for c in chunks) / max(len(chunks), 1), 1)
    print(f"[CHUNK] Total chunks: {len(chunks)} (text: {text_count}, table: {table_count}, avg_chars: {avg_len})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
