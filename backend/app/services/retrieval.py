import logging
import os
import re
import threading
import time
from collections import OrderedDict
from functools import lru_cache

from langchain_core.documents import Document
from rank_bm25 import BM25Plus

from app.database.store import (
    DEFAULT_USER_ID,
    get_chunks_collection,
    get_documents_collection,
    get_vector_store,
)

logger = logging.getLogger(__name__)

DENSE_K = 20          # candidates from vector search
SPARSE_K = 20         # candidates from BM25 keyword search
RRF_K = 60            # standard reciprocal-rank-fusion constant
RERANK_POOL = 15      # fused candidates sent to the reranker
FINAL_K = 6           # chunks given to the LLM

# The reranker is off by default (too heavy for a free 0.1-CPU host).
# Set ENABLE_RERANKER=true in .env to use it locally.
USE_RERANKER = os.getenv("ENABLE_RERANKER", "false").lower() == "true"
RERANK_MODEL = "Xenova/ms-marco-MiniLM-L-6-v2"

_STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "with",
    "is", "are", "was", "were", "be", "what", "which", "who", "how", "do",
    "does", "did", "this", "that", "these", "those", "it", "its", "as",
    "at", "by", "from", "me", "my", "can", "you", "u", "tell", "about",
}
_TOKEN = re.compile(r"[a-z0-9]+")


def _tokenize(text):
    return [t for t in _TOKEN.findall(text.lower()) if t not in _STOPWORDS]


# ---------- keyword index (cached per user + document set) ----------

_CORPUS_CACHE = OrderedDict()
_CACHE_MAX = 32
_CACHE_LOCK = threading.Lock()
_RERANK_STATE = {"ok": True}


def _resolve_doc_ids(user_id, doc_ids):
    """Documents this user owns (optionally narrowed to doc_ids)."""
    records = get_documents_collection().find(
        {"user_id": user_id}, projection={"_id": True, "chunks": True}
    )
    owned = {r["_id"]: r.get("chunks", 0) for r in records}

    if doc_ids:
        wanted = set(doc_ids)
        owned = {doc_id: n for doc_id, n in owned.items() if doc_id in wanted}

    return owned


def _load_chunks(user_id, doc_ids):
    cursor = get_chunks_collection().find(
        {"metadata.user_id": user_id, "metadata.doc_id": {"$in": doc_ids}},
        projection={"content": True, "metadata": True},
    )

    chunks = []
    for item in cursor:
        text = item.get("content") or ""
        if text:
            chunks.append(
                Document(page_content=text, metadata=item.get("metadata") or {})
            )

    logger.info("Loaded %d chunks for keyword index", len(chunks))
    return chunks


def _get_corpus(user_id, owned):
    key = (user_id, tuple(sorted(owned.items())))

    with _CACHE_LOCK:
        if key in _CORPUS_CACHE:
            _CORPUS_CACHE.move_to_end(key)
            return _CORPUS_CACHE[key]

    chunks = _load_chunks(user_id, list(owned))
    tokens = [_tokenize(chunk.page_content) for chunk in chunks]
    bm25 = BM25Plus(tokens) if any(tokens) else None

    with _CACHE_LOCK:
        _CORPUS_CACHE[key] = (chunks, bm25)
        while len(_CORPUS_CACHE) > _CACHE_MAX:
            _CORPUS_CACHE.popitem(last=False)

    return chunks, bm25


# ---------- the retrieval stages ----------

def _dense(query, user_id, doc_ids):
    flt = {"user_id": user_id, "doc_id": {"$in": doc_ids}}
    return get_vector_store().similarity_search(query, k=DENSE_K, filter=flt)


def _sparse(query, chunks, bm25):
    if bm25 is None:
        return []

    query_tokens = _tokenize(query)
    if not query_tokens:
        return []

    scores = bm25.get_scores(query_tokens)
    order = sorted(range(len(chunks)), key=lambda i: scores[i], reverse=True)
    return [chunks[i] for i in order[:SPARSE_K] if scores[i] > 0]


def _doc_key(doc):
    return (doc.metadata.get("doc_id"), doc.metadata.get("page"), doc.page_content)


def _rrf(rankings):
    """Reciprocal Rank Fusion: merge ranked lists without comparing raw scores."""
    scores, by_key = {}, {}

    for ranking in rankings:
        for rank, doc in enumerate(ranking):
            key = _doc_key(doc)
            by_key[key] = doc
            scores[key] = scores.get(key, 0.0) + 1.0 / (RRF_K + rank + 1)

    return [by_key[key] for key in sorted(scores, key=scores.get, reverse=True)]


@lru_cache(maxsize=1)
def _get_reranker():
    from fastembed.rerank.cross_encoder import TextCrossEncoder

    logger.info("Loading reranker model...")
    return TextCrossEncoder(
        model_name=RERANK_MODEL,
        cache_dir=os.getenv("FASTEMBED_CACHE") or None,
        threads=1,
    )


def _rerank(query, docs):
    if not USE_RERANKER or not _RERANK_STATE["ok"] or len(docs) <= 1:
        return docs

    try:
        scores = list(_get_reranker().rerank(query, [d.page_content for d in docs]))
        ranked = sorted(zip(docs, scores), key=lambda pair: pair[1], reverse=True)
        return [doc for doc, _ in ranked]
    except Exception:
        logger.warning("Reranker unavailable, keeping fused order", exc_info=True)
        _RERANK_STATE["ok"] = False
        return docs


# ---------- public entry point ----------

def hybrid_search(query, user_id=DEFAULT_USER_ID, doc_ids=None):
    owned = _resolve_doc_ids(user_id, doc_ids)

    if not owned:
        return []

    ids = list(owned)
    started = time.perf_counter()

    dense = _dense(query, user_id, ids)
    chunks, bm25 = _get_corpus(user_id, owned)
    sparse = _sparse(query, chunks, bm25)

    fused = _rrf([dense, sparse])[:RERANK_POOL]
    final = _rerank(query, fused)[:FINAL_K]

    logger.info(
        "Hybrid search: dense=%d sparse=%d fused=%d final=%d in %.2fs",
        len(dense), len(sparse), len(fused), len(final),
        time.perf_counter() - started,
    )

    return final