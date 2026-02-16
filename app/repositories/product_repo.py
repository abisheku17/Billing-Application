import logging
from sqlalchemy.orm import Session
from app.models import Product
from app.schemas import ProductCreate

logger = logging.getLogger(__name__)


def get_by_product_id(db: Session, product_id: str) -> Product | None:
    return db.query(Product).filter(Product.product_id == product_id).first()


def get_by_product_id_for_update(db: Session, product_id: str) -> Product | None:
    """Lock the row for the duration of the transaction (SELECT ... FOR UPDATE)."""
    return (
        db.query(Product)
        .filter(Product.product_id == product_id)
        .with_for_update()
        .first()
    )


def get_all(db: Session, include_deleted: bool = False) -> list[Product]:
    query = db.query(Product)
    if not include_deleted:
        query = query.filter(Product.is_deleted == False)
    return query.all()


def create(db: Session, product_data: ProductCreate, commit: bool = False) -> Product:
    product = Product(
        product_id=product_data.product_id,
        name=product_data.name,
        available_stock=product_data.available_stock,
        unit_price=product_data.unit_price,
        tax_percentage=product_data.tax_percentage,
    )
    db.add(product)
    if commit:
        db.commit()
        db.refresh(product)
    else:
        db.flush()
    return product


def update_stock(db: Session, product_id: str, new_stock: int, commit: bool = False):
    """Update stock. Does NOT commit by default — caller controls the transaction."""
    product = get_by_product_id_for_update(db, product_id) # Use FOR UPDATE
    if product:
        product.available_stock = new_stock
        db.flush() # Flush changes to make them visible in the current transaction
        logger.info(f"Stock updated for {product_id}: {new_stock}")
        if commit:
            db.commit()
            db.refresh(product)
    return product
