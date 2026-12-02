import os
from datetime import datetime, timezone

import jwt
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr, Field

from auth_controller import AuthController
from auth_utils import (    
    ACCESS_TOKEN_MINUTES,
    REFRESH_TOKEN_DAYS,
    create_access_token,
    create_refresh_token,
    decode_token,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
auth = AuthController()
bearer = HTTPBearer(auto_error=False)

COOKIE_NAME = "refresh_token"
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


def set_refresh_cookie(response: Response, token: str):
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=COOKIE_SECURE,  # Set true when deployed behind HTTPS.
        samesite="lax",
        max_age=REFRESH_TOKEN_DAYS * 24 * 60 * 60,
        path="/auth",
    )


def make_auth_response(user: dict, response: Response):
    refresh_token, expires_at = create_refresh_token(user["id"])
    auth.save_refresh_token(user["id"], refresh_token, expires_at)
    set_refresh_cookie(response, refresh_token)
    return {
        "name": user["name"],
        "email": user["email"],
        "access_token": create_access_token(user["id"]),
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_MINUTES * 60,
    }


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication required.")
    try:
        payload = decode_token(credentials.credentials)
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid access token.")
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid or expired access token.")

    user = auth.get_user(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User account no longer exists.")
    return user


@router.post("/register")
def register(data: RegisterRequest, response: Response):
    try:
        user = auth.register_user(data.name, str(data.email), data.password)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return make_auth_response(user, response)


@router.post("/login")
def login(data: LoginRequest, response: Response):
    user = auth.authenticate_user(str(data.email), data.password)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect email or password.")
    return make_auth_response(user, response)


@router.post("/refresh")
def refresh(response: Response, refresh_token: str | None = Cookie(default=None, alias=COOKIE_NAME)):
    if not refresh_token:
        raise HTTPException(status_code=401, detail="Refresh token missing.")
    try:
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid refresh token.")
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
        response.delete_cookie(COOKIE_NAME, path="/auth")
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token.")

    if not auth.refresh_token_is_active(refresh_token):
        response.delete_cookie(COOKIE_NAME, path="/auth")
        raise HTTPException(status_code=401, detail="Refresh token has expired or been revoked.")

    # Rotate: revoke the old refresh token and issue a new one.
    auth.revoke_refresh_token(refresh_token)
    user = auth.get_user(user_id)
    if not user:
        response.delete_cookie(COOKIE_NAME, path="/auth")
        raise HTTPException(status_code=401, detail="User account no longer exists.")
    return make_auth_response(user, response)


@router.post("/logout")
def logout(
    response: Response,
    refresh_token: str | None = Cookie(default=None, alias=COOKIE_NAME),
):
    if refresh_token:
        auth.revoke_refresh_token(refresh_token)
    response.delete_cookie(COOKIE_NAME, path="/auth")
    return {"message": "Logged out successfully."}


@router.get("/me")
def me(current_user: dict = Depends(get_current_user)):
    return current_user
