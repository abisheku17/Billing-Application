from fastapi import APIRouter, Request, Depends, HTTPException, status
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.db import get_db
from app.repositories import invoice_repo
from app.services import auth_service # Import auth_service
from app.models import User, Customer # Import User and Customer models for type hinting and access

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/invoices/{invoice_id}", response_class=HTMLResponse)
async def invoice_detail(
    request: Request,
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(auth_service.get_current_active_user) # Protect this route
):
    """Show full details for a specific invoice."""
    invoice = invoice_repo.get_invoice_with_items_and_change(db, invoice_id)

    if not invoice:
        return templates.TemplateResponse(
            "purchase_detail.html",
            {
                "request": request,
                "invoice": None,
                "error": f"Invoice #{invoice_id} not found.",
                "current_user": current_user # Pass user info to template
            },
        )

    # Authorization logic
    if not current_user.is_admin and invoice.customer.email != current_user.email:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this invoice",
        )

    return templates.TemplateResponse(
        "purchase_detail.html",
        {
            "request": request,
            "invoice": invoice,
            "error": None,
            "current_user": current_user # Pass user info to template
        },
    )
