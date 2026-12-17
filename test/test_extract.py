from lectern.extract import extract_text,extract_pdf_pages,NoTextLayerError,clean_pages
from pypdf import PdfWriter
from pathlib import Path
import pytest


def test_read_file_txt(tmp_path):
    f = tmp_path/"note.txt"
    f.write_text("Hello world",encoding="utf-8")
    assert extract_text(f) == "Hello world"
def test_read_file_md(tmp_path):
    f = tmp_path / "note.md"
    f.write_text("# Hello",encoding="utf-8")
    assert extract_text(f) == "# Hello"


def test_blank_pdf_raises_no_text_error(tmp_path):
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    path = tmp_path / "blank.pdf"
    with open(path, "wb") as f:
        writer.write(f)
    with pytest.raises(NoTextLayerError):
        extract_pdf_pages(path)

def test_text_pdf_returns_pages():
    pages = extract_pdf_pages(Path("test/fixtures/sample.pdf"))
    assert len(pages) >= 1
    assert pages[0][0] == 1
    assert "Your word" in pages[0][1]


SAMPLE = [
    (1, "Title\nText one\nFooter"),
    (2, "Title\nText two\nFooter"),
    (3, "Footer"),
]


def test_clean_removes_footer_on_every_page():
    cleaned = clean_pages(SAMPLE)
    assert all("Footer" not in text for _, text in cleaned)


def test_clean_keeps_unique_lines():
    cleaned = dict(clean_pages(SAMPLE))
    assert "Text one" in cleaned[1]
    assert "Text two" in cleaned[2]


def test_clean_drops_page_that_becomes_empty():
    cleaned = clean_pages(SAMPLE)
    assert [number for number, _ in cleaned] == [1, 2]


def test_clean_keeps_page_numbers():
    cleaned = clean_pages(SAMPLE)
    assert cleaned[0][0] == 1
    assert cleaned[1][0] == 2