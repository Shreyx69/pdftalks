from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.security import decode_access_token
from app.database.users import get_user_by_id

bearer = HTTPBearer(auto_error=False)


def get_current_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
    unauthorized = {"WWW-Authenticate": "Bearer"}
    if creds is None:
        raise HTTPException(status_code=401, detail="Not authenticated", headers=unauthorized)
    user_id = decode_access_token(creds.credentials)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid or expired token", headers=unauthorized)
    user = get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="Account not found", headers=unauthorized)
    return user