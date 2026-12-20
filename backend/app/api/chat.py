import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field

from app.core.security import get_authenticated_user
from app.services.rag_service import answer_question


logger = logging.getLogger(__name__)

router = APIRouter()


class HistoryMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    doc_ids: Optional[list[str]] = None
    history: list[HistoryMessage] = Field(default_factory=list)


@router.post("/chat")
def chat_with_pdf(
    request: ChatRequest,
    current_user: dict = Depends(get_authenticated_user),
):
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    try:
        result = answer_question(
            question=question,
            user_id=current_user["user_id"],
            doc_ids=request.doc_ids,
            history=[m.model_dump() for m in request.history],
        )

    except Exception:
        logger.exception("Chat failed")

        raise HTTPException(
            status_code=500,
            detail="Something went wrong while answering. Please try again.",
        )

    return {
        "success": True,
        "question": question,
        "answer": result["answer"],
        "sources": result["sources"],
        "citations": result["citations"],
    }