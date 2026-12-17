from lectern.chunk import extract_text



def test_read_file_txt(tmp_path):
    f = tmp_path/"note.txt"
    f.write_text("Hello world",encoding="utf-8")
    assert extract_text(f) == "Hello world"
def test_read_file_md(tmp_path):
    f = tmp_path / "note.md"
    f.write_text("# Hello",encoding="utf-8")
    assert extract_text(f) == "# Hello"