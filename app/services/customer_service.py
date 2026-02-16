from sqlalchemy.orm import Session
from app.repositories import customer_repo


def get_customer_by_email(db: Session, email: str):
    return customer_repo.get_by_email(db, email)
