import array

from lectern.db import SCHEMA_VERSION, connect


def test_creates_tables_and_version(tmp_path):
    conn = connect(tmp_path)
    tables = {r["name"] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert {"meta", "folders", "files", "chunks"} <= tables
    version = conn.execute(
        "SELECT value FROM meta WHERE key = 'schema_version'").fetchone()["value"]
    assert int(version) == SCHEMA_VERSION
    conn.close()


def test_connecting_twice_is_safe(tmp_path):
    connect(tmp_path).close()
    connect(tmp_path).close()


def test_deleting_file_removes_chunks(tmp_path):
    conn = connect(tmp_path)
    conn.execute("INSERT INTO folders (path) VALUES ('/notes')")
    conn.execute(
        "INSERT INTO files (folder_id, path, content_hash, file_type) "
        "VALUES (1, '/notes/a.md', 'abc', 'md')")
    vector = bytes(array.array("f", [0.1] * 384))
    conn.execute(
        "INSERT INTO chunks (file_id, position, text, word_count, embedding) "
        "VALUES (1, 0, 'hello', 1, ?)", (vector,))
    conn.commit()

    conn.execute("DELETE FROM files WHERE id = 1")
    conn.commit()
    count = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
    assert count == 0
    conn.close()
