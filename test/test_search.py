from lectern.search import embed_query
from lectern.db import connect
from lectern.ingest import ingest_file
from lectern.search import list_documents,status
from pathlib import Path


def test_embed_query_returns_384_floats():
    vector = embed_query("What is photosynthesis?")
    assert len(vector) == 384

def test_list_documents_shows_indexed_file(tmp_path):
    conn = connect(tmp_path / "data")
    ingest_file(conn, Path("test/fixtures/sample.pdf"))

    docs = list_documents(conn)
    print(docs)

    assert len(docs) == 1
    assert docs[0]["type"] == "pdf"
    assert docs[0]["status"] == "indexed"
    assert docs[0]["count"] == 2
    conn.close()

def test_status_on_empty_database(tmp_path):
    conn = connect(tmp_path / "data")
    s = status(conn)
    assert s["folders"] == 0
    assert s["files"] == 0
    assert s["chunks"] == 0
    assert s["vectors"] == 0
    assert s["db_bytes"] > 0
    conn.close()