import os
import shutil
import tempfile
import logging

from pathlib import Path

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException,
    Depends,
)

from app.core.security import get_authenticated_user
from app.services.ingestion_service import ingest_pdf


router = APIRouter()

logger = logging.getLogger(__name__)

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB


@router.post("/upload")
def upload_pdf(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_authenticated_user),
):

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed."
        )

    temp_dir = None

    try:
        contents = file.file.read()

        if len(contents) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=400,
                detail="File is too large. Maximum size is 20 MB."
            )

        if not contents.startswith(b"%PDF"):
            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file."
            )

        temp_dir = tempfile.mkdtemp()

        safe_name = Path(file.filename).name
        temp_path = os.path.join(temp_dir, safe_name)

        with open(temp_path, "wb") as f:
            f.write(contents)

        user_id = current_user["user_id"]

        logger.info(
            "User %s uploading PDF: %s",
            user_id,
            safe_name
        )

        document = ingest_pdf(
            temp_path,
            safe_name,
            user_id
        )

        logger.info(
            "PDF processed successfully for user %s",
            user_id
        )

        return {
            "message": "PDF uploaded and processed successfully",
            "filename": safe_name,
            "document": document,
        }

    except HTTPException:
        raise

    except ValueError as e:
        raise HTTPException(
            status_code=422,
            detail=str(e)
        )

    except Exception:
        logger.exception("PDF upload failed")

        raise HTTPException(
            status_code=500,
            detail="Failed to process PDF."
        )

    finally:
        if temp_dir:
            shutil.rmtree(temp_dir, ignore_errors=True)