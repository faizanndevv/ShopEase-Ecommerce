
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.http import HttpResponseRedirect, HttpResponse, request
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST

from products.models import Product, ColorVariant, SizeVariant, Coupon
from .models import Profile, Cart, CartItem, Payment, Address
from django.contrib.auth.decorators import login_required

import stripe
from django.conf import settings
from django.urls import reverse


from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

from django.http import JsonResponse
from django.db.models import Prefetch






from django.db.models import Sum, F, Value, DecimalField, ExpressionWrapper
from django.db.models.functions import Coalesce
from decimal import Decimal





# ================= LOGIN PAGE =================

def login_page(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')

        user_obj = User.objects.filter(username=email).first()

        if not user_obj:
            messages.warning(request, 'Account Not Found!')
            return HttpResponseRedirect(request.path)

        # Require email verification for customers.
        # Superusers can log in without email verification.
        if not user_obj.is_superuser and not user_obj.profile.is_email_verified:
            messages.warning(request, 'Your account is not verified!')
            return HttpResponseRedirect(request.path)

        user = authenticate(username=email, password=password)

        if user:
            login(request, user)

            # Send staff/admin users to the dashboard.
            if user.is_staff:
                return redirect('/dashboard/')

            # Send normal customers to the storefront.
            return redirect('/')

        messages.error(request, 'Invalid email or password.')
        return HttpResponseRedirect(request.path)

    return render(request, 'accounts/login.html')



# ================= REGISTER PAGE =================

def register_page(request):
    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        password = request.POST.get('password')

        user_obj = User.objects.filter(username=email)

        if user_obj.exists():
            messages.warning(request, 'Email is already taken.')
            return HttpResponseRedirect(request.path)

        user_obj = User.objects.create(
            username=email,
            first_name=first_name,
            last_name=last_name,
            email=email
        )

        user_obj.set_password(password)
        user_obj.save()

        messages.success(request, 'An Email is sent to your email.')
        return HttpResponseRedirect(request.path)

    return render(request, 'accounts/register.html')




# ================= LOGOUT =================

def logout_page(request):
    logout(request)
    messages.success(request, 'You have been logged out.')
    return redirect('login')






# ================= ACTIVATE EMAIL =================

def activate_email(request, email_token):
    try:
        user = Profile.objects.get(email_token=email_token)
        user.is_email_verified = True
        user.save()

        return redirect('/')

    except Profile.DoesNotExist:
        return HttpResponse('Invalid Email Token')



def get_optimized_cart_items():
    return CartItem.objects.select_related(
        'product',
        'color_variant',
        'size_variant'
    )

# ================= CART PAGE =================

@login_required(login_url='/accounts/login/')
def cart_page(request):

    cart = Cart.objects.filter(
        user=request.user,
        is_paid=False
    ).select_related(
        'coupon'
    ).prefetch_related(
        Prefetch(
            'cart_items',
            queryset=get_optimized_cart_items()
        )
    ).first()

    cart_items = []
    total = 0

    if cart:
        cart_items = cart.cart_items.all()
        total = cart.get_cart_total()

    context = {
        'cart': cart,
        'cart_items': cart_items,
        'total': total,
    }

    return render(request, 'accounts/cart.html', context)



# ================= ADD TO CART =================

@login_required(login_url='/accounts/login/')
@require_POST
def add_to_cart(request):

    product_id = request.POST.get('product_id')
    color_id = request.POST.get('color_variant')
    size_id = request.POST.get('size_variant')
    quantity = request.POST.get('quantity', 1)

    # Check product ID
    if not product_id:
        messages.error(request, 'Product not found!')
        return redirect(request.META.get('HTTP_REFERER', '/'))

    # Get product using UUID primary key
    product = get_object_or_404(Product, pk=product_id)

    # Validate quantity
    try:
        quantity = int(quantity)

        if quantity < 1:
            raise ValueError

    except (ValueError, TypeError):
        messages.error(request, 'Invalid quantity!')
        return redirect(request.META.get('HTTP_REFERER', '/'))

    # Get selected color
    color_variant = None

    if product.color_variant.exists():

        if not color_id:
            messages.warning(request, 'Please select a color!')
            return redirect(request.META.get('HTTP_REFERER', '/'))

        color_variant = get_object_or_404(
            product.color_variant,
            pk=color_id
        )

    # Get selected size
    size_variant = None

    if product.size_variant.exists():

        if not size_id:
            messages.warning(request, 'Please select a size!')
            return redirect(request.META.get('HTTP_REFERER', '/'))

        size_variant = get_object_or_404(
            product.size_variant,
            pk=size_id
        )

    # Get or create cart
    cart = Cart.objects.filter(
        user=request.user,
        is_paid=False
    ).first()

    if not cart:
        cart = Cart.objects.create(user=request.user)

    # Check existing cart item
    cart_item = CartItem.objects.filter(
        cart=cart,
        product=product,
        color_variant=color_variant,
        size_variant=size_variant
    ).first()

    if not cart_item:
        CartItem.objects.create(
            cart=cart,
            product=product,
            color_variant=color_variant,
            size_variant=size_variant,
            quantity=quantity
        )

        messages.success(
            request,
            'Product added to cart successfully!'
        )

    return redirect('cart')


# ================= APPLY COUPON =================

@login_required(login_url='/accounts/login/')
@require_POST
def apply_coupon(request):

    coupon_code = request.POST.get('coupon_code', '').strip()

    cart = Cart.objects.filter(
        user=request.user,
        is_paid=False
    ).first()

    if not cart:
        messages.warning(request, 'Your cart is empty!')
        return redirect('cart')

    try:
        coupon = Coupon.objects.get(
            coupon_code__iexact=coupon_code
        )

        # Calculate subtotal before discount
        subtotal = sum(
            item.get_total_price()
            for item in cart.cart_items.all()
        )

        if coupon.is_expired:
            messages.warning(
                request,
                'This coupon has expired!'
            )

        elif subtotal < coupon.minimum_amount:
            messages.warning(
                request,
                f'Minimum cart amount should be {coupon.minimum_amount}!'
            )

        else:
            cart.coupon = coupon
            cart.save()

            messages.success(
                request,
                'Coupon applied successfully!'
            )

    except Coupon.DoesNotExist:
        messages.error(
            request,
            'Invalid coupon code!'
        )

    return redirect('cart')


# ================= REMOVE COUPON =================

@login_required(login_url='/accounts/login/')
@require_POST
def remove_coupon(request):

    cart = Cart.objects.filter(
        user=request.user,
        is_paid=False
    ).first()

    if cart and cart.coupon:
        cart.coupon = None
        cart.save()

        messages.success(
            request,
            'Coupon removed successfully!'
        )

    return redirect('cart')



# ================= REMOVE CART ITEM =================

@login_required(login_url='/accounts/login/')
@require_POST
def remove_cart_item(request, item_id):

    cart_item = get_object_or_404(
        CartItem,
        pk=item_id,
        cart__user=request.user,
        cart__is_paid=False
    )

    cart_item.delete()

    messages.success(
        request,
        'Product removed from cart successfully!'
    )

    return redirect('cart')









@login_required(login_url='/accounts/login/')
@require_POST
def update_cart_quantity(request, item_id):

    # Retrieve only the requested cart item and its required relations.
    cart_item = get_object_or_404(
        CartItem.objects.select_related(
            'cart__coupon',
            'product',
            'color_variant',
            'size_variant'
        ),
        uid=item_id,
        cart__user=request.user,
        cart__is_paid=False
    )

    # Validate quantity.
    try:
        quantity = int(request.POST.get('quantity'))

        if quantity < 1:
            raise ValueError

    except (ValueError, TypeError):
        return JsonResponse({
            'success': False,
            'message': 'Invalid quantity!'
        }, status=400)

    # Update only the quantity field.
    cart_item.quantity = quantity
    cart_item.save(update_fields=['quantity'])

    cart = cart_item.cart

    # Calculate the updated item's subtotal.
    subtotal = cart_item.get_total_price()

    # Calculate all cart item totals directly in the database.
    decimal_field = DecimalField(max_digits=12, decimal_places=2)

    unit_price = ExpressionWrapper(
        F('product__price')
        + Coalesce(
            F('color_variant__price'),
            Value(Decimal('0.00'), output_field=decimal_field)
        )
        + Coalesce(
            F('size_variant__price'),
            Value(Decimal('0.00'), output_field=decimal_field)
        ),
        output_field=decimal_field
    )

    item_total = ExpressionWrapper(
        unit_price * F('quantity'),
        output_field=decimal_field
    )

    result = CartItem.objects.filter(
        cart=cart
    ).aggregate(
        subtotal=Sum(item_total)
    )

    total = result['subtotal'] or Decimal('0.00')

    # Apply the existing coupon rules.
    if cart.coupon:
        if (
            not cart.coupon.is_expired
            and total >= cart.coupon.minimum_amount
        ):
            total -= cart.coupon.discount_price

    total = max(Decimal('0.00'), total)

    return JsonResponse({
        'success': True,
        'quantity': cart_item.quantity,
        'subtotal': float(subtotal),
        'total': float(total),
        'message': 'Cart updated successfully!'
    })















# # ================= UPDATE CART QUANTITY (AJAX) =================

# @login_required(login_url='/accounts/login/')
# @require_POST
# def update_cart_quantity(request, item_id):

#     # Retrieve the CartItem with its related objects.
#     cart_item = get_object_or_404(
#         CartItem.objects.select_related(
#             'cart__coupon',
#             'product',
#             'color_variant',
#             'size_variant'
#         ).prefetch_related(
#             Prefetch(
#                 'cart__cart_items',
#                 queryset=get_optimized_cart_items()
#             )
#         ),
#         pk=item_id,
#         cart__user=request.user,
#         cart__is_paid=False
#     )

#     # Validate quantity.
#     try:
#         quantity = int(request.POST.get('quantity'))

#         if quantity < 1:
#             return JsonResponse({
#                 'success': False,
#                 'message': 'Quantity must be at least 1!'
#             }, status=400)

#     except (ValueError, TypeError):
#         return JsonResponse({
#             'success': False,
#             'message': 'Invalid quantity!'
#         }, status=400)

#     # Update only the quantity column.
#     cart_item.quantity = quantity
#     cart_item.save(update_fields=['quantity'])

#     cart = cart_item.cart

#     # Calculate updated subtotal and cart total.
#     subtotal = cart_item.get_total_price()
#     total = cart.get_cart_total()

#     return JsonResponse({
#         'success': True,
#         'quantity': cart_item.quantity,
#         'subtotal': float(subtotal),
#         'total': float(total),
#         'message': 'Cart updated successfully!'
#     })







#USER PROFILE PAGE

@login_required(login_url='/accounts/login/')
def profile_page(request):

    # Get the logged-in user's profile
    profile, created = Profile.objects.get_or_create(
        user=request.user
    )

    # Handle profile form submission
    if request.method == 'POST':

        # Update user's first and last name
        request.user.first_name = request.POST.get('first_name', '').strip()
        request.user.last_name = request.POST.get('last_name', '').strip()

        request.user.save()

        # Update profile picture if a new image is uploaded
        profile_image = request.FILES.get('profile_image')

        if profile_image:
            profile.profile_image = profile_image
            profile.save()

        messages.success(
            request,
            'Profile updated successfully!'
        )

        return redirect('profile')

    # Profile page context
    context = {
        'profile': profile,
    }

    return render(
        request,
        'accounts/profile.html',
        context
    )








# DELIVERY ADDRESS PAGE

@login_required(login_url='/accounts/login/')
def address_page(request):

    # Get the current user's unpaid cart.
    cart = Cart.objects.filter(
        user=request.user,
        is_paid=False
    ).first()

    # Prevent checkout if the cart is empty.
    if not cart or not cart.cart_items.exists():
        messages.warning(request, 'Your cart is empty!')
        return redirect('cart')

    # Get the user's most recently saved address.
    saved_address = Address.objects.filter(
        user=request.user
    ).order_by('-created_at').first()

    # Handle address form submission.
    if request.method == 'POST':

        # Collect and clean submitted form data.
        full_name = request.POST.get('full_name', '').strip()
        phone_number = request.POST.get('phone_number', '').strip()
        address_line = request.POST.get('address_line', '').strip()
        city = request.POST.get('city', '').strip()
        province = request.POST.get('province', '').strip()
        postal_code = request.POST.get('postal_code', '').strip()
        country = request.POST.get('country', '').strip()

        # Validate all required address fields.
        if not all([
            full_name,
            phone_number,
            address_line,
            city,
            province,
            postal_code,
            country
        ]):
            messages.error(
                request,
                'Please complete all required address fields.'
            )

            return render(
                request,
                'accounts/address.html',
                {'saved_address': saved_address}
            )

        # Save the delivery address in the customer's address book.
        address = Address.objects.create(
            user=request.user,
            full_name=full_name,
            phone_number=phone_number,
            address_line=address_line,
            city=city,
            province=province,
            postal_code=postal_code,
            country=country
        )

        # Link the saved address with the current cart.
        cart.address = address

        # Save a permanent snapshot of the checkout address.
        # Editing or deleting the saved address later will not
        # change the address stored with this order.
        cart.delivery_full_name = address.full_name
        cart.delivery_phone = address.phone_number
        cart.delivery_address_line = address.address_line
        cart.delivery_city = address.city
        cart.delivery_province = address.province
        cart.delivery_postal_code = address.postal_code
        cart.delivery_country = address.country

        # Save the address relationship and snapshot fields.
        cart.save()

        messages.success(
            request,
            'Delivery address saved successfully!'
        )

        # Continue with the existing Stripe checkout process.
        return create_checkout_session(request)

    # Display the delivery address page.
    return render(
        request,
        'accounts/address.html',
        {'saved_address': saved_address}
    )


# ================= SAVED ADDRESSES PAGE =================

@login_required(login_url='/accounts/login/')
def addresses_page(request):

    # Get only addresses belonging to the logged-in user
    addresses = Address.objects.filter(
        user=request.user
    ).order_by('-created_at')

    context = {
        'addresses': addresses,
    }

    return render(
        request,
        'accounts/saved_addresses.html',
        context
    )


# ================= EDIT SAVED ADDRESS =================

@login_required(login_url='/accounts/login/')
def edit_address(request, address_uid):

    # Get only the address belonging to the logged-in user.
    address = get_object_or_404(
        Address,
        uid=address_uid,
        user=request.user
    )

    # Handle submitted edit form.
    if request.method == 'POST':

        # Collect and clean submitted data.
        full_name = request.POST.get('full_name', '').strip()
        phone_number = request.POST.get('phone_number', '').strip()
        address_line = request.POST.get('address_line', '').strip()
        city = request.POST.get('city', '').strip()
        province = request.POST.get('province', '').strip()
        postal_code = request.POST.get('postal_code', '').strip()
        country = request.POST.get('country', '').strip()

        # Validate required fields.
        if not all([
            full_name,
            phone_number,
            address_line,
            city,
            province,
            postal_code,
            country
        ]):
            messages.error(
                request,
                'Please complete all required address fields.'
            )

        else:
            # Update the saved address.
            address.full_name = full_name
            address.phone_number = phone_number
            address.address_line = address_line
            address.city = city
            address.province = province
            address.postal_code = postal_code
            address.country = country

            address.save()

            messages.success(
                request,
                'Address updated successfully!'
            )

            return redirect('addresses')

    # Display the edit address form.
    return render(
        request,
        'accounts/edit_address.html',
        {'address': address}
    )


# ================= DELETE SAVED ADDRESS =================

@login_required(login_url='/accounts/login/')
@require_POST
def delete_address(request, address_uid):

    # Find the address only if it belongs to the logged-in user.
    address = get_object_or_404(
        Address,
        uid=address_uid,
        user=request.user
    )

    # Delete the selected saved address.
    # The order's snapshot fields remain stored in the cart.
    address.delete()

    messages.success(
        request,
        'Address deleted successfully!'
    )

    return redirect('addresses')


# ================= CREATE STRIPE CHECKOUT SESSION =================

@login_required(login_url='/accounts/login/')
@require_POST
def create_checkout_session(request):

    # Get the current user's unpaid cart.
    cart = Cart.objects.filter(
        user=request.user,
        is_paid=False
    ).first()

    # Ensure the cart exists and contains products.
    if not cart or not cart.cart_items.exists():
        messages.warning(request, 'Your cart is empty!')
        return redirect('cart')

    # Ensure the customer has saved a delivery address.
    if not Address.objects.filter(user=request.user).exists():
        messages.warning(
            request,
            'Please provide your delivery address before payment.'
        )
        return redirect('address')

    # Attach the latest saved address if cart has no address.
    if not cart.address:
        saved_address = Address.objects.filter(
            user=request.user
        ).order_by('-created_at').first()

        if saved_address:
            cart.address = saved_address
            cart.save(update_fields=['address'])

    # Calculate the cart total.
    total = cart.get_cart_total()

    # Validate the payment amount.
    if total <= 0:
        messages.error(request, 'Invalid payment amount!')
        return redirect('cart')

    try:
        # Set the Stripe secret key.
        stripe.api_key = settings.STRIPE_SECRET_KEY

        # Create the Stripe Checkout Session.
        checkout_session = stripe.checkout.Session.create(

            line_items=[
                {
                    'price_data': {
                        'currency': 'pkr',
                        'product_data': {
                            'name': 'E-commerce Order',
                        },
                        'unit_amount': int(total * 100),
                    },
                    'quantity': 1,
                }
            ],

            mode='payment',

            success_url=request.build_absolute_uri(
                reverse('payment_success')
            ) + '?session_id={CHECKOUT_SESSION_ID}',

            cancel_url=request.build_absolute_uri(
                reverse('cart')
            ),

            metadata={
                'cart_id': str(cart.uid),
                'user_id': str(request.user.id),
            },
        )

        # Create a pending payment record.
        Payment.objects.create(
            user=request.user,
            cart=cart,
            stripe_session_id=checkout_session.id,
            amount=total,
            currency='pkr',
            status='pending'
        )

        # Redirect the customer to Stripe's payment page.
        return redirect(checkout_session.url)

    except stripe.StripeError as e:
        # Print the Stripe error for debugging.
        print(f"STRIPE PAYMENT ERROR: {e}")

        messages.error(
            request,
            'Unable to start payment. Please try again.'
        )

        return redirect('cart')


# ================= PAYMENT SUCCESS =================

@login_required(login_url='/accounts/login/')
def payment_success(request):

    session_id = request.GET.get('session_id')

    if not session_id:
        messages.error(request, 'Invalid payment session!')
        return redirect('cart')

    try:
        stripe.api_key = settings.STRIPE_SECRET_KEY

        # Retrieve the Stripe Checkout Session.
        checkout_session = stripe.checkout.Session.retrieve(
            session_id
        )

        metadata = (
            checkout_session.metadata.to_dict()
            if checkout_session.metadata else {}
        )

        # Verify the logged-in user.
        if metadata.get('user_id') != str(request.user.id):
            messages.error(request, 'Invalid payment session!')
            return redirect('cart')

        # Verify that the payment was completed.
        if checkout_session.payment_status != 'paid':
            messages.warning(request, 'Payment is not completed yet!')
            return redirect('cart')

        # Retrieve the matching payment record.
        payment = Payment.objects.get(
            stripe_session_id=checkout_session.id,
            user=request.user
        )

        # Retrieve the purchased cart.
        cart = Cart.objects.get(
            uid=metadata.get('cart_id'),
            user=request.user
        )

        # Verify that the payment belongs to this cart.
        if payment.cart_id != cart.pk:
            messages.error(request, 'Invalid payment record!')
            return redirect('cart')

        # Save the Stripe Payment Intent ID.
        payment_intent = checkout_session.payment_intent

        if not payment_intent:
            messages.error(request, 'Payment ID not found!')
            return redirect('cart')

        payment.stripe_payment_intent_id = str(payment_intent)
        payment.status = 'succeeded'
        payment.save()

        # Mark the cart as paid.
        if not cart.is_paid:
            cart.is_paid = True
            cart.save(update_fields=['is_paid'])

        print("PAYMENT SUCCESSFULLY SAVED!")
        print("STRIPE SESSION ID:", checkout_session.id)
        print("STRIPE PAYMENT INTENT:", payment_intent)
        print("PAYMENT AMOUNT:", payment.amount)
        print("PAYMENT STATUS:", payment.status)

        # Display the verified payment on the success page.
        return render(
            request,
            'accounts/payment_success.html',
            {
                'payment': payment,
            }
        )

    except Payment.DoesNotExist:
        messages.error(request, 'Payment record not found!')
        return redirect('cart')

    except Cart.DoesNotExist:
        messages.error(request, 'Order not found!')
        return redirect('cart')

    except stripe.StripeError as e:
        print(f"STRIPE ERROR: {e}")
        messages.error(request, 'Unable to verify payment!')
        return redirect('cart')


# ================= PAYMENT HISTORY =================

@login_required(login_url='/accounts/login/')
def payments_page(request):

    # Fetch only the logged-in user's payment records.
    payments = Payment.objects.filter(
        user=request.user
    ).order_by('-created_at')

    # Prepare payment records for the template.
    context = {
        'payments': payments,
    }

    return render(
        request,
        'accounts/payment_history.html',
        context
    )


# ================= DOWNLOAD PAYMENT RECEIPT PDF =================

@login_required(login_url='/accounts/login/')
def download_receipt(request, payment_uid):

    # Allow the customer to download only their own
    # successfully completed payment receipt.
    payment = get_object_or_404(
        Payment,
        uid=payment_uid,
        user=request.user,
        status='succeeded'
    )

    # Get the cart associated with this payment.
    cart = payment.cart

    # Create an in-memory PDF file.
    buffer = BytesIO()

    pdf = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()
    elements = []

    # Receipt heading.
    elements.append(
        Paragraph(
            "<b>ShopEase - Payment Receipt</b>",
            styles['Title']
        )
    )

    elements.append(Spacer(1, 20))

    # Payment information section.
    elements.append(
        Paragraph("<b>Payment Information</b>", styles['Heading2'])
    )

    payment_data = [
        ['Payment Reference', str(payment.uid)],
        ['Stripe Payment ID', payment.stripe_payment_intent_id or 'N/A'],
        ['Stripe Session ID', payment.stripe_session_id],
        ['Payment Amount', f"{payment.currency.upper()} {payment.amount}"],
        ['Payment Status', payment.status.title()],
        ['Payment Date', payment.created_at.strftime('%d %B %Y, %I:%M %p')],
    ]

    payment_table = Table(payment_data, colWidths=[150, 350])

    payment_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 8),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))

    elements.append(payment_table)
    elements.append(Spacer(1, 20))

    # Delivery address section.
    elements.append(
        Paragraph("<b>Delivery Address</b>", styles['Heading2'])
    )

    # Read the permanent address snapshot saved with this cart.
    if cart.delivery_full_name:
        address_text = (
            f"{cart.delivery_full_name}<br/>"
            f"{cart.delivery_phone}<br/>"
            f"{cart.delivery_address_line}<br/>"
            f"{cart.delivery_city}, {cart.delivery_province}<br/>"
            f"{cart.delivery_postal_code}, {cart.delivery_country}"
        )
    else:
        address_text = "Delivery address not available."

    elements.append(
        Paragraph(address_text, styles['Normal'])
    )

    elements.append(Spacer(1, 20))

    # Purchased products section.
    elements.append(
        Paragraph("<b>Purchased Products</b>", styles['Heading2'])
    )

    product_data = [
        ['Product', 'Quantity', 'Unit Price', 'Total']
    ]

    for item in cart.cart_items.all():

        product_name = item.product.product_name
        quantity = item.quantity
        item_total = item.get_total_price()
        unit_price = item_total / quantity if quantity else 0

        product_data.append([
            product_name,
            str(quantity),
            f"{payment.currency.upper()} {unit_price:.2f}",
            f"{payment.currency.upper()} {item_total:.2f}",
        ])

    product_table = Table(
        product_data,
        colWidths=[210, 60, 100, 100],
        repeatRows=1
    )

    product_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 7),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))

    elements.append(product_table)
    elements.append(Spacer(1, 20))

    # Display the final paid amount.
    elements.append(
        Paragraph(
            f"<b>Total Paid: {payment.currency.upper()} {payment.amount}</b>",
            styles['Heading2']
        )
    )

    elements.append(Spacer(1, 25))

    elements.append(
        Paragraph(
            "Thank you for shopping with ShopEase!",
            styles['Normal']
        )
    )

    # Generate the PDF document.
    pdf.build(elements)

    # Return the generated PDF as a download.
    buffer.seek(0)

    response = HttpResponse(
        buffer.getvalue(),
        content_type='application/pdf'
    )

    response['Content-Disposition'] = (
        f'attachment; filename="ShopEase_Receipt_{payment.uid}.pdf"'
    )

    buffer.close()

    return response



