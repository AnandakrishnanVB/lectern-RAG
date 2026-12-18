from lectern.embed import embed_texts


def test_embed_returns_one_vector_per_text():
    vectors = embed_texts(["Photosynthesis uses light.", "Chlorophyll absorbs it."])
    assert len(vectors) == 2
    assert all(len(v) == 384 for v in vectors)