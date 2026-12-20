from dotenv import load_dotenv

load_dotenv()
import os
import logging
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.database.users import (
    get_user_by_email,
    get_user_by_id,
    create_user,
)

logger = logging.getLogger(__name__)

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_MINUTES = 60 * 24


def hash_password(password: str) -> str:
    password_bytes = password.encode("utf-8")

    hashed = bcrypt.hashpw(
        password_bytes,
        bcrypt.gensalt()
    )

    return hashed.decode("utf-8")


def verify_password(password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(
        password.encode("utf-8"),
        hashed_password.encode("utf-8")
    )


def create_access_token(user_id: str) -> str:
    if not JWT_SECRET_KEY:
        raise ValueError("JWT_SECRET_KEY missing in .env")

    expiration = datetime.now(timezone.utc) + timedelta(
        minutes=JWT_EXPIRATION_MINUTES
    )

    payload = {
        "sub": user_id,
        "exp": expiration
    }

    return jwt.encode(
        payload,
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM
    )


def register_user(name: str, email: str, password: str):
    email = email.lower().strip()

    existing_user = get_user_by_email(email)

    if existing_user:
        raise ValueError("User already exists")

    user = {
        "user_id": email,
        "name": name,
        "email": email,
        "password": hash_password(password),
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    create_user(user)

    return {
        "user_id": email,
        "name": name,
        "email": email
    }


def login_user(email: str, password: str):
    email = email.lower().strip()

    user = get_user_by_email(email)

    if not user:
        raise ValueError("Invalid email or password")

    if not verify_password(password, user["password"]):
        raise ValueError("Invalid email or password")

    token = create_access_token(user["user_id"])

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "user_id": user["user_id"],
            "name": user["name"],
            "email": user["email"]
        }
    }


def get_current_user(token: str):
    try:
        payload = jwt.decode(
            token,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM]
        )

        user_id = payload.get("sub")

        if not user_id:
            return None

        return get_user_by_id(user_id)

    except jwt.ExpiredSignatureError:
        return None

    except jwt.InvalidTokenError:
        return None