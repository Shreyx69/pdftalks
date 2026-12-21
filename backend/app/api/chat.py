import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.api.deps import get_current_user
from app.core.ratelimit import rate_limit
from app.services.rag_service import answer_question
from app.services.usage import consume_question

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Chat"])


class HistoryItem(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    doc_ids: list[str] | None = None
    history: list[HistoryItem] = Field(default_factory=list)


@router.post("/chat")
def chat(req: ChatRequest, user: dict = Depends(get_current_user)):
    rate_limit(f"chat:{user['_id']}", 10, 60)
    usage = consume_question(user)
    try:
        result = answer_question(
            question=req.question,
            user_id=user["_id"],
            doc_ids=req.doc_ids,
            history=[h.model_dump() for h in req.history],
        )
    except HTTPException:
        raise
    except Exception:
        logger.exception("Chat failed")
        raise HTTPException(status_code=500, detail="Something went wrong while answering. Please try again.")
    return {**result, "usage": usage}