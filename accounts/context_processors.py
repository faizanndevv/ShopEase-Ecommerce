
from .models import Cart


# ================= CART COUNT CONTEXT PROCESSOR =================

def cart_count(request):

    # Default cart count for guest users
    count = 0

    # Only calculate cart count for logged-in users
    if request.user.is_authenticated:

        # Get the user's unpaid cart
        cart = Cart.objects.filter(
            user=request.user,
            is_paid=False
        ).first()

        # Calculate total quantity of all cart items
        if cart:
            count = sum(
                item.quantity
                for item in cart.cart_items.all()
            )

    # Make cart_count available in all templates
    return {
        'cart_count': count
    }
