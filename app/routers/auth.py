from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import Token, UserCreate, UserResponse
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["Авторизация"])


@router.post("/register", status_code=201)
async def register(data: UserCreate, db: Session = Depends(get_db)) -> UserResponse:
    password = await run_in_threadpool(hash_password, data.password)
    user = User(username=data.username, hashed_password=password)
    db.add(user)
    try:
        await run_in_threadpool(db.commit)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Логин уже занят")
    return UserResponse.model_validate(user)


@router.post("/login")
async def login(form: OAuth2PasswordRequestForm = Depends(),
                db: Session = Depends(get_db)) -> Token:
    user = await run_in_threadpool(db.scalar, select(User).where(User.username == form.username))
    if not user or not await run_in_threadpool(verify_password, form.password, user.hashed_password):
        raise HTTPException(401, "Неверный логин или пароль", headers={"WWW-Authenticate": "Bearer"})
    return Token(access_token=create_access_token(user.id))
