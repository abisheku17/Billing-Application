from sqlalchemy.orm import Session
from app.models import Customer


def get_by_email(db: Session, email: str) -> Customer | None:
    return db.query(Customer).filter(Customer.email == email).first()


def get_or_create_by_email(db: Session, email: str, commit: bool = False) -> Customer:
    """
    Get existing customer or create a new one.
    Does NOT commit by default — caller controls the transaction.
    Pass commit=True only when called outside a larger transaction.
    """
    customer = get_by_email(db, email)
    if not customer:
        customer = Customer(email=email)
        db.add(customer)
        if commit:
            db.commit()
            db.refresh(customer)
        else:
            db.flush()
    return customer
