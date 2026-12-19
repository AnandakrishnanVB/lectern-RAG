import sys
from pathlib import Path
import sqlite3

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

DEFAULT_DATA_DIR = Path(".lectern")
CONFIG_NAME = "config.toml"

DEFAULTS = {
    "chunk_size": 150,
    "overlap": 30,
    "top_k": 5,
}


def default_folder_location() -> Path:
    """Return the Desktop folder where new folders are created, following OneDrive redirection on Windows."""
    onedrive_desktop = Path.home() / "OneDrive" / "Desktop"
    if onedrive_desktop.exists():
        return onedrive_desktop
    return Path.home() / "Desktop"

def load_config(data_dir: Path = DEFAULT_DATA_DIR) -> dict:
    """Return the settings from config.toml in data_dir, filling any missing key with its default."""
    settings = dict(DEFAULTS)
    config_file = Path(data_dir) / CONFIG_NAME
    if config_file.exists():
        with open(config_file, "rb") as f:
            settings.update(tomllib.load(f))
    return settings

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