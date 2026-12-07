from django.urls import path
from . import views

urlpatterns = [
    # Authentication URLs
    path('login/', views.login_page, name="login"),
    path('register/', views.register_page, name="register"),
    path('activate/<email_token>/', views.activate_email, name='activate_email'),
    path('logout/', views.logout_page, name='logout'),
    # Profile URL
    path('profile/', views.profile_page, name='profile'),

    # Cart URLs
    path('cart/', views.cart_page, name='cart'),
    path('add-to-cart/', views.add_to_cart, name='add_to_cart'),
    path('apply-coupon/', views.apply_coupon, name='apply_coupon'),
    path('remove-coupon/', views.remove_coupon, name='remove_coupon'),
    path('remove-cart-item/<str:item_id>/', views.remove_cart_item, name='remove_cart_item'),
    # AJAX Quantity Update
    path('update-cart-quantity/<str:item_id>/', views.update_cart_quantity, name='update_cart_quantity'),

    # ================= PAYMENT URLs =================

    path('create-checkout-session/', views.create_checkout_session, name='create_checkout_session'),
    path('payment-success/', views.payment_success, name='payment_success'),
    # Payment History
    path('payments/', views.payments_page, name='payments'),


    # ================= ADDRESS URLs =================
    path('address/', views.address_page, name='address'),
    path('addresses/', views.addresses_page, name='addresses'),
    path('addresses/edit/<uuid:address_uid>/', views.edit_address, name='edit_address'),
    path('addresses/delete/<uuid:address_uid>/', views.delete_address, name='delete_address'),




    # Download successful payment receipt as PDF
    path('download-receipt/<uuid:payment_uid>/', views.download_receipt, name='download_receipt'),
]
