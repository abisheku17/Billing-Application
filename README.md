# Billing System

A mini billing system built with **Python**, **FastAPI**, **SQLAlchemy**, **PostgreSQL**, **Jinja2 templates**, and **Alembic** for database migrations.

## Features

- **Create Bills**: Add customer email, multiple products with quantities, enter shop denominations, and cash paid.
- **Invoice Generation**: Automatically calculates line totals, taxes, grand total, and change denomination breakdown.
- **Purchase History**: View all purchases by customer email, with detailed invoice views.
- **Async Email**: Sends invoice email to customer in the background (logs to console in dev mode).
- **Denomination Management**: Greedy algorithm to compute optimal change breakdown from available shop cash.

## Tech Stack

- Python 3.10+
- FastAPI + Uvicorn
- SQLAlchemy ORM + PostgreSQL
- Alembic (migrations)
- Jinja2 Templates
- Pydantic (data validation)

## Project Structure

```
billing_system/
  app/
    main.py            # FastAPI app entry point
    config.py          # Settings from environment variables
    db.py              # Database engine & session
    models.py          # SQLAlchemy models
    schemas.py         # Pydantic schemas
    repositories/      # Database access layer
    services/          # Business logic layer
    api/               # FastAPI route handlers
    templates/         # Jinja2 HTML templates
    static/            # CSS/JS static files
  migrations/          # Alembic migrations
  requirements.txt
  .env                 # Environment variables (not committed)
  README.md
```

## Setup

### 1. Create a Virtual Environment

```bash
cd billing_system
python3 -m venv venv
source venv/bin/activate  # macOS/Linux
venv\Scripts\Activate.ps1 # windows
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Edit the `.env` file with your settings:

```env
DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/billing_db
MAIL_USERNAME=your_email@gmail.com
MAIL_PASSWORD=your_password
MAIL_FROM=your_email@gmail.com
MAIL_PORT=587
MAIL_SERVER=smtp.gmail.com
```

### 4. Create the PostgreSQL Database

```bash
createdb billing_db
# Or via psql:
# psql -U postgres -c "CREATE DATABASE billing_db;"
```

### 5. Run Migrations

```bash
alembic upgrade head
```

### 6. Seed Sample Data

Start the app first, then call the seed endpoint:

```bash
# Start the app
uvicorn app.main:app --reload

# In another terminal, seed products and denominations:
curl -X POST http://localhost:8000/products/seed
```

This creates 6 sample products and initializes denomination counts.

### 7. Access the Application

- **Billing Page**: [http://localhost:8000/billing](http://localhost:8000/billing)
- **Products List**: [http://localhost:8000/products](http://localhost:8000/products)
- **Purchase History**: `http://localhost:8000/customers/{email}/purchases`
- **Invoice Detail**: `http://localhost:8000/invoices/{id}`

## Usage Flow

1. Go to `/billing`.
2. Enter a customer email.
3. Add products by Product ID (e.g., `PROD001`) and quantity.
4. Enter the shop's available denominations (pre-filled from DB).
5. Enter the cash paid by the customer.
6. Click **Generate Bill**.
7. View the invoice with calculated totals and change breakdown.
8. View purchase history by entering an email on the billing page.

## Assumptions

- **Tax rounding**: All line totals and taxes are rounded to 2 decimal places.
- **Denomination counts on Page 1**: Represent the current shop stock of cash. These are updated after each transaction.
- **Missing products**: Returns an error message and does not process the bill.
- **Insufficient stock**: Returns an error message.
- **Insufficient payment**: Returns an error message.
- **Inexact change**: If exact change cannot be given with available denominations, the best-effort breakdown is shown with a warning about remaining unfulfilled change.
- **Email sending**: In development mode, emails are logged to the console. Enable real SMTP by uncommenting the section in `email_service.py`.

## Database Schema

| Table | Description |
|-------|-------------|
| `products` | Product catalog with stock, price, and tax |
| `customers` | Customer records (email-based) |
| `denominations` | Shop's available cash denominations |
| `invoices` | Generated invoices with totals |
| `invoice_items` | Line items per invoice (price snapshots) |
| `invoice_change_denominations` | Change breakdown per invoice |
