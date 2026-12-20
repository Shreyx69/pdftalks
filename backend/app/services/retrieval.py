import logging
import re

from langchain_core.documents import Document
from rank_bm25 import BM25Plus

from app.database.store import (
    DEFAULT_USER_ID,
    get_chunks_collection,
    get_vector_store,
)

logger = logging.getLogger(__name__)

DENSE_K = 20
SPARSE_K = 20
FINAL_K = 6

STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to",
    "in", "on", "for", "with", "is", "are",
    "was", "were", "be", "what", "which", "who",
    "how", "do", "does", "did", "this", "that",
}

TOKEN = re.compile(r"[a-z0-9]+")


def tokenize(text):
    return [
        word for word in TOKEN.findall(text.lower())
        if word not in STOPWORDS
    ]


def load_chunks(user_id, doc_ids):
    collection = get_chunks_collection()

    cursor = collection.find(
        {
            "metadata.user_id": user_id,
            "metadata.doc_id": {"$in": doc_ids},
        },
        projection={
            "content": True,
            "metadata": True,
        },
    )

    documents = []

    for item in cursor:
        content = item.get("content", "")

        if content:
            documents.append(
                Document(
                    page_content=content,
                    metadata=item.get("metadata", {}),
                )
            )

    logger.info("Loaded %d chunks", len(documents))

    return documents


def dense_search(query, user_id, doc_ids):
    return get_vector_store().similarity_search(
        query,
        k=DENSE_K,
        filter={
            "user_id": user_id,
            "doc_id": {"$in": doc_ids},
        },
    )


def sparse_search(query, documents):
    if not documents:
        return []

    tokenized = [
        tokenize(doc.page_content)
        for doc in documents
    ]

    if not any(tokenized):
        return []

    bm25 = BM25Plus(tokenized)

    query_tokens = tokenize(query)

    if not query_tokens:
        return []

    scores = bm25.get_scores(query_tokens)

    ranked = sorted(
        range(len(documents)),
        key=lambda i: scores[i],
        reverse=True,
    )

    return [
        documents[i]
        for i in ranked[:SPARSE_K]
        if scores[i] > 0
    ]


def doc_key(doc):
    return (
        doc.metadata.get("doc_id"),
        doc.metadata.get("page"),
        doc.page_content,
    )


def reciprocal_rank_fusion(rankings):
    scores = {}
    documents = {}

    for ranking in rankings:
        for rank, doc in enumerate(ranking):
            key = doc_key(doc)

            documents[key] = doc

            scores[key] = scores.get(key, 0) + (
                1 / (60 + rank + 1)
            )

    return [
        documents[key]
        for key in sorted(
            scores,
            key=scores.get,
            reverse=True,
        )
    ]


def rerank(query, documents):
    if not documents:
        return []

    try:
        from sentence_transformers import CrossEncoder

        model = CrossEncoder(
            "cross-encoder/ms-marco-MiniLM-L-6-v2"
        )

        scores = model.predict(
            [
                (query, doc.page_content)
                for doc in documents[:15]
            ]
        )

        ranked = sorted(
            zip(documents[:15], scores),
            key=lambda x: x[1],
            reverse=True,
        )

        return [doc for doc, score in ranked[:FINAL_K]]

    except Exception:
        logger.exception("Reranking failed")

        return documents[:FINAL_K]


def hybrid_search(
    query,
    user_id=DEFAULT_USER_ID,
    doc_ids=None,
):
    if not doc_ids:
        return []

    dense = dense_search(
        query,
        user_id,
        doc_ids,
    )

    chunks = load_chunks(
        user_id,
        doc_ids,
    )

    sparse = sparse_search(
        query,
        chunks,
    )

    fused = reciprocal_rank_fusion(
        [dense, sparse]
    )

    logger.info(
        "Hybrid Search: dense=%d sparse=%d fused=%d",
        len(dense),
        len(sparse),
        len(fused),
    )

    return rerank(
        query,
        fused[:15],
    )