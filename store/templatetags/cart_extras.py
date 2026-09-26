from django import template

register = template.Library()


@register.filter
def cart_total(cart):
    """
    Returns the total number of product units currently
    stored in the shopping cart session.
    """
    if not isinstance(cart, dict):
        return 0

    total = 0

    for quantity in cart.values():
        try:
            total += int(quantity)
        except (TypeError, ValueError):
            continue

    return total
