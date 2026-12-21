from datetime import datetime, timezone

from fastapi import HTTPException

from app.database.store import get_documents_collection
from app.database.users import get_users_collection

PLANS = {
    "free": {"docs": 3, "file_mb": 10, "questions_per_day": 20},
    "pro": {"docs": 50, "file_mb": 25, "questions_per_day": 500},
}


def limits_for(user: dict) -> dict:
    return PLANS.get(user.get("plan", "free"), PLANS["free"])


def _today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def count_documents(user_id: str) -> int:
    cursor = get_documents_collection().find({"user_id": user_id}, projection={"_id": True})
    return sum(1 for _ in cursor)


def questions_today(user: dict) -> int:
    if user.get("usage_day") != _today():
        return 0
    return int(user.get("usage_questions", 0))


def ensure_can_upload(user: dict) -> None:
    lim = limits_for(user)
    if count_documents(user["_id"]) >= lim["docs"]:
        raise HTTPException(
            status_code=403,
            detail=f"Your {user.get('plan', 'free')} plan allows {lim['docs']} PDFs. Delete one to upload another.",
        )


def consume_question(user: dict) -> dict:
    lim = limits_for(user)
    used = questions_today(user)
    if used >= lim["questions_per_day"]:
        raise HTTPException(
            status_code=429,
            detail=f"Daily limit of {lim['questions_per_day']} questions reached. It resets at midnight UTC.",
        )
    used += 1
    get_users_collection().update_one(
        {"_id": user["_id"]},
        {"$set": {"usage_day": _today(), "usage_questions": used}},
    )
    return {"questions_today": used, "limit": lim["questions_per_day"]}


def public_user(user: dict) -> dict:
    lim = limits_for(user)
    return {
        "id": user["_id"],
        "name": user.get("name", ""),
        "email": user.get("email", ""),
        "plan": user.get("plan", "free"),
        "limits": lim,
        "usage": {
            "documents": count_documents(user["_id"]),
            "questions_today": questions_today(user),
        },
    }