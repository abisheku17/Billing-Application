from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime
from decimal import Decimal # Import Decimal

# --- Product ---
class ProductCreate(BaseModel):
    product_id: str
    name: str
    available_stock: int
    unit_price: Decimal # Changed from float
    tax_percentage: Decimal # Changed from float


class ProductRead(BaseModel):
    id: int
    product_id: str
    name: str
    available_stock: int
    unit_price: Decimal # Changed from float
    tax_percentage: Decimal # Changed from float

    class Config:
        from_attributes = True
        json_encoders = {Decimal: float} # Add json_encoders for Decimal


# --- Customer ---
class CustomerRead(BaseModel):
    id: int
    email: str
    created_at: datetime

    class Config:
        from_attributes = True
        json_encoders = {Decimal: float} # Add json_encoders for Decimal


# --- Invoice Item Input (from form) ---
class InvoiceItemInput(BaseModel):
    product_id: str  # Human-readable product code
    quantity: int


# --- Billing Request ---
class BillingRequest(BaseModel):
    customer_email: str
    items: list[InvoiceItemInput]
    denominations: dict[int, int]  # value -> available count
    cash_paid: Decimal # Changed from float


# --- Denomination ---
class DenominationRead(BaseModel):
    id: int
    value: int
    available_count: int

    class Config:
        from_attributes = True
        json_encoders = {Decimal: float} # Add json_encoders for Decimal


# --- Change Denomination Result ---
class ChangeDenominationResult(BaseModel):
    denomination_value: int
    count_given: int


# --- Line Item Result (for invoice display) ---
class LineItemResult(BaseModel):
    product_id: str
    product_name: str
    unit_price: Decimal # Changed from float
    quantity: int
    tax_percentage: Decimal # Changed from float
    line_total_without_tax: Decimal # Changed from float
    line_tax: Decimal # Changed from float
    line_total_with_tax: Decimal # Changed from float


# --- Invoice Domain Result (returned by BillingService) ---
class InvoiceDomainResult(BaseModel):
    invoice_id: int
    customer_email: str
    items: list[LineItemResult]
    total_price_without_tax: Decimal # Changed from float
    total_tax: Decimal # Changed from float
    total_price_with_tax: Decimal # Changed from float
    amount_paid: Decimal # Changed from float
    change_to_return: Decimal # Changed from float
    change_breakdown: list[ChangeDenominationResult]
    unfulfilled_change: Decimal # Changed from float  # Remaining change if exact not possible
    created_at: datetime

    class Config:
        json_encoders = {Decimal: float} # Add json_encoders for Decimal


# --- Invoice Read (for history) ---
class InvoiceRead(BaseModel):
    id: int
    customer_email: str
    total_price_with_tax: Decimal # Changed from float
    amount_paid_by_customer: Decimal # Changed from float
    created_at: datetime
    class Config:
        from_attributes = True
        json_encoders = {Decimal: float} # Add json_encoders for Decimal

# --- User ---
class UserBase(BaseModel):
    email: EmailStr

class UserCreate(UserBase):
    password: str

class UserInDB(UserBase):
    id: int
    hashed_password: str
    is_active: bool
    is_admin: bool

    class Config:
        from_attributes = True

class UserRead(UserBase):
    id: int
    is_active: bool
    is_admin: bool

    class Config:
        from_attributes = True

# --- Auth Tokens ---
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None

