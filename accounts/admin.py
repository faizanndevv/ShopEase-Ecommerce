
from django.contrib import admin
from .models import Profile, Cart, CartItem, Payment, Address

# Register existing models
admin.site.register(Profile)
admin.site.register(Cart)
admin.site.register(CartItem)


# ================= ADDRESS ADMIN =================

@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):

    # Columns displayed in Django Admin
    list_display = (
        'uid',
        'user',
        'full_name',
        'phone_number',
        'city',
        'province',
        'country',
        'created_at',
    )

    # Filters available in the sidebar
    list_filter = (
        'city',
        'province',
        'country',
        'created_at',
    )

    # Search addresses using customer information
    search_fields = (
        'full_name',
        'phone_number',
        'city',
        'postal_code',
        'user__username',
    )


# ================= PAYMENT ADMIN =================

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):

    list_display = (
        'uid',
        'user',
        'cart',
        'stripe_session_id',
        'stripe_payment_intent_id',
        'amount',
        'currency',
        'status',
        'created_at',
    )

    list_filter = ('status', 'currency', 'created_at')

    search_fields = (
        'stripe_session_id',
        'stripe_payment_intent_id',
        'user__username',
    )

    readonly_fields = (
        'stripe_session_id',
        'stripe_payment_intent_id',
        'amount',
        'currency',
        'created_at',
    )
