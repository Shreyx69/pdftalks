from fastapi import Depends
from app.core.security import get_authenticated_user
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr

from app.services.auth_service import (
    register_user,
    login_user,
)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


class SignupRequest(BaseModel):
    name: str
    email: EmailStr
    password: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


@router.post("/signup")
def signup(data: SignupRequest):

    try:
        user = register_user(
            name=data.name,
            email=data.email,
            password=data.password
        )

        return {
            "message": "Account created successfully",
            "user": user
        }

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )


@router.post("/login")
def login(data: LoginRequest):

    try:
        result = login_user(
            email=data.email,
            password=data.password
        )

        return result

    except ValueError as e:
        raise HTTPException(
            status_code=401,
            detail=str(e)
        )
@router.get("/me")
def get_profile(
    user: dict = Depends(get_authenticated_user)
):
    return {
        "user_id": user["user_id"],
        "name": user["name"],
        "email": user["email"]
    }