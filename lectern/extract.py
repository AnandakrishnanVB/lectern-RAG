from pypdf import PdfReader
from pypdf.errors import PdfReadError
from pathlib import Path


class NoTextLayerError(ValueError):
    """Raised when a PDF has no extractable text, usually because it is a scan."""



def extract_text(path:Path) -> str:
    if path.suffix not in (".md",".txt",".pdf"):
        raise ValueError(f"Unsupported file type :{path.suffix}")
    if path.suffix in (".md",".txt"):
        return path.read_text(encoding="utf-8")

def extract_pdf_pages(path: Path) -> list[tuple[int,str]]:
    pages = []
    try:
        reader = PdfReader(path)

        for number,page in enumerate(reader.pages,start=1):
            text = page.extract_text().strip()
            if text:
                pages.append((number,text))
    except PdfReadError as exc:
        raise ValueError(f"Could not read PDF {path.name}") from exc
    if not pages:
        raise NoTextLayerError(f"No extractable text in {path.name}")
    return pages

def clean_pages(pages: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """Remove lines that repeat on more than half the pages, and drop pages left empty."""
    counts: dict[str, int] = {}
    for _, text in pages:
        lines = {line.strip() for line in text.splitlines() if line.strip()}
        for line in lines:
            counts[line] = counts.get(line, 0) + 1

    threshold = len(pages) / 2
    repeated = {line for line, n in counts.items() if n > threshold}

    cleaned = []
    for number, text in pages:
        kept = [
            line.strip()
            for line in text.splitlines()
            if line.strip() and line.strip() not in repeated
        ]
        joined = "\n".join(kept)
        if joined:
            cleaned.append((number, joined))
    return cleaned