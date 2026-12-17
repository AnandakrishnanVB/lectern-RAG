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