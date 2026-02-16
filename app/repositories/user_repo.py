from sqlalchemy.orm import Session
from app.models import User
from app.schemas import UserCreate

def get_user_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == email).first()

def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.query(User).filter(User.id == user_id).first()

def create_user(db: Session, user: UserCreate, hashed_password: str, commit: bool = False) -> User:
    db_user = User(
        email=user.email,
        hashed_password=hashed_password,
        is_active=True,
        is_admin=False # Default to non-admin for new users
    )
    db.add(db_user)
    if commit:
        db.commit()
        db.refresh(db_user)
    else:
        db.flush()
    return db_user

def get_all_users(db: Session) -> list[User]:
    return db.query(User).all()

# Potentially add functions for updating user, deleting user etc.
