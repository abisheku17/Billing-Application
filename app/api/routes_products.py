from fastapi import APIRouter, Request, Depends, HTTPException, status
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy.orm import Session
from app.db import get_db
from app.schemas import ProductCreate
from app.repositories import product_repo
from app.services import auth_service # Import auth_service
from app.models import User # Import User model for type hinting current_user
from decimal import Decimal # Import Decimal

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/products", response_class=HTMLResponse)
async def list_products(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(auth_service.get_current_active_user) # Protect this route
):
    """List all products (admin/seed helper)."""
    products = product_repo.get_all(db)
    # Simple HTML list
    html = "<h2>Products</h2><table border='1' cellpadding='8'><tr>"
    html += "<th>Product ID</th><th>Name</th><th>Stock</th><th>Unit Price</th><th>Tax %</th></tr>"
    for p in products:
        # Convert Decimal to float for HTML rendering (or format as string)
        unit_price_str = f"₹{p.unit_price:.2f}" if isinstance(p.unit_price, Decimal) else f"₹{p.unit_price:.2f}"
        tax_percentage_str = f"{p.tax_percentage:.2f}%" if isinstance(p.tax_percentage, Decimal) else f"{p.tax_percentage:.2f}%"
        html += f"<tr><td>{p.product_id}</td><td>{p.name}</td><td>{p.available_stock}</td>"
        html += f"<td>{unit_price_str}</td><td>{tax_percentage_str}</td></tr>"
    html += "</table><br><a href='/billing'>Go to Billing</a>"
    return templates.TemplateResponse(
        "products_list.html", # Assuming a products_list.html template exists or can be created
        {
            "request": request,
            "products": products,
            "current_user": current_user # Pass user info to template
        },
    )


@router.post("/products/seed")
async def seed_products(
    db: Session = Depends(get_db),
    current_user: User = Depends(auth_service.get_current_active_admin_user) # Admin protection
):
    """Seed sample products (call once for setup)."""
    from app.repositories import denomination_repo

    sample_products = [
        ProductCreate(product_id="PROD001", name="Laptop", available_stock=50, unit_price=Decimal("45000.00"), tax_percentage=Decimal("18.0")),
        ProductCreate(product_id="PROD002", name="Mouse", available_stock=200, unit_price=Decimal("500.00"), tax_percentage=Decimal("12.0")),
        ProductCreate(product_id="PROD003", name="Keyboard", available_stock=150, unit_price=Decimal("1500.00"), tax_percentage=Decimal("12.0")),
        ProductCreate(product_id="PROD004", name="Monitor", available_stock=30, unit_price=Decimal("15000.00"), tax_percentage=Decimal("18.0")),
        ProductCreate(product_id="PROD005", name="USB Cable", available_stock=500, unit_price=Decimal("200.00"), tax_percentage=Decimal("5.0")),
        ProductCreate(product_id="PROD006", name="Headphones", available_stock=100, unit_price=Decimal("2500.00"), tax_percentage=Decimal("12.0")),
    ]

    created = []
    for p in sample_products:
        existing = product_repo.get_by_product_id(db, p.product_id)
        if not existing:
            product_repo.create(db, p, commit=True) # Commit here as it's a standalone operation
            created.append(p.product_id)

    # Also seed denominations
    denomination_values = [500, 50, 20, 10, 5, 2, 1]
    default_counts = {500: 100, 50: 200, 20: 200, 10: 500, 5: 500, 2: 500, 1: 1000}
    for v in denomination_values:
        denomination_repo.create_or_update(db, v, default_counts[v], commit=True) # Commit here

    return JSONResponse(
        content={
            "message": "Seed complete",
            "products_created": created,
            "denominations_seeded": denomination_values,
        }
    )
