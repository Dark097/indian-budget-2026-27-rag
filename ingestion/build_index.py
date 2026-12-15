"""Build the unified read-only SQLite + NumPy index in backend/data/."""

import hashlib
import json
import shutil
import sqlite3
import sys
from datetime import UTC, datetime
from pathlib import Path

PROCESSED_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"
BACKEND_DATA_DIR = Path(__file__).resolve().parent.parent / "backend" / "data"


def compute_index_version(chunks_bytes: bytes) -> str:
    """Short deterministic hash of the chunk corpus for cache/index versioning."""
    return hashlib.sha256(chunks_bytes).hexdigest()[:12]


def build_sqlite_index(chunks: list[dict], db_path: Path, index_version: str) -> None:
    """Write chunks, metadata, and index_version into SQLite."""
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            """
            CREATE TABLE chunks (
                chunk_id INTEGER PRIMARY KEY,
                doc_id TEXT NOT NULL,
                doc_title TEXT NOT NULL,
                source_file TEXT NOT NULL,
                page INTEGER NOT NULL,
                section TEXT NOT NULL,
                content_type TEXT NOT NULL,
                text TEXT NOT NULL
            )
            """
        )
        conn.execute("CREATE INDEX idx_chunks_doc_id ON chunks(doc_id)")
        conn.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")

        conn.executemany(
            """
            INSERT INTO chunks (
                chunk_id, doc_id, doc_title, source_file, page, section, content_type, text
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    c["chunk_id"],
                    c["doc_id"],
                    c["doc_title"],
                    c["source_file"],
                    c["page"],
                    c["section"],
                    c["content_type"],
                    c["text"],
                )
                for c in chunks
            ],
        )

        meta_rows = [
            ("index_version", index_version),
            ("embedding_model", "BAAI/bge-small-en-v1.5"),
            ("chunk_count", str(len(chunks))),
            ("built_at_utc", datetime.now(UTC).isoformat()),
        ]
        conn.executemany("INSERT INTO meta (key, value) VALUES (?, ?)", meta_rows)
        conn.commit()
    finally:
        conn.close()


def main() -> int:
    BACKEND_DATA_DIR.mkdir(parents=True, exist_ok=True)
    chunks_path = PROCESSED_DIR / "chunks.json"
    emb_src = PROCESSED_DIR / "embeddings.npy"

    chunks_bytes = chunks_path.read_bytes()
    chunks = json.loads(chunks_bytes.decode("utf-8"))
    index_version = compute_index_version(chunks_bytes)

    db_path = BACKEND_DATA_DIR / "index.sqlite"
    emb_dst = BACKEND_DATA_DIR / "embeddings.npy"

    build_sqlite_index(chunks, db_path, index_version)
    shutil.copy2(emb_src, emb_dst)

    db_kb = round(db_path.stat().st_size / 1024, 1)
    emb_kb = round(emb_dst.stat().st_size / 1024, 1)
    print(f"[INDEX] Version: {index_version} | Chunks: {len(chunks)}")
    print(f"[INDEX] index.sqlite: {db_kb} KB | embeddings.npy: {emb_kb} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
