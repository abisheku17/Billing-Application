from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.db import get_db
from app.schemas import UserCreate, UserRead, Token
from app.repositories import user_repo
from app.services import auth_service
from app.models import User # For current_user type hint

router = APIRouter()

@router.post("/register", response_model=UserRead)
async def register_user(user_in: UserCreate, db: Session = Depends(get_db)):
    db_user = user_repo.get_user_by_email(db, email=user_in.email)
    if db_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    
    hashed_password = auth_service.get_password_hash(user_in.password)
    db_user = user_repo.create_user(db, user=user_in, hashed_password=hashed_password, commit=True)
    return db_user

@router.post("/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = user_repo.get_user_by_email(db, email=form_data.username)
    if not user or not auth_service.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=auth_service.settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth_service.create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/users/me/", response_model=UserRead)
async def read_users_me(current_user: User = Depends(auth_service.get_current_user)):
    return current_user

@router.get("/users/me/admin/", response_model=UserRead)
async def read_users_me_admin(current_user: User = Depends(auth_service.get_current_active_admin_user)):
    return current_user