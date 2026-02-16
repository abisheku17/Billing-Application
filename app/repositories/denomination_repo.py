import logging
from sqlalchemy.orm import Session
from app.models import Denomination

logger = logging.getLogger(__name__)


def get_all_sorted_desc(db: Session) -> list[Denomination]:
    return db.query(Denomination).order_by(Denomination.value.desc()).all()


def get_by_value(db: Session, value: int) -> Denomination | None:
    return db.query(Denomination).filter(Denomination.value == value).first()


def get_by_value_for_update(db: Session, value: int) -> Denomination | None:
    """Lock the row for the duration of the transaction (SELECT ... FOR UPDATE)."""
    return (
        db.query(Denomination)
        .filter(Denomination.value == value)
        .with_for_update()
        .first()
    )


def update_counts(db: Session, updates: list[tuple[int, int]], commit: bool = False):
    """Update denomination counts. Does NOT commit by default — caller controls the transaction."""
    for value, new_count in updates:
        denom = get_by_value_for_update(db, value) # Use FOR UPDATE
        if denom:
            denom.available_count = new_count
            db.flush() # Flush changes to make them visible in the current transaction
            logger.info(f"Denomination ₹{value} count updated: {new_count}")
    if commit:
        db.commit()


def create_or_update(db: Session, value: int, available_count: int, commit: bool = False) -> Denomination:
    """Create or update a denomination. Does NOT commit by default."""
    denom = get_by_value(db, value)
    if denom:
        denom.available_count = available_count
    else:
        denom = Denomination(value=value, available_count=available_count)
        db.add(denom)
    if commit:
        db.commit()
        db.refresh(denom)
    else:
        db.flush()
    return denom
