import logging

from fastapi import APIRouter, HTTPException

from app.database.store import (
    DEFAULT_USER_ID,
    get_documents_collection,
    get_vector_store,
)


router = APIRouter()

logger = logging.getLogger(__name__)


def _public(doc):
    return {
        "id": doc["_id"],
        "filename": doc.get("filename"),
        "pages": doc.get("pages"),
        "chunks": doc.get("chunks"),
        "size": doc.get("size"),
        "uploaded_at": doc.get("uploaded_at"),
    }


@router.get("/documents")
def list_documents():

    collection = get_documents_collection()

    docs = list(
        collection.find({"user_id": DEFAULT_USER_ID}, limit=100)
    )

    docs.sort(key=lambda d: d.get("uploaded_at", ""), reverse=True)

    return {"documents": [_public(d) for d in docs]}


@router.delete("/documents/{doc_id}")
def delete_document(doc_id: str):

    collection = get_documents_collection()

    doc = collection.find_one(
        {"_id": doc_id, "user_id": DEFAULT_USER_ID}
    )

    if not doc:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    ids = [f"{doc_id}-{i}" for i in range(int(doc.get("chunks", 0)))]

    if ids:
        get_vector_store().delete(ids=ids)

    collection.delete_one({"_id": doc_id})

    logger.info("Deleted document %s", doc_id)

    return {"message": "Document deleted", "id": doc_id}