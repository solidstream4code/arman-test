"""Vector store with interchangeable backends (config.VECTOR_BACKEND).

The public interface is TEXT-based so the backend can own embedding:

  reindex(rows)                     rows: dicts of product metadata + "_text"
  search(query_text, k, max_dist)   -> list of metadata dicts + "distance"

- "upstash" : Upstash Vector (cloud). Embeds server-side — the VM sends text
              only, so no embedding model runs locally. Best for tiny hosts.
- "memory"  : in-process numpy cosine (embeds locally via fastembed).
- "weaviate": Weaviate embedded/Cloud (embeds locally via fastembed).

"distance" is normalised so lower = closer, and MAX_DISTANCE applies across
backends (for Upstash, distance = 1 - similarity_score).
"""
import logging

import config

log = logging.getLogger("assistant.vectorstore")


def _meta(row):
    """Product metadata without the internal embedding text."""
    return {k: v for k, v in row.items() if k != "_text"}


# ===========================================================================
# Upstash Vector (server-side embeddings)
# ===========================================================================
_upstash = None


def _up_index():
    global _upstash
    if _upstash is None:
        from upstash_vector import Index

        _upstash = Index(
            url=config.UPSTASH_VECTOR_REST_URL,
            token=config.UPSTASH_VECTOR_REST_TOKEN,
        )
    return _upstash


def _up_reindex(rows):
    idx = _up_index()
    try:
        idx.reset()  # wipe old data so removed products don't linger
    except Exception:
        log.warning("upstash reset failed (continuing)", exc_info=True)
    vectors = [
        {"id": str(r["product_id"]), "data": r["_text"], "metadata": _meta(r)}
        for r in rows
    ]
    for i in range(0, len(vectors), 100):  # batch upserts
        idx.upsert(vectors=vectors[i : i + 100])
    return len(vectors)


def _up_search(query_text, k, max_distance):
    idx = _up_index()
    res = idx.query(data=query_text, top_k=k, include_metadata=True)
    out = []
    for m in res:
        score = getattr(m, "score", None)
        dist = None if score is None else (1.0 - float(score))
        if dist is not None and dist > max_distance:
            continue
        row = dict(getattr(m, "metadata", None) or {})
        row["distance"] = dist
        out.append(row)
    return out


# ===========================================================================
# In-memory backend (numpy + local fastembed)
# ===========================================================================
_mem = {"rows": [], "matrix": None}


def _mem_reindex(rows):
    import numpy as np

    import embeddings

    texts = [r["_text"] for r in rows]
    vecs = embeddings.embed_documents(texts) if texts else []
    if vecs:
        arr = np.asarray(vecs, dtype="float32")
        norms = np.linalg.norm(arr, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        _mem["matrix"] = arr / norms
    else:
        _mem["matrix"] = None
    _mem["rows"] = [_meta(r) for r in rows]
    return len(rows)


def _mem_search(query_text, k, max_distance):
    import numpy as np

    import embeddings

    if _mem["matrix"] is None or not _mem["rows"]:
        return []
    q = np.asarray(embeddings.embed_query(query_text), dtype="float32")
    q = q / (np.linalg.norm(q) or 1.0)
    sims = _mem["matrix"] @ q
    out = []
    for i in np.argsort(-sims)[:k]:
        dist = float(1.0 - sims[int(i)])
        if dist > max_distance:
            continue
        row = dict(_mem["rows"][int(i)])
        row["distance"] = dist
        out.append(row)
    return out


# ===========================================================================
# Weaviate backend (embedded or Cloud; local fastembed)
# ===========================================================================
_client = None


def _wv_client():
    global _client
    if _client is not None:
        return _client
    import weaviate
    import weaviate.classes as wvc

    if config.WEAVIATE_URL:
        auth = (
            wvc.init.Auth.api_key(config.WEAVIATE_API_KEY)
            if config.WEAVIATE_API_KEY
            else None
        )
        _client = weaviate.connect_to_weaviate_cloud(
            cluster_url=config.WEAVIATE_URL, auth_credentials=auth
        )
    else:
        _client = weaviate.connect_to_embedded(
            persistence_data_path=config.WEAVIATE_PERSIST
        )
    return _client


def _wv_reindex(rows):
    import weaviate.classes as wvc

    import embeddings

    vecs = embeddings.embed_documents([r["_text"] for r in rows]) if rows else []
    c = _wv_client()
    if c.collections.exists(config.WEAVIATE_CLASS):
        c.collections.delete(config.WEAVIATE_CLASS)
    c.collections.create(
        config.WEAVIATE_CLASS,
        vectorizer_config=wvc.config.Configure.Vectorizer.none(),
    )
    coll = c.collections.get(config.WEAVIATE_CLASS)
    with coll.batch.dynamic() as batch:
        for row, vec in zip(rows, vecs):
            batch.add_object(properties=_meta(row), vector=vec)
    return len(rows)


def _wv_search(query_text, k, max_distance):
    import weaviate.classes as wvc

    import embeddings

    c = _wv_client()
    if not c.collections.exists(config.WEAVIATE_CLASS):
        return []
    vec = embeddings.embed_query(query_text)
    coll = c.collections.get(config.WEAVIATE_CLASS)
    res = coll.query.near_vector(
        near_vector=vec, limit=k,
        return_metadata=wvc.query.MetadataQuery(distance=True),
    )
    out = []
    for o in res.objects:
        dist = o.metadata.distance
        if dist is not None and dist > max_distance:
            continue
        row = dict(o.properties)
        row["distance"] = dist
        out.append(row)
    return out


# ===========================================================================
# Public interface (dispatches on the configured backend)
# ===========================================================================
def reindex(rows):
    if config.VECTOR_BACKEND == "upstash":
        return _up_reindex(rows)
    if config.VECTOR_BACKEND == "memory":
        return _mem_reindex(rows)
    return _wv_reindex(rows)


def search(query_text, k=None, max_distance=None):
    k = k or config.TOP_K
    max_distance = config.MAX_DISTANCE if max_distance is None else max_distance
    if config.VECTOR_BACKEND == "upstash":
        return _up_search(query_text, k, max_distance)
    if config.VECTOR_BACKEND == "memory":
        return _mem_search(query_text, k, max_distance)
    return _wv_search(query_text, k, max_distance)
