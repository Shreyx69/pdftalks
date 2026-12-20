import hashlib
import logging
from datetime import datetime, timezone

from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.database.store import (
    DEFAULT_USER_ID,
    get_vector_store,
    get_documents_collection,
)

logger = logging.getLogger(__name__)

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=800,
    chunk_overlap=150,
)


def ingest_pdf(
    pdf_path: str,
    filename: str,
    user_id: str = DEFAULT_USER_ID,
) -> dict:

    with open(pdf_path, "rb") as f:
        raw = f.read()

    # Same user + same file content = same document id (no duplicates)
    file_hash = hashlib.sha256(raw).hexdigest()[:16]
    doc_id = f"{user_id}-{file_hash}"

    logger.info("Loading PDF: %s", filename)
    pages = PyPDFLoader(pdf_path).load()

    chunks = []

    for chunk in text_splitter.split_documents(pages):

        if not chunk.page_content.strip():
            continue

        chunks.append(
            Document(
                page_content=chunk.page_content,
                metadata={
                    "source": filename,
                    "page": int(chunk.metadata.get("page", 0)) + 1,
                    "doc_id": doc_id,
                    "user_id": user_id,
                },
            )
        )

    if not chunks:
        raise ValueError(
            "No readable text found in this PDF. "
            "It may be a scanned image."
        )

    logger.info("Uploading %d chunks to Astra...", len(chunks))

    # Fixed ids: re-uploading the same file replaces its chunks
    ids = [f"{doc_id}-{i}" for i in range(len(chunks))]
    get_vector_store().add_documents(chunks, ids=ids)

    record = {
        "_id": doc_id,
        "user_id": user_id,
        "filename": filename,
        "pages": len(pages),
        "chunks": len(chunks),
        "size": len(raw),
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
    }

    collection = get_documents_collection()
    collection.delete_one({"_id": doc_id})
    collection.insert_one(record)

    logger.info("PDF ingestion completed: %s", filename)

    return {
        "id": doc_id,
        "filename": filename,
        "pages": record["pages"],
        "chunks": record["chunks"],
        "size": record["size"],
        "uploaded_at": record["uploaded_at"],
    }