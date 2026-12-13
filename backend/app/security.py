from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .models import User

hasher = PasswordHasher()
# Kayıtlı olmayan e-postada da aynı işi yaparak yanıt süresinden hesap tahminini zorlaştırır.
_dummy_hash = hasher.hash("unused-password")
_bearer = HTTPBearer(auto_error=False)


def check_password(user: User | None, password: str) -> bool:
    try:
        hasher.verify(user.password_hash if user else _dummy_hash, password)
    except VerifyMismatchError:
        return False
    return user is not None


def create_token(user: User) -> str:
    expires = datetime.now(UTC) + timedelta(minutes=settings.token_minutes)
    return jwt.encode({"sub": str(user.id), "exp": expires}, settings.jwt_secret, algorithm="HS256")


def user_from_token(db: Session, token: str) -> User | None:
    try:
        claims = jwt.decode(
            token, settings.jwt_secret, algorithms=["HS256"], options={"require": ["sub", "exp"]}
        )
        return db.get(User, int(claims["sub"]))
    except (jwt.InvalidTokenError, ValueError):
        return None


Db = Annotated[Session, Depends(get_db)]


def current_user(db: Db, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]) -> User:
    user = user_from_token(db, credentials.credentials) if credentials else None
    if user is None:
        raise HTTPException(401, "Oturum geçersiz veya süresi dolmuş.", {"WWW-Authenticate": "Bearer"})
    return user


CurrentUser = Annotated[User, Depends(current_user)]


def admin_user(user: CurrentUser) -> User:
    if user.role != "admin":
        raise HTTPException(403, "Bu işlem için yönetici yetkisi gerekiyor.")
    return user


Admin = Annotated[User, Depends(admin_user)]
