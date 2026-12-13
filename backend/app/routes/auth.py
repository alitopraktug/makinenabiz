from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from ..models import User
from ..schemas import LoginIn, LoginOut, UserOut
from ..security import Admin, CurrentUser, Db, check_password, create_token

router = APIRouter(tags=["auth"])


@router.post("/auth/login", response_model=LoginOut)
def login(data: LoginIn, db: Db):
    user = db.scalar(select(User).where(User.email == data.email.strip().lower()))
    if not check_password(user, data.password):
        raise HTTPException(401, "E-posta veya şifre hatalı.")
    return {"token": create_token(user), "user": user}


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return user


@router.get("/technicians", response_model=list[UserOut])
def technicians(db: Db, _: Admin):
    return db.scalars(select(User).where(User.role == "technician").order_by(User.name)).all()
