
from django.db import models
from django.contrib.auth.models import User
from base.models import BaseModel
from django.db.models.signals import post_save
from django.dispatch import receiver
import uuid
from base.emails import send_account_activation_email


class Profile(BaseModel):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    is_email_verified = models.BooleanField(default=False)
    email_token = models.CharField(max_length=100, null=True, blank=True)
    profile_image = models.ImageField(upload_to='profile', null=True, blank=True)



@receiver(post_save, sender=User)
def send_email_token(sender, instance, created, raw=False, **kwargs):
    # Do not create profiles or send emails during fixture imports.
    if raw:
        return

    try:
        if created:
            email_token = str(uuid.uuid4())
            Profile.objects.create(user=instance, email_token=email_token)

            if instance.email:
                send_account_activation_email(instance.email, email_token)

    except Exception as e:
        print(f"EMAIL ERROR: {e}")
        raise



# ================= CART MODEL =================

class Cart(BaseModel):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='carts'
    )

    address = models.ForeignKey(
    'Address',
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
    related_name='carts'
)



    # Permanent delivery address snapshot for this order
    delivery_full_name = models.CharField(
        max_length=150,
        blank=True,
        default=''
    )

    delivery_phone = models.CharField(
        max_length=20,
        blank=True,
        default=''
    )

    delivery_address_line = models.TextField(
        blank=True,
        default=''
    )

    delivery_city = models.CharField(
        max_length=100,
        blank=True,
        default=''
    )

    delivery_province = models.CharField(
        max_length=100,
        blank=True,
        default=''
    )

    delivery_postal_code = models.CharField(
        max_length=20,
        blank=True,
        default=''
    )

    delivery_country = models.CharField(
        max_length=100,
        blank=True,
        default=''
    )



    coupon = models.ForeignKey(
        'products.Coupon',
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )

    is_paid = models.BooleanField(default=False)

    def get_cart_total(self):
        cart_items = self.cart_items.all()

        total = 0

        for cart_item in cart_items:
            total += cart_item.get_total_price()

        if self.coupon:
            if not self.coupon.is_expired and total >= self.coupon.minimum_amount:
                total -= self.coupon.discount_price

        return max(0, total)


# ================= CART ITEM MODEL =================

class CartItem(BaseModel):
    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,
        related_name='cart_items'
    )

    product = models.ForeignKey(
        'products.Product',
        on_delete=models.CASCADE
    )

    color_variant = models.ForeignKey(
        'products.ColorVariant',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    size_variant = models.ForeignKey(
        'products.SizeVariant',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    quantity = models.PositiveIntegerField(default=1)

    def get_total_price(self):
        price = self.product.price

        if self.color_variant:
            price += self.color_variant.price

        if self.size_variant:
            price += self.size_variant.price

        return price * self.quantity

    def __str__(self):
        return self.product.product_name







# ================= PAYMENT MODEL =================

class Payment(BaseModel):

    PAYMENT_STATUS = (
        ('pending', 'Pending'),
        ('succeeded', 'Succeeded'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='payments'
    )

    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,
        related_name='payments'
    )

    # Stripe Checkout Session ID
    stripe_session_id = models.CharField(
        max_length=255,
        unique=True
    )

    # Stripe Payment Intent ID
    stripe_payment_intent_id = models.CharField(
        max_length=255,
        unique=True,
        null=True,
        blank=True
    )

    # Payment amount in PKR
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    currency = models.CharField(
        max_length=10,
        default='pkr'
    )

    status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS,
        default='pending'
    )

    def __str__(self):
        return f"Payment #{self.pk} - {self.status}"




# ================= ADDRESS MODEL =================

class Address(BaseModel):
    """
    Stores delivery addresses for registered users.

    Each address belongs to a specific user.
    A user can save multiple delivery addresses.
    Uses UUID primary key inherited from BaseModel.
    """

    # Connect address with its owner (Django user)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='addresses'
    )

    # Customer's full name
    full_name = models.CharField(
        max_length=150
    )

    # Customer's contact number
    phone_number = models.CharField(
        max_length=20
    )

    # House number, street, area, etc.
    address_line = models.TextField()

    # City where the customer lives
    city = models.CharField(
        max_length=100
    )

    # Province or state
    province = models.CharField(
        max_length=100
    )

    # Postal or ZIP code
    postal_code = models.CharField(
        max_length=20
    )

    # Country
    country = models.CharField(
        max_length=100
    )

    # Display customer name and city in Django Admin
    def __str__(self):
        return f"{self.full_name} - {self.city}"
