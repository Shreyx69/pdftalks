import os
from functools import lru_cache

from astrapy import DataAPIClient
from fastembed import TextEmbedding
from langchain_astradb import AstraDBVectorStore
from langchain_core.embeddings import Embeddings

from app.core.config import (
    ASTRA_DB_APPLICATION_TOKEN,
    ASTRA_DB_API_ENDPOINT,
    ASTRA_DB_NAMESPACE,
)

VECTOR_COLLECTION = "pdfquery_collection"
DOCUMENTS_COLLECTION = "pdftalks_documents"
DEFAULT_USER_ID = "public"

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


class FastEmbedEmbeddings(Embeddings):
    """all-MiniLM-L6-v2 through ONNX instead of PyTorch (a fraction of the RAM)."""

    def __init__(self, model_name: str = EMBEDDING_MODEL):
        self._model = TextEmbedding(
            model_name=model_name,
            cache_dir=os.getenv("FASTEMBED_CACHE") or None,
            threads=1,
        )

    def embed_documents(self, texts):
        return [v.tolist() for v in self._model.embed(texts, batch_size=16)]

    def embed_query(self, text):
        return next(iter(self._model.embed([text]))).tolist()


@lru_cache(maxsize=1)
def get_embeddings():
    return FastEmbedEmbeddings()


@lru_cache(maxsize=1)
def get_vector_store():
    return AstraDBVectorStore(
        collection_name=VECTOR_COLLECTION,
        embedding=get_embeddings(),
        api_endpoint=ASTRA_DB_API_ENDPOINT,
        token=ASTRA_DB_APPLICATION_TOKEN,
        namespace=ASTRA_DB_NAMESPACE,
    )


def _database():
    client = DataAPIClient(ASTRA_DB_APPLICATION_TOKEN)
    return client.get_database(
        ASTRA_DB_API_ENDPOINT, keyspace=ASTRA_DB_NAMESPACE or None
    )


@lru_cache(maxsize=1)
def get_documents_collection():
    database = _database()

    if DOCUMENTS_COLLECTION not in database.list_collection_names():
        database.create_collection(DOCUMENTS_COLLECTION)

    return database.get_collection(DOCUMENTS_COLLECTION)


@lru_cache(maxsize=1)
def get_chunks_collection():
    """Raw handle on the chunk collection (used for BM25 keyword search)."""
    return _database().get_collection(VECTOR_COLLECTION)