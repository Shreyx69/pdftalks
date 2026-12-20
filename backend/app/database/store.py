import logging
from functools import lru_cache

from astrapy import DataAPIClient
from langchain_astradb import AstraDBVectorStore
from langchain_huggingface import HuggingFaceEmbeddings

from app.core.config import (
    ASTRA_DB_APPLICATION_TOKEN,
    ASTRA_DB_API_ENDPOINT,
    ASTRA_DB_NAMESPACE,
)

logger = logging.getLogger(__name__)

VECTOR_COLLECTION = "pdfquery_collection"
DOCUMENTS_COLLECTION = "pdftalks_documents"

# Until we add accounts (Phase 3), everyone is the same user
DEFAULT_USER_ID = "public"


@lru_cache(maxsize=1)
def get_embeddings():
    logger.info("Loading embedding model...")
    return HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )


@lru_cache(maxsize=1)
def get_vector_store():
    logger.info("Connecting to Astra vector store...")
    return AstraDBVectorStore(
        collection_name=VECTOR_COLLECTION,
        embedding=get_embeddings(),
        api_endpoint=ASTRA_DB_API_ENDPOINT,
        token=ASTRA_DB_APPLICATION_TOKEN,
        namespace=ASTRA_DB_NAMESPACE,
    )


@lru_cache(maxsize=1)
def get_documents_collection():
    """Small collection that remembers which PDFs each user uploaded."""
    client = DataAPIClient(ASTRA_DB_APPLICATION_TOKEN)
    database = client.get_database(
        ASTRA_DB_API_ENDPOINT,
        keyspace=ASTRA_DB_NAMESPACE or None,
    )

    if DOCUMENTS_COLLECTION not in database.list_collection_names():
        database.create_collection(DOCUMENTS_COLLECTION)

    return database.get_collection(DOCUMENTS_COLLECTION)

@lru_cache(maxsize=1)
def get_chunks_collection():
    client = DataAPIClient(ASTRA_DB_APPLICATION_TOKEN)

    database = client.get_database(
        ASTRA_DB_API_ENDPOINT,
        keyspace=ASTRA_DB_NAMESPACE or None,
    )

    return database.get_collection(VECTOR_COLLECTION)