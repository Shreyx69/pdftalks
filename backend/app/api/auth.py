from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field

from app.api.deps import get_current_user
from app.core.ratelimit import client_ip, rate_limit
from app.core.security import create_access_token, hash_password, verify_password
from app.database.users import create_user, get_user_by_email
from app.services.usage import public_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


class SignupRequest(BaseModel):
    name: str = Field(default="", max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


@router.post("/signup")
def signup(data: SignupRequest, request: Request):
    rate_limit(f"signup:{client_ip(request)}", 10, 60)
    email = data.email.lower().strip()
    if get_user_by_email(email):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    name = data.name.strip() or email.split("@")[0]
    user = create_user(name, email, hash_password(data.password))
    return {"token": create_access_token(user["_id"]), "user": public_user(user)}


@router.post("/login")
def login(data: LoginRequest, request: Request):
    rate_limit(f"login:{client_ip(request)}", 10, 60)
    user = get_user_by_email(data.email)
    if not user or not verify_password(data.password, user.get("password_hash") or ""):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return {"token": create_access_token(user["_id"]), "user": public_user(user)}


@router.get("/me")
def me(user: dict = Depends(get_current_user)):
    return public_user(user)