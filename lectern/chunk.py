"""Split text into chunks that can be embedded and searched on their own."""

from __future__ import annotations

import re
from dataclasses import dataclass

# all-MiniLM-L6-v2 reads about 256 tokens. 150 words is roughly 200 tokens,
# so each chunk stays inside that limit.
DEFAULT_MAX_WORDS = 150
DEFAULT_OVERLAP_WORDS = 30

@dataclass(frozen=True)
class Chunk:
    text: str
    position: int
    word_count: int

def _word_count(text: str) -> int:
    return len(text.split())


def _paragraphs(text: str) -> list[str]:
    """Split on blank lines and drop empty pieces."""
    return [par.strip() for par in re.split(r"\n\s*\n",text) if par.strip()]

def _split_long(paragraph: str,max_words:int) -> list[str]:
    """Cut one oversized paragraph into groups of max_words words."""
    words = paragraph.split()
    pieces = []
    for i in range(0,len(words),max_words):
        pieces.append(" ".join(words[i:i+max_words]))
    return pieces

def chunk_text(
        text:str,
        max_words:int = DEFAULT_MAX_WORDS,
        overlap_words:int = DEFAULT_OVERLAP_WORDS) -> list[Chunk]:
    """Split text into chunks of whole paragraphs, repeating some text between chunks."""
    if max_words <= 0:
        raise ValueError("max_words must be greater than zero.")
    if not 0 <= overlap_words < max_words:
        raise ValueError("overlap_words must be atleast zero and smaller than max_words")

    paragraphs = _paragraphs(text)
    pieces = []
    for par in paragraphs:
        if _word_count(par) > max_words:
            pieces.extend(_split_long(par,max_words))
        else:
            pieces.append(par)
    groups = []
    current = [] 
    for piece in pieces:
        piece_words = piece.split()
        if current and len(current) + len(piece_words) > max_words:
            groups.append(current)
            current = current[-overlap_words:] if overlap_words else []
            
            if len(current) + len(piece_words) > max_words:
                current = []
        current = current + piece_words
    if current:
        groups.append(current)

    return [
        Chunk(text=" ".join(words), position=i, word_count=len(words))
        for i, words in enumerate(groups)
    ]

def extract_text(path:Path) -> str:
    if path.suffix not in (".md",".txt",".pdf"):
        raise ValueError(f"Unsupported file type :{path.suffix}")
    if path.suffix in (".md",".txt"):
        return path.read_text(encoding="utf-8")