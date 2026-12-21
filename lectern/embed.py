_model = None
_device = None

def _get_model(device: str = "cpu"):
    global _model,_device
    if _model is None or _device != device:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer("all-MiniLM-L6-v2",device=device)
        _device = device
    return _model

def embed_texts(text: list[str],device:str = "cpu") -> list[list[float]]:
    embed = _get_model(device).encode(text, batch_size=64,show_progress_bar=True,normalize_embeddings=True)#New changes made -> batch_size = 64,show_progress_bar=True,normalize_embeddings=True
    return embed.tolist()