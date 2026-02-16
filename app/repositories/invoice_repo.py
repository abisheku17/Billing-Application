import logging
from sqlalchemy.orm import Session, joinedload
from app.models import Invoice, InvoiceItem, InvoiceChangeDenomination
from datetime import datetime

logger = logging.getLogger(__name__)


def create_invoice_with_items_and_change(
    db: Session,
    customer_id: int,
    total_price_without_tax,
    total_tax,
    total_price_with_tax,
    amount_paid_by_customer,
    change_to_return,
    items_data: list[dict],
    change_data: list[dict],
) -> Invoice:
    """
    Create invoice with items and change denominations.
    Does NOT commit — caller controls the transaction.
    Uses db.flush() to get generated IDs.
    """
    invoice = Invoice(
        customer_id=customer_id,
        total_price_without_tax=total_price_without_tax,
        total_tax=total_tax,
        total_price_with_tax=total_price_with_tax,
        amount_paid_by_customer=amount_paid_by_customer,
        change_to_return=change_to_return,
        email_sent=False,
    )
    db.add(invoice)
    db.flush()  # Get the invoice.id

    for item in items_data:
        invoice_item = InvoiceItem(
            invoice_id=invoice.id,
            product_id=item["product_db_id"],
            quantity=item["quantity"],
            unit_price=item["unit_price"],
            tax_percentage=item["tax_percentage"],
            line_total_without_tax=item["line_total_without_tax"],
            line_tax=item["line_tax"],
            line_total_with_tax=item["line_total_with_tax"],
        )
        db.add(invoice_item)

    for change in change_data:
        change_denom = InvoiceChangeDenomination(
            invoice_id=invoice.id,
            denomination_value=change["denomination_value"],
            count_given=change["count_given"],
        )
        db.add(change_denom)

    db.flush()
    logger.info(f"Invoice #{invoice.id} created for customer_id={customer_id}")
    return invoice


def list_by_customer(db: Session, customer_id: int) -> list[Invoice]:
    return (
        db.query(Invoice)
        .filter(Invoice.customer_id == customer_id)
        .order_by(Invoice.created_at.desc())
        .all()
    )


def get_invoice_with_items_and_change(db: Session, invoice_id: int) -> Invoice | None:
    return (
        db.query(Invoice)
        .options(
            joinedload(Invoice.items).joinedload(InvoiceItem.product),
            joinedload(Invoice.change_denominations),
            joinedload(Invoice.customer),
        )
        .filter(Invoice.id == invoice_id)
        .first()
    )


def mark_email_sent(db: Session, invoice_id: int, commit: bool = False):
    """Mark invoice email as sent. Does NOT commit by default."""
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if invoice:
        invoice.email_sent = True
        invoice.email_sent_at = datetime.utcnow()
        if commit:
            db.commit()
        logger.info(f"Invoice #{invoice_id} email marked as sent")
