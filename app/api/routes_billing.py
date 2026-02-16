from fastapi import APIRouter, Request, Depends, Form, BackgroundTasks, HTTPException, status
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from typing import List
import logging
from decimal import Decimal # Import Decimal

from app.db import get_db
from app.schemas import InvoiceItemInput
from app.services.billing_service import generate_invoice, BillingError
from app.services import email_service, auth_service # Import auth_service
from app.repositories import denomination_repo, product_repo
from app.models import User # Import User model for current_user type hint

logger = logging.getLogger(__name__)

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

DENOMINATION_VALUES = [500, 50, 20, 10, 5, 2, 1]


@router.get("/billing", response_class=HTMLResponse)
async def billing_page(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(auth_service.get_current_active_user) # Protect this route
):
    """Render the billing page (Page 1)."""
    products = product_repo.get_all(db)
    denominations = denomination_repo.get_all_sorted_desc(db)

    # Build denomination defaults from DB or use zeros
    denom_defaults = {}
    for d in denominations:
        denom_defaults[d.value] = d.available_count
    for v in DENOMINATION_VALUES:
        denom_defaults.setdefault(v, 0)

    return templates.TemplateResponse(
        "billing_page.html",
        {
            "request": request,
            "denomination_values": DENOMINATION_VALUES,
            "denom_defaults": denom_defaults,
            "products": products,
            "error": None,
            "current_user": current_user # Pass user info to template
        },
    )


@router.post("/billing/generate", response_class=HTMLResponse)
async def generate_bill(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(auth_service.get_current_active_user) # Protect this route
):
    """Process the billing form and render the invoice page (Page 2)."""
    form = await request.form()

    customer_email = form.get("customer_email", "").strip()

    # Parse product items from form
    product_ids = form.getlist("product_id[]")
    quantities = form.getlist("quantity[]")

    items_input = []
    for pid, qty in zip(product_ids, quantities):
        pid = pid.strip()
        if pid and qty:
            try:
                items_input.append(InvoiceItemInput(product_id=pid, quantity=int(qty)))
            except (ValueError, TypeError):
                # Optionally log this, or raise HTTPException
                pass

    # Parse denominations
    shop_denominations_input = {}
    for v in DENOMINATION_VALUES:
        count_str = form.get(f"denom_{v}", "0")
        try:
            shop_denominations_input[v] = int(count_str)
        except ValueError:
            shop_denominations_input[v] = 0

    # Parse cash paid
    cash_paid_str = form.get("cash_paid", "0")
    try:
        cash_paid = Decimal(cash_paid_str) # Changed to Decimal
    except ValueError:
        # If conversion fails, default to 0.0 or raise an error
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid cash paid amount.")

    # Validate basic inputs
    if not customer_email:
        return _render_billing_with_error(request, db, "Customer email is required.", current_user)
    if not items_input:
        return _render_billing_with_error(
            request, db, "At least one product item is required.", current_user
        )

    try:
        result = generate_invoice(
            db=db,
            customer_email=customer_email,
            items_input=items_input,
            shop_denominations_input=shop_denominations_input,
            amount_paid=cash_paid,
        )
    except BillingError as e:
        return _render_billing_with_error(request, db, str(e), current_user)
    except Exception as e:
        logger.exception("Unexpected error generating invoice")
        return _render_billing_with_error(
            request, db, f"An unexpected error occurred: {str(e)}", current_user
        )

    # Schedule async email sending
    email_items = [
        {
            "product_name": item.product_name,
            "quantity": item.quantity,
            "tax_percentage": item.tax_percentage.quantize(Decimal('0.01')), # Ensure Decimal
            "line_total_with_tax": item.line_total_with_tax.quantize(Decimal('0.01')), # Ensure Decimal
        }
        for item in result.items
    ]
    email_totals = {
        "total_price_without_tax": result.total_price_without_tax.quantize(Decimal('0.01')), # Ensure Decimal
        "total_tax": result.total_tax.quantize(Decimal('0.01')), # Ensure Decimal
        "total_price_with_tax": result.total_price_with_tax.quantize(Decimal('0.01')), # Ensure Decimal
        "amount_paid": result.amount_paid.quantize(Decimal('0.01')), # Ensure Decimal
        "change_to_return": result.change_to_return.quantize(Decimal('0.01')), # Ensure Decimal
    }
    email_change = [
        {
            "denomination_value": cd.denomination_value,
            "count_given": cd.count_given,
        }
        for cd in result.change_breakdown
    ]
    background_tasks.add_task(
        email_service.send_invoice_email,
        db,
        result.invoice_id,
        customer_email,
        email_items,
        email_totals,
        email_change,
    )

    return templates.TemplateResponse(
        "invoice_page.html",
        {
            "request": request,
            "result": result,
            "current_user": current_user # Pass user info to template
        },
    )


def _render_billing_with_error(request: Request, db: Session, error: str, current_user: User):
    products = product_repo.get_all(db)
    denominations = denomination_repo.get_all_sorted_desc(db)
    denom_defaults = {}
    for d in denominations:
        denom_defaults[d.value] = d.available_count
    for v in DENOMINATION_VALUES:
        denom_defaults.setdefault(v, 0)

    return templates.TemplateResponse(
        "billing_page.html",
        {
            "request": request,
            "denomination_values": DENOMINATION_VALUES,
            "denom_defaults": denom_defaults,
            "products": products,
            "error": error,
            "current_user": current_user # Pass user info to template
        },
    )
