from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_current_user
from app.database.store import get_documents_collection, get_vector_store

router = APIRouter(tags=["Documents"])


def serialize_document(d: dict) -> dict:
    return {
        "id": d["_id"],
        "filename": d.get("filename", "document.pdf"),
        "pages": d.get("pages", 0),
        "chunks": d.get("chunks", 0),
        "size": d.get("size", 0),
        "uploaded_at": d.get("uploaded_at", ""),
    }


@router.get("/documents")
def list_documents(user: dict = Depends(get_current_user)):
    cursor = get_documents_collection().find({"user_id": user["_id"]})
    docs = [serialize_document(d) for d in cursor]
    docs.sort(key=lambda d: d["uploaded_at"] or "", reverse=True)
    return {"documents": docs}


@router.delete("/documents/{doc_id}")
def delete_document(doc_id: str, user: dict = Depends(get_current_user)):
    collection = get_documents_collection()
    doc = collection.find_one({"_id": doc_id, "user_id": user["_id"]})
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    chunk_ids = [f"{doc_id}-{i}" for i in range(int(doc.get("chunks") or 0))]
    if chunk_ids:
        get_vector_store().delete(ids=chunk_ids)
    collection.delete_one({"_id": doc_id})
    return {"message": "Document deleted", "id": doc_id}