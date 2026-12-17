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
