from fastapi import APIRouter, Request, Depends, HTTPException, status
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.db import get_db
from app.repositories import customer_repo, invoice_repo
from app.services import auth_service # Import auth_service
from app.models import User # Import User model for current_user type hint

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/customers/{email}/purchases", response_class=HTMLResponse)
async def customer_purchases(
    request: Request,
    email: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(auth_service.get_current_active_user) # Protect this route
):
    """List all purchases for a customer email."""
    # Authorization logic
    if not current_user.is_admin and current_user.email != email:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view other customers' purchases",
        )

    customer = customer_repo.get_by_email(db, email)

    invoices = []
    if customer:
        invoices = invoice_repo.list_by_customer(db, customer.id)

    return templates.TemplateResponse(
        "purchases_list.html",
        {
            "request": request,
            "email": email,
            "invoices": invoices,
            "customer_found": customer is not None,
            "current_user": current_user # Pass user info to template
        },
    )
