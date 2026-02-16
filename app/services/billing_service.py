from sqlalchemy.orm import Session
from app.schemas import InvoiceItemInput, InvoiceDomainResult, LineItemResult
from app.repositories import product_repo, customer_repo, invoice_repo, denomination_repo
from app.services.denomination_service import compute_change_breakdown
from decimal import Decimal # Import Decimal

class BillingError(Exception):
    """Custom exception for billing validation errors."""
    pass


def generate_invoice(
    db: Session,
    customer_email: str,
    items_input: list[InvoiceItemInput],
    shop_denominations_input: dict[int, int],
    amount_paid: Decimal, # Changed from float
) -> InvoiceDomainResult:
    """
    Main billing logic:
    1. Fetch/create customer
    2. Validate products and stock
    3. Compute line totals and overall totals
    4. Validate payment amount
    5. Compute change breakdown
    6. Update stock and denomination counts
    7. Create invoice records
    8. Return result for rendering
    """
    try:
        # 1. Fetch or create customer
        customer = customer_repo.get_or_create_by_email(db, customer_email)
        db.flush() # Ensure customer ID is available if newly created

        # 2. Resolve products and validate
        line_items = []
        for item_input in items_input:
            product = product_repo.get_by_product_id_for_update(db, item_input.product_id) # Use for update to lock product
            if not product:
                raise BillingError(f"Product '{item_input.product_id}' not found.")
            if product.is_deleted:
                raise BillingError(f"Product '{item_input.product_id}' is no longer available.")
            if item_input.quantity <= 0:
                raise BillingError(
                    f"Quantity for '{item_input.product_id}' must be positive."
                )
            if item_input.quantity > product.available_stock:
                raise BillingError(
                    f"Insufficient stock for '{product.name}' "
                    f"(requested: {item_input.quantity}, available: {product.available_stock})."
                )
            line_items.append((product, item_input.quantity))

        # 3. Compute line totals
        computed_items = []
        total_price_without_tax = Decimal('0.00') # Changed from float
        total_tax = Decimal('0.00') # Changed from float
        total_price_with_tax = Decimal('0.00') # Changed from float

        for product, quantity in line_items:
            unit_price = Decimal(str(product.unit_price)) # Convert to Decimal
            tax_pct = Decimal(str(product.tax_percentage)) # Convert to Decimal

            line_total_without_tax = unit_price * quantity
            line_tax = line_total_without_tax * (tax_pct / Decimal('100'))
            line_total_with_tax = line_total_without_tax + line_tax

            total_price_without_tax += line_total_without_tax
            total_tax += line_tax
            total_price_with_tax += line_total_with_tax

            computed_items.append({
                "product": product,
                "quantity": quantity,
                "unit_price": unit_price.quantize(Decimal('0.01')), # Quantize for storage/display
                "tax_percentage": tax_pct.quantize(Decimal('0.01')), # Quantize for storage/display
                "line_total_without_tax": line_total_without_tax.quantize(Decimal('0.01')),
                "line_tax": line_tax.quantize(Decimal('0.01')),
                "line_total_with_tax": line_total_with_tax.quantize(Decimal('0.01')),
            })

        total_price_without_tax = total_price_without_tax.quantize(Decimal('0.01'))
        total_tax = total_tax.quantize(Decimal('0.01'))
        total_price_with_tax = total_price_with_tax.quantize(Decimal('0.01'))

        # 4. Validate payment
        if amount_paid < total_price_with_tax:
            raise BillingError(
                f"Insufficient payment. Total: ₹{total_price_with_tax:.2f}, "
                f"Paid: ₹{amount_paid:.2f}"
            )

        change_to_return = amount_paid - total_price_with_tax
        change_to_return = change_to_return.quantize(Decimal('0.01'))

        # 5. Compute change breakdown
        # Get denominations from DB for locking and current counts
        db_denominations = {d.value: d for d in denomination_repo.get_all_sorted_desc(db)}
        # Use available counts from the database for change computation
        db_available_counts = {v: d.available_count for v, d in db_denominations.items()}

        change_breakdown, unfulfilled_change = compute_change_breakdown(
            change_to_return, db_available_counts # Use DB counts for logic
        )

        if unfulfilled_change > Decimal('0.00'): # Compare with Decimal
            # Decide policy here: allow partial change or raise error
            raise BillingError(f"Cannot provide exact change. Unfulfilled amount: ₹{unfulfilled_change:.2f}")


        # 6. Update product stocks
        for item in computed_items:
            product = item["product"] # This product object is already locked by get_by_product_id_for_update
            new_stock = product.available_stock - item["quantity"]
            product_repo.update_stock(db, product.product_id, new_stock) # Updates the object in session, flushes

        # 7. Update denomination counts in DB
        denom_updates_for_repo = []
        for cd in change_breakdown:
            db_denom = db_denominations.get(cd.denomination_value) # Get the locked denomination object
            if db_denom:
                db_denom.available_count -= cd.count_given
                denom_updates_for_repo.append((db_denom.value, db_denom.available_count)) # Update list for potential future use
            else:
                # This should ideally not happen if denominations are pre-seeded and checked
                raise BillingError(f"Denomination ₹{cd.denomination_value} not found in DB for update.")

        # Call repo update for all denominations at once
        denomination_repo.update_counts(db, denom_updates_for_repo) # Flushes changes

        # 8. Create invoice record
        items_data = []
        for item in computed_items:
            items_data.append({
                "product_db_id": item["product"].id,
                "quantity": item["quantity"],
                "unit_price": item["unit_price"],
                "tax_percentage": item["tax_percentage"],
                "line_total_without_tax": item["line_total_without_tax"],
                "line_tax": item["line_tax"],
                "line_total_with_tax": item["line_total_with_tax"],
            })

        change_data = [
            {"denomination_value": cd.denomination_value, "count_given": cd.count_given}
            for cd in change_breakdown
        ]

        invoice = invoice_repo.create_invoice_with_items_and_change(
            db=db,
            customer_id=customer.id,
            total_price_without_tax=total_price_without_tax,
            total_tax=total_tax,
            total_price_with_tax=total_price_with_tax,
            amount_paid_by_customer=amount_paid,
            change_to_return=change_to_return,
            items_data=items_data,
            change_data=change_data,
        )

        db.commit() # COMMIT the transaction if everything succeeded

        # 9. Build result for template rendering (after commit)
        result_items = []
        for item in computed_items:
            result_items.append(
                LineItemResult(
                    product_id=item["product"].product_id,
                    product_name=item["product"].name,
                    unit_price=item["unit_price"],
                    quantity=item["quantity"],
                    tax_percentage=item["tax_percentage"],
                    line_total_without_tax=item["line_total_without_tax"],
                    line_tax=item["line_tax"],
                    line_total_with_tax=item["line_total_with_tax"],
                )
            )

        return InvoiceDomainResult(
            invoice_id=invoice.id,
            customer_email=customer.email,
            items=result_items,
            total_price_without_tax=total_price_without_tax,
            total_tax=total_tax,
            total_price_with_tax=total_price_with_tax,
            amount_paid=amount_paid,
            change_to_return=change_to_return,
            change_breakdown=change_breakdown,
            unfulfilled_change=unfulfilled_change,
            created_at=invoice.created_at,
        )

    except BillingError:
        db.rollback() # Rollback on business logic errors
        raise # Re-raise the original error
    except Exception as e:
        db.rollback() # Rollback on unexpected errors
        raise BillingError(f"An unexpected error occurred during billing: {e}") # Wrap as BillingError for consistency


