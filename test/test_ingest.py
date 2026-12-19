from pathlib import Path
from lectern.db import connect
from lectern.ingest import ingest_file,index_folder,add_folder,remove_folder
from lectern.config import status


def test_ingest_md_indexes_file(tmp_path):
    note = tmp_path / "note.md"
    note.write_text("Photosynthesis uses light. Chlorophyll absorbs it.", encoding="utf-8")
    conn = connect(tmp_path / "data")

    status = ingest_file(conn, note)

    assert status == "indexed"
    files = conn.execute("SELECT status, file_type FROM files").fetchall()
    assert len(files) == 1
    assert files[0]["status"] == "indexed"
    assert files[0]["file_type"] == "md"
    conn.close()


def test_ingest_pdf_indexes_two_pages(tmp_path):
    conn = connect(tmp_path / "data")

    status = ingest_file(conn, Path("test/fixtures/sample.pdf"))

    assert status == "indexed"
    rows = conn.execute(
        "SELECT page, text FROM chunks ORDER BY position"
    ).fetchall()
    assert len(rows) == 2
    assert rows[0]["page"] == 1
    assert "photosynthesis" in rows[0]["text"].lower()
    assert rows[1]["page"] == 2
    assert "chlorophyll" in rows[1]["text"].lower()
    conn.close()

def test_index_folder_indexes_supported_files_only(tmp_path):
    folder = tmp_path / "notes"
    folder.mkdir()
    (folder / "biology.md").write_text("Photosynthesis uses light.", encoding="utf-8")
    (folder / "cells.txt").write_text("Cells have a nucleus.", encoding="utf-8")
    (folder / "diagram.png").write_bytes(b"not really a png")
    conn = connect(tmp_path / "data")

    counts = index_folder(conn, folder)

    assert counts == {"indexed": 2, "skipped": 0, "failed": 0}
    rows = conn.execute("SELECT path FROM files").fetchall()
    assert len(rows) == 2
    conn.close()

def test_add_folder_registers_once(tmp_path):
    folder = tmp_path / "Biology Notes"
    folder.mkdir()
    conn = connect(tmp_path / "data")

    first = add_folder(conn, folder)
    second = add_folder(conn, folder)

    assert first == "biology-notes"
    assert second == "biology-notes"
    rows = conn.execute("SELECT path, tag FROM folders").fetchall()
    assert len(rows) == 1
    conn.close()


def test_remove_folder_clears_files_and_chunks(tmp_path):
    folder = tmp_path / "notes"
    folder.mkdir()
    (folder / "biology.md").write_text("Photosynthesis uses light.", encoding="utf-8")
    conn = connect(tmp_path / "data")

    add_folder(conn, folder)
    index_folder(conn, folder)
    assert status(conn)["files"] == 1

    removed = remove_folder(conn, folder)

    assert removed is True
    s = status(conn)
    assert s["folders"] == 0
    assert s["files"] == 0
    assert s["chunks"] == 0
    assert (folder / "biology.md").exists()
    conn.close()