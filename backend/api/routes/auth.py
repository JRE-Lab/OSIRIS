"""Authentication API routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from backend.core.config import settings
from backend.core.auth import authenticate, create_user, delete_user, list_users, get_current_user, require_admin

router = APIRouter(prefix="/auth", tags=["auth"])

class LoginRequest(BaseModel):
    username: str
    password: str

class CreateUserRequest(BaseModel):
    username: str
    password: str
    role: str = "analyst"
    name: str = ""

@router.post("/login")
async def login(body: LoginRequest):
    if not settings.auth_enabled:
        raise HTTPException(status_code=404, detail="Authentication is turned off")
    result = authenticate(body.username, body.password)
    if not result:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return result

@router.get("/me")
async def me(user: dict = Depends(get_current_user)):
    return {"username": user.get("sub"), "role": user.get("role")}

@router.get("/users")
async def get_users(admin: dict = Depends(require_admin)):
    return list_users()

@router.post("/users")
async def add_user(body: CreateUserRequest, admin: dict = Depends(require_admin)):
    if not create_user(body.username, body.password, body.role, body.name):
        raise HTTPException(status_code=409, detail="User already exists")
    return {"message": f"User '{body.username}' created"}

@router.delete("/users/{username}")
async def remove_user(username: str, admin: dict = Depends(require_admin)):
    if not delete_user(username):
        raise HTTPException(status_code=404, detail="User not found or cannot delete admin")
    return {"message": f"User '{username}' deleted"}
