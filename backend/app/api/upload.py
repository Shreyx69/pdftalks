import os
import tempfile

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.api.deps import get_current_user
from app.api.documents import serialize_document
from app.core.ratelimit import rate_limit
from app.database.store import get_documents_collection
from app.services.ingestion_service import ingest_pdf
from app.services.usage import ensure_can_upload, limits_for

router = APIRouter(tags=["Upload"])


@router.post("/upload")
def upload_pdf(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    rate_limit(f"upload:{user['_id']}", 5, 60)

    name = os.path.basename(file.filename or "document.pdf")
    if not name.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    ensure_can_upload(user)

    max_mb = limits_for(user)["file_mb"]
    max_bytes = max_mb * 1024 * 1024
    data = file.file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise HTTPException(status_code=413, detail=f"File too large. Your plan allows up to {max_mb} MB per PDF.")
    if not data.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="This file is not a valid PDF")

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(data)
        temp_path = tmp.name

    try:
        result = ingest_pdf(temp_path, name, user["_id"])
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    finally:
        try:
            os.remove(temp_path)
        except OSError:
            pass

    # Read the saved record back so the response matches GET /documents exactly
    collection = get_documents_collection()
    info = result if isinstance(result, dict) else {}
    info = info.get("document", info)
    doc_id = info.get("id") or info.get("_id") or info.get("doc_id")

    record = collection.find_one({"_id": doc_id, "user_id": user["_id"]}) if doc_id else None
    if not record:
        matches = list(collection.find({"user_id": user["_id"], "filename": name}))
        matches.sort(key=lambda d: d.get("uploaded_at") or "", reverse=True)
        record = matches[0] if matches else None

    return {
        "message": "PDF indexed successfully",
        "document": serialize_document(record) if record else None,
    }