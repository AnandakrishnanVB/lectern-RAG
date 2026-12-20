from lectern.embed import embed_texts
import array
import sqlite3

def embed_query(question: str) -> list[float]:
    """Embed one question with the same model used for chunks, returning a 384-float vector."""
    return embed_texts([question])[0]



def search(
    conn: sqlite3.Connection,
    question: str,
    top_k: int = 5,
    folder: str | None = None,
    tag: str | None = None,
    ) -> list[dict]:
    """Return the top_k chunks closest in meaning to the question, with their file path, page, and score."""

    query_vector = array.array("f",embed_query(question)).tobytes()
    rows = conn.execute(
        """
        SELECT c.text, c.page, f.path, v.distance
        FROM vector_full_scan('chunks', 'embedding', ?) AS v
        JOIN chunks AS c ON c.id = v.rowid
        JOIN files AS f ON f.id = c.file_id
        WHERE f.status = 'indexed'
        ORDER BY v.distance
        LIMIT ?
        """,
        (query_vector, top_k),
    ).fetchall()
    return [
        {
            "path": r["path"],
            "page": r["page"],
            "text": r["text"],
            "score": 1 - r["distance"],
        }
        for r in rows
    ]


def list_documents(conn: sqlite3.Connection) -> list[dict]:
    """Return one entry per file in the index, with its path, type, status, and chunk count."""
    rows = conn.execute(
        """SELECT f.path, f.file_type, f.status, COUNT(c.id) 
        AS chunks
        FROM files AS f
        LEFT JOIN chunks AS c ON c.file_id = f.id
        GROUP BY f.id;"""
        ).fetchall()
    return [
        {
            "path" : r["path"],
            "type" : r["file_type"],
            "status" : r["status"],
            "count" : r["chunks"]
        }
        for r in rows
    ]

def status(conn: sqlite3.Connection) -> dict[str, int]:
    """Return counts of folders, files, chunks, chunks with vectors, and the database size in bytes."""
    folder_count = conn.execute("SELECT COUNT(*) FROM folders").fetchone()[0]
    files_count = conn.execute("SELECT COUNT(*) FROM files").fetchone()[0]
    chunk_count = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
    vector_count = conn.execute("SELECT COUNT(*) FROM chunks WHERE embedding IS NOT NULL ").fetchone()[0]
    page_count = conn.execute("PRAGMA page_count").fetchone()[0]
    page_size = conn.execute("PRAGMA page_size").fetchone()[0]
    db_bytes = page_count * page_size

    return {
        "folders" : folder_count,
        "files" : files_count,
        "chunks" : chunk_count,
        "vectors" : vector_count,
        "db_bytes" : db_bytes
    }