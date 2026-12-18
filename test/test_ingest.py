from pathlib import Path
from lectern.db import connect
from lectern.ingest import ingest_file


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