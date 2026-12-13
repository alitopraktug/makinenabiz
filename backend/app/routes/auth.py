from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import select

from ..limiter import AttemptLimiter
from ..models import User
from ..schemas import LoginIn, LoginOut, UserOut
from ..security import Admin, CurrentUser, Db, check_password, create_token

router = APIRouter(tags=["auth"])
limiter = AttemptLimiter()


@router.post("/auth/login", response_model=LoginOut)
def login(data: LoginIn, db: Db, request: Request):
    email = data.email.strip().lower()
    # Adres ve e-posta birlikte sayılır; başka biri hesabı dışarıdan kilitleyemez.
    key = f"{request.client.host if request.client else '-'}|{email}"
    if wait := limiter.retry_after(key):
        minutes = -(-wait // 60)
        raise HTTPException(
            429, f"Çok fazla hatalı deneme yapıldı. {minutes} dakika sonra yeniden dene.", {"Retry-After": str(wait)}
        )
    user = db.scalar(select(User).where(User.email == email))
    if not check_password(user, data.password):
        limiter.fail(key)
        raise HTTPException(401, "E-posta veya şifre hatalı.")
    limiter.clear(key)
    return {"token": create_token(user), "user": user}


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return user


@router.get("/technicians", response_model=list[UserOut])
def technicians(db: Db, _: Admin):
    return db.scalars(select(User).where(User.role == "technician").order_by(User.name)).all()
