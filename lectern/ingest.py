#ingest.py
import hashlib
import sqlite3
from pathlib import Path
import array

from collections.abc import Callable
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


def ingest_file(conn: sqlite3.Connection, path: Path, folder_id: int | None = None ,  device: str = "cpu") -> str:
    """Index one file, recording its folder if given. Returns 'indexed', 'skipped', or 'failed'."""
    content_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    row = conn.execute(
        "SELECT id, content_hash FROM files WHERE path = ?",
        (str(path.resolve()),),
    ).fetchone()
    if row is not None:
        if content_hash == row["content_hash"]:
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
        conn.execute(
            "INSERT INTO files (path, content_hash, file_type, status, error, folder_id, indexed_at) "
            "VALUES (?, ?, ?, 'failed', ?, ?, datetime('now'))",
            (str(path.resolve()), content_hash, path.suffix[1:], str(exc), folder_id),
        )
        conn.commit()
        return "failed"

    cur = conn.execute(
        "INSERT INTO files (path, content_hash, file_type, status, folder_id, indexed_at) "
        "VALUES (?, ?, ?, 'indexed', ?, datetime('now'))",
        (str(path.resolve()), content_hash, path.suffix[1:], folder_id),
    )
    file_id = cur.lastrowid

    texts = [text for _, _, text, _ in chunks]
    vectors = embed_texts(texts,device=device)
    for (position, page_number, text, word_count), vector in zip(chunks, vectors):
        conn.execute(
            "INSERT INTO chunks (file_id, position, page, text, word_count, embedding) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (file_id, position, page_number if path.suffix == ".pdf" else None,
            text, word_count, array.array("f", vector).tobytes()),
        )

    conn.commit()
    return "indexed"


def index_folder(conn: sqlite3.Connection, folder: Path,on_file: Callable[[Path], None] | None = None,device: str = "cpu") -> dict[str, int]:
    """Index every supported file under a folder, returning counts of indexed, skipped, and failed files."""
    row = conn.execute(
        "SELECT id FROM folders WHERE path = ?",
        (str(folder.resolve()),),
    ).fetchone()
    folder_id = row["id"] if row is not None else None

    counts = {"indexed": 0, "skipped": 0, "failed": 0}
    for file_path in folder.rglob("*"):
        if file_path.is_file() and file_path.suffix in (".md",".txt",".pdf"):
            if on_file is not None:
                on_file(file_path)
            result = ingest_file(conn, file_path, folder_id,device=device)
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


def remove_file(conn: sqlite3.Connection, path: Path) -> bool:
    """Delete one file from the index, along with its chunks. Returns True if a row was removed. The file on disk is untouched."""
    cur = conn.execute("DELETE FROM files WHERE path = ?",(str(path.resolve()),))
    conn.commit()
    return cur.rowcount > 0


def remove_folder(conn: sqlite3.Connection, folder: Path) -> bool:
    """Delete one folder from the index, along with its files and their chunks. Returns True if a row was removed. The folder on disk is untouched."""
    cur = conn.execute("DELETE FROM folders WHERE path = ?",(str(folder.resolve()),))
    conn.commit()
    return cur.rowcount > 0

def reset(conn: sqlite3.Connection) -> None:
    """Delete every folder and file from the index. Chunks follow by cascade. Original files are untouched."""
    cur_file = conn.execute("DELETE FROM files")
    cur_folder = conn.execute("DELETE FROM folders")
    conn.commit()
    conn.execute('VACUUM')

def list_folders(conn: sqlite3.Connection) -> list[Path]:
    """Return the absolute path of every registered folder."""
    rows = conn.execute("SELECT path FROM folders").fetchall()
    return [Path(r["path"]) for r in rows]