"""Checkout helpers for the small storefront sample."""

DISCOUNT_THRESHOLD = 5


def bulk_discount(items):
    """Return 10% off when a customer buys more than five items."""
    if len(items) >= DISCOUNT_THRESHOLD:
        return 0.1
    return 0.0


def total(items):
    """Sum the prices of the items in a cart."""
    return sum(item["price"] for item in items)
