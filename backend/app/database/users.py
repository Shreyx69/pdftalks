import uuid
from datetime import datetime, timezone

from app.database.store import _database

USERS_COLLECTION = "pdftalks_users"
_collection = None


def get_users_collection():
    global _collection
    if _collection is None:
        db = _database()
        if USERS_COLLECTION not in db.list_collection_names():
            try:
                db.create_collection(USERS_COLLECTION)
            except Exception:
                pass  # created concurrently
        _collection = db.get_collection(USERS_COLLECTION)
    return _collection


def get_user_by_email(email: str) -> dict | None:
    return get_users_collection().find_one({"email": email.lower().strip()})


def get_user_by_id(user_id: str) -> dict | None:
    return get_users_collection().find_one({"_id": user_id})


def create_user(name: str, email: str, password_hash: str) -> dict:
    user = {
        "_id": str(uuid.uuid4()),
        "name": name,
        "email": email.lower().strip(),
        "password_hash": password_hash,
        "plan": "free",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "usage_day": "",
        "usage_questions": 0,
    }
    get_users_collection().insert_one(user)
    return user