from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter()


class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/auth/login")
def login(payload: LoginRequest) -> dict:
    raise HTTPException(status_code=501, detail="Authentication provider is not configured")


@router.get("/users/me")
def me() -> dict:
    raise HTTPException(status_code=501, detail="User profile provider is not configured")
