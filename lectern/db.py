"""Database connection, sqlite-vector loading, and schema migrations."""

from __future__ import annotations

import importlib.resources
import sqlite3
from pathlib import Path

DEFAULT_DATA_DIR = Path(".lectern")
DB_NAME = "lectern.db"
EMBEDDING_DIM = 384


class DatabaseError(RuntimeError):
    """Raised when the database or a required extension can't be set up."""


# Each migration runs once, in order. Never edit a migration that has shipped;
# add a new one instead.
MIGRATIONS: dict[int, str] = {
    1: """
    CREATE TABLE IF NOT EXISTS folders (
        id INTEGER PRIMARY KEY,
        path TEXT NOT NULL UNIQUE,
        tag TEXT,
        added_at TEXT NOT NULL DEFAULT (datetime('now')),
        last_indexed_at TEXT
    );

    CREATE TABLE IF NOT EXISTS files (
        id INTEGER PRIMARY KEY,
        folder_id INTEGER REFERENCES folders(id) ON DELETE CASCADE,
        path TEXT NOT NULL UNIQUE,
        content_hash TEXT NOT NULL,
        file_type TEXT NOT NULL,
        tag TEXT,
        status TEXT NOT NULL DEFAULT 'indexed',
        error TEXT,
        indexed_at TEXT
    );

    CREATE INDEX IF NOT EXISTS idx_files_hash ON files(content_hash);
    CREATE INDEX IF NOT EXISTS idx_files_folder ON files(folder_id);

    CREATE TABLE IF NOT EXISTS chunks (
        id INTEGER PRIMARY KEY,
        file_id INTEGER NOT NULL REFERENCES files(id) ON DELETE CASCADE,
        position INTEGER NOT NULL,
        page INTEGER,
        text TEXT NOT NULL,
        word_count INTEGER NOT NULL,
        embedding BLOB,
        UNIQUE (file_id, position)
    );

    CREATE INDEX IF NOT EXISTS idx_chunks_file ON chunks(file_id);
    """,
}

SCHEMA_VERSION = max(MIGRATIONS)


def connect(data_dir: Path = DEFAULT_DATA_DIR) -> sqlite3.Connection:
    """Open the Lectern database, creating it and its tables if needed."""
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(data_dir / DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    load_vector_extension(conn)
    migrate(conn)
    return conn


def load_vector_extension(conn: sqlite3.Connection) -> None:
    """Load the sqlite-vector extension bundled with the sqlite_vector package."""
    try:
        ext_path = importlib.resources.files("sqlite_vector.binaries") / "vector"
        conn.enable_load_extension(True)
        conn.load_extension(str(ext_path))
        conn.enable_load_extension(False)
    except (AttributeError, ModuleNotFoundError, sqlite3.OperationalError) as exc:
        raise DatabaseError(f"Could not load the sqlite-vector extension: {exc}") from exc


def migrate(conn: sqlite3.Connection) -> None:
    """Apply any migrations newer than the version stored in the database."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
    )
    row = conn.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()
    current = int(row["value"]) if row else 0

    for version in sorted(MIGRATIONS):
        if version <= current:
            continue
        conn.executescript(MIGRATIONS[version])
        if version == 1:
            # Tell sqlite-vector which column holds vectors and how to compare them.
            conn.execute(
                "SELECT vector_init('chunks', 'embedding', ?)",
                (f"type=FLOAT32,dimension={EMBEDDING_DIM},distance=COSINE",),
            )
        conn.execute(
            "INSERT OR REPLACE INTO meta (key, value) VALUES ('schema_version', ?)",
            (str(version),),
        )
        conn.commit()