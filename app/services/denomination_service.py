from app.schemas import ChangeDenominationResult
from decimal import Decimal # Import Decimal

def compute_change_breakdown(
    change_to_return: Decimal, # Changed from float
    available_denominations: dict[int, int],  # value -> available_count
) -> tuple[list[ChangeDenominationResult], Decimal]: # Changed float to Decimal
    """
    Greedy algorithm to compute change breakdown.

    Args:
        change_to_return: The amount of change to give back.
        available_denominations: Dict of denomination_value -> available_count.

    Returns:
        Tuple of (list of ChangeDenominationResult, unfulfilled_change).
    """
    change_remaining = change_to_return # Already Decimal
    result = []

    # Sort denominations in descending order
    sorted_denoms = sorted(available_denominations.keys(), reverse=True)

    for value in sorted_denoms:
        if change_remaining <= Decimal('0'): # Compare with Decimal
            break

        available_count = available_denominations[value]
        if available_count <= 0:
            continue
        
        decimal_value = Decimal(str(value)) # Convert int value to Decimal for arithmetic

        if change_remaining >= decimal_value: # Only try to use if change remaining is enough
            max_notes_by_value = int(change_remaining // decimal_value)
            count_to_use = min(max_notes_by_value, available_count)

            if count_to_use > 0:
                result.append(
                    ChangeDenominationResult(
                        denomination_value=value,
                        count_given=count_to_use,
                    )
                )
                change_remaining -= (Decimal(str(count_to_use)) * decimal_value) # Perform Decimal arithmetic

    return result, change_remaining.quantize(Decimal('0.01')) # Quantize to 2 decimal places
