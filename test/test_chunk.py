import pytest
from lectern.chunk import _word_count,_paragraphs,_split_long,Chunk,chunk_text

def test_count():
    assert _word_count("Hello how are you") == 4
    assert _word_count("") == 0
def test_paragraph():
    para_list = ['First paragraph.', 'Second paragraph.', 'Third paragraph.']
    assert _paragraphs("First paragraph.\n\n\nSecond paragraph.\n      \n   Third paragraph.") == para_list

def test_split_long():
    paragraph = " ".join(["word"] * 450)
    result = _split_long(paragraph, 150)
    assert len(result) == 3
    assert all(len(p.split()) == 150 for p in result)
def test_chunk():
    c = Chunk("Hello world",0,2)
    assert c.text == "Hello world"
    assert c.position == 0
    assert c.word_count == 2


def test_chunk_text_rejects_zero_max_words():
    with pytest.raises(ValueError):
        chunk_text("some text", max_words=0)


def test_chunk_text_rejects_bad_overlap():
    with pytest.raises(ValueError):
        chunk_text("some text", max_words=5, overlap_words=5)


def test_chunk_text_short_text_is_one_chunk():
    chunks = chunk_text("one two three four\n\nfive six seven", max_words=8, overlap_words=0)
    assert len(chunks) == 1
    assert chunks[0].position == 0
    assert chunks[0].word_count == 7


def test_chunk_text_overlap_repeats_words():
    chunks = chunk_text("one two three four\n\nfive six seven", max_words=3, overlap_words=1)
    assert len(chunks) == 3
    assert chunks[0].text == "one two three"
    assert chunks[1].text == "three four"
    assert chunks[2].text == "five six seven"


def test_chunk_text_positions_count_from_zero():
    chunks = chunk_text("a b c d e f", max_words=2, overlap_words=0)
    assert [c.position for c in chunks] == [0, 1, 2]


def test_chunk_text_no_chunk_exceeds_max_words():
    text = " ".join(["word"] * 500)
    chunks = chunk_text(text, max_words=150, overlap_words=30)
    assert all(c.word_count <= 150 for c in chunks)

