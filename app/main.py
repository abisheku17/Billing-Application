import logging
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.routes_billing import router as billing_router
from app.api.routes_customers import router as customers_router
from app.api.routes_invoices import router as invoices_router
from app.api.routes_products import router as products_router
from app.api.routes_auth import router as auth_router # Import routes_auth router

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Billing System",
    description="A mini billing system with invoice generation, denomination management, and purchase history.",
    version="1.0.0",
)

# Mount static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Include routers
app.include_router(billing_router, tags=["Billing"])
app.include_router(customers_router, tags=["Customers"])
app.include_router(invoices_router, tags=["Invoices"])
app.include_router(products_router, tags=["Products"])
app.include_router(auth_router, prefix="/auth", tags=["Auth"]) # Include auth router


@app.get("/")
async def root():
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/billing")
