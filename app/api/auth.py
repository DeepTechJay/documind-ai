"""
auth.py — API security with JWT tokens.

Simple idea (like a wristband at an event):
    1. You show your username + password ONCE at POST /auth/token   (the entrance gate)
    2. You get a JWT token back — a signed "wristband" that expires in 8 hours
    3. You send it with every request:  Authorization: Bearer <token>
    4. The server checks the signature. No database lookup needed — the token proves itself.

JWT = JSON Web Token. It looks like  xxxxx.yyyyy.zzzzz :
    header . data (e.g. {"sub": "admin", "exp": ...}) . signature (made with our secret key)
Anyone can READ the data, but nobody can CHANGE it without breaking the signature.
"""

import hmac
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from app.config import settings

ALGORITHM = "HS256"
TOKEN_HOURS = 8

# Tells FastAPI: "tokens come from the Authorization header, and are issued at /auth/token".
# This also adds the 🔒 "Authorize" button to the /docs page.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


def check_credentials(username: str, password: str) -> bool:
    # A demo user from .env. A real app would check a users table with HASHED passwords (e.g. bcrypt).
    # compare_digest = "timing-safe" comparison: takes the same time whether the first or last
    # character is wrong, so attackers can't guess the password from response times.
    return hmac.compare_digest(username, settings.demo_username) and hmac.compare_digest(
        password, settings.demo_password)


def create_token(username: str) -> str:
    expires = datetime.now(timezone.utc) + timedelta(hours=TOKEN_HOURS)
    return jwt.encode({"sub": username, "exp": expires}, settings.jwt_secret, algorithm=ALGORITHM)


def get_current_user(token: str = Depends(oauth2_scheme)) -> str:
    """
    A FastAPI "dependency": any endpoint that lists `user: str = Depends(get_current_user)`
    is protected. FastAPI runs this check first, and blocks the request if it fails.
    """
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])  # also checks expiry
        return payload["sub"]
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token. Log in again at /auth/token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
