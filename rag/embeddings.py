"""Local text embeddings via fastembed (ONNX runtime, CPU-friendly).

fastembed keeps the image small and cold-starts fast on free hosting because it
avoids the heavyweight torch stack. The model is downloaded once and cached.
"""
import logging

import config

log = logging.getLogger("assistant.embeddings")

_model = None


def _get_model():
    global _model
    if _model is None:
        from fastembed import TextEmbedding

        log.info("Loading embedding model %s ...", config.EMBED_MODEL)
        _model = TextEmbedding(model_name=config.EMBED_MODEL)
        log.info("Embedding model ready.")
    return _model


def embed_documents(texts):
    """Embed a list of document strings -> list of float vectors."""
    return [list(map(float, v)) for v in _get_model().embed(list(texts))]


def embed_query(text):
    """Embed a single search query. bge models benefit from an instruction prefix."""
    prefixed = f"{config.QUERY_PREFIX}{text}"
    return list(map(float, next(_get_model().embed([prefixed]))))
