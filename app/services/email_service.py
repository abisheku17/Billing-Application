import logging
from sqlalchemy.orm import Session
from app.models import Invoice
from app.repositories import invoice_repo
from app.config import settings

logger = logging.getLogger(__name__)


def send_invoice_email(
    db: Session,
    invoice_id: int,
    customer_email: str,
    items: list[dict],
    totals: dict,
    change_breakdown: list[dict],
):
    """
    Send invoice email to the customer asynchronously.
    This function is designed to be called from FastAPI BackgroundTasks.

    In production, configure real SMTP credentials in .env.
    For development, this logs the email content instead of sending.
    """
    try:
        # Build email body
        subject = f"Invoice #{invoice_id} - Billing System"

        body_lines = [
            f"Dear Customer ({customer_email}),",
            "",
            f"Thank you for your purchase! Here is your invoice #{invoice_id}.",
            "",
            "--- Items ---",
        ]

        for item in items:
            body_lines.append(
                f"  {item['product_name']} x{item['quantity']} - "
                f"₹{item['line_total_with_tax']:.2f} (incl. {item['tax_percentage']}% tax)"
            )

        body_lines.extend([
            "",
            "--- Totals ---",
            f"  Subtotal (before tax): ₹{totals['total_price_without_tax']:.2f}",
            f"  Total Tax:             ₹{totals['total_tax']:.2f}",
            f"  Grand Total:           ₹{totals['total_price_with_tax']:.2f}",
            f"  Amount Paid:           ₹{totals['amount_paid']:.2f}",
            f"  Change Returned:       ₹{totals['change_to_return']:.2f}",
            "",
            "--- Change Breakdown ---",
        ])

        for cd in change_breakdown:
            body_lines.append(f"  ₹{cd['denomination_value']} x {cd['count_given']}")

        body_lines.extend([
            "",
            "Thank you for shopping with us!",
        ])

        email_body = "\n".join(body_lines)

        # --- Attempt to send via SMTP ---
        # For development/demo: log the email instead of sending
        logger.info(f"=== EMAIL TO: {customer_email} ===")
        logger.info(f"Subject: {subject}")
        logger.info(f"Body:\n{email_body}")
        logger.info("=== END EMAIL ===")

        # Uncomment below for real SMTP sending:
        # import smtplib
        # from email.mime.text import MIMEText
        # msg = MIMEText(email_body)
        # msg["Subject"] = subject
        # msg["From"] = settings.MAIL_FROM
        # msg["To"] = customer_email
        # with smtplib.SMTP(settings.MAIL_SERVER, settings.MAIL_PORT) as server:
        #     server.starttls()
        #     server.login(settings.MAIL_USERNAME, settings.MAIL_PASSWORD)
        #     server.send_message(msg)

        # Mark email as sent in DB
        mark_email_sent_in_db(db, invoice_id)
        logger.info(f"Invoice #{invoice_id} email marked as sent for {customer_email}")

    except Exception as e:
        logger.error(f"Failed to send email for invoice #{invoice_id}: {e}")


def mark_email_sent_in_db(db: Session, invoice_id: int):
    """Update the invoice record to reflect that the email was sent."""
    invoice_repo.mark_email_sent(db, invoice_id)
