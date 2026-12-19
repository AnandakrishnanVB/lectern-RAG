from pathlib import Path
from lectern.config import default_folder_location,load_config,status
from lectern.db import connect

def test_default_location_ends_in_desktop():
    location = default_folder_location()
    assert isinstance(location, Path)
    assert location.name == "Desktop"

def test_load_config_returns_defaults(tmp_path):
    settings = load_config(tmp_path)
    assert settings["chunk_size"] == 150
    assert settings["top_k"] == 5


def test_load_config_reads_file_overrides(tmp_path):
    (tmp_path / "config.toml").write_text("top_k = 10\n", encoding="utf-8")
    settings = load_config(tmp_path)
    assert settings["top_k"] == 10
    assert settings["chunk_size"] == 150

def test_status_on_empty_database(tmp_path):
    conn = connect(tmp_path / "data")
    s = status(conn)
    assert s["folders"] == 0
    assert s["files"] == 0
    assert s["chunks"] == 0
    assert s["vectors"] == 0
    assert s["db_bytes"] > 0
    conn.close()