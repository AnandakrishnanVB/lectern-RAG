import hashlib
import sqlite3
from pathlib import Path
import array

from lectern.embed import embed_texts
from lectern.chunk import chunk_text
from lectern.extract import (
    NoTextLayerError,
    clean_pages,
    extract_pdf_pages,
    extract_text,
)


def read_pages(path: Path) -> list[tuple[int, str]]:
    """Return the file's text as (page_number, text) pairs, numbered from 1."""
    if path.suffix in (".md", ".txt"):
        return [(1, extract_text(path))]
    if path.suffix == ".pdf":
        return extract_pdf_pages(path)
    raise ValueError(f"Unsupported file type: {path.suffix}")


def ingest_file(conn: sqlite3.Connection, path: Path) -> str:
    """Index one file. Returns 'indexed' on success or 'failed' if it can't be read."""
    content_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    row = conn.execute(
            "SELECT id, content_hash FROM files WHERE path = ?",
            (str(path.resolve()),),
            ).fetchone()
    if row is not None:
        stored_hash = row["content_hash"]
        if content_hash == stored_hash:
            return "skipped"
        conn.execute("DELETE FROM files WHERE id = ?", (row["id"],))
        conn.commit()
    try:
        pages = read_pages(path)
        if path.suffix == ".pdf":
            pages = clean_pages(pages)

        chunks = []
        position = 0
        for page_number, page_text in pages:
            for chunk in chunk_text(page_text):
                chunks.append((position, page_number, chunk.text, chunk.word_count))
                position += 1
    except (ValueError, NoTextLayerError) as exc:
        content_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        conn.execute(
            "INSERT INTO files (path, content_hash, file_type, status, error, indexed_at) "
            "VALUES (?, ?, ?, 'failed', ?, datetime('now'))",
            (str(path.resolve()), content_hash, path.suffix[1:], str(exc)),
        )
        conn.commit()
        return "failed"
    cur = conn.execute(
        "INSERT INTO files (path, content_hash, file_type, status, indexed_at) "
        "VALUES (?, ?, ?, 'indexed', datetime('now'))",
        (str(path.resolve()), content_hash, path.suffix[1:]),
    )
    file_id = cur.lastrowid

    texts = [text for _, _, text, _ in chunks]
    vectors = embed_texts(texts)


    for (position, page_number, text, word_count), vector in zip (chunks,vectors):
        conn.execute(
            "INSERT INTO chunks (file_id, position, page, text, word_count,embedding)"
            "VALUES (?, ?, ?, ?, ?, ?)",
            (file_id, position, page_number if path.suffix == ".pdf" else None,
            text, word_count,array.array("f",vector).tobytes())
        )

    conn.commit()
    return "indexed"

def index_folder(conn: sqlite3.Connection, folder: Path) -> dict[str, int]:
    counts = {"indexed" : 0, "skipped" : 0, "failed" : 0}
    folder = Path(folder)

    for path in folder.rglob("*"):
        if path.is_file() and path.suffix in (".md",".pdf",".txt"):
            result = ingest_file(conn,path)
            counts[result] += 1
    return counts

def add_folder(conn: sqlite3.Connection, folder: Path) -> str:
    """Register a folder for indexing and return its tag, derived from the folder name."""
    path = str(folder.resolve())
    tag = folder.name.lower().replace(" ","-")

    row = conn.execute("SELECT tag FROM folders WHERE path = ?", (path,)).fetchone()
    if row is not None:
        return row["tag"]

    conn.execute("INSERT INTO folders (path,tag) VALUES (?,?)",(path,tag))
    conn.commit()
    return tag