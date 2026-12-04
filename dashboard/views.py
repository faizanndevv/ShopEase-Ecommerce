
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render
from django.contrib.auth import get_user_model

from products.models import Product, Category
from accounts.models import Cart, Address, Payment

@staff_member_required(login_url='/accounts/login/')
def dashboard_home(request):

    User = get_user_model()

    total_products = Product.objects.count()
    total_categories = Category.objects.count()

    total_customers = User.objects.filter(
        is_staff=False,
        is_superuser=False
    ).count()

    active_carts = Cart.objects.filter(
        is_paid=False
    ).count()

    context = {
        'total_products': total_products,
        'total_categories': total_categories,
        'total_customers': total_customers,
        'active_carts': active_carts,
    }

    return render(request, 'dashboard/dashboard.html', context)


@staff_member_required(login_url='/accounts/login/')
def products_page(request):

    products = Product.objects.select_related(
        'category'
    ).prefetch_related(
        'product_images'
    ).order_by('-created_at')

    context = {
        'products': products,
        'total_products': products.count(),
    }

    return render(request, 'dashboard/products.html', context)


@staff_member_required(login_url='/accounts/login/')
def categories_page(request):

    categories = Category.objects.all().order_by(
        'category_name'
    )

    context = {
        'categories': categories,
        'total_categories': categories.count(),
    }

    return render(request, 'dashboard/categories.html', context)


@staff_member_required(login_url='/accounts/login/')
def customers_page(request):

    User = get_user_model()

    customers = User.objects.filter(
        is_staff=False,
        is_superuser=False
    ).order_by('-date_joined')

    context = {
        'customers': customers,
        'total_customers': customers.count(),
    }

    return render(request, 'dashboard/customers.html', context)



@staff_member_required(login_url='/accounts/login/')
def orders_page(request):

    orders = Payment.objects.select_related(
        'user',
        'cart'
    ).prefetch_related(
        'cart__cart_items__product',
        'cart__cart_items__color_variant',
        'cart__cart_items__size_variant'
    ).order_by('-created_at')

    context = {
        'orders': orders,
        'total_orders': orders.count(),
        'successful_orders': orders.filter(status='succeeded').count(),
        'pending_orders': orders.filter(status='pending').count(),
        'failed_orders': orders.filter(status='failed').count(),
        'cancelled_orders': orders.filter(status='cancelled').count(),
    }

    return render(request, 'dashboard/orders.html', context)



@staff_member_required(login_url='/accounts/login/')
def payments_page(request):

    payments = Payment.objects.select_related(
        'user',
        'cart'
    ).order_by('-created_at')

    context = {
        'payments': payments,
        'total_payments': payments.count(),
        'successful_payments': payments.filter(
            status='succeeded'
        ).count(),
        'pending_payments': payments.filter(
            status='pending'
        ).count(),
        'failed_payments': payments.filter(
            status='failed'
        ).count(),
        'cancelled_payments': payments.filter(
            status='cancelled'
        ).count(),
    }

    return render(
        request,
        'dashboard/payments.html',
        context
    )



@staff_member_required(login_url='/accounts/login/')
def reports_page(request):
    return render(request, 'dashboard/reports.html')


@staff_member_required(login_url='/accounts/login/')
def settings_page(request):
    return render(request, 'dashboard/settings.html')



@staff_member_required(login_url='/accounts/login/')
def addresses_page(request):

    addresses = Address.objects.select_related(
        'user'
    ).order_by('-created_at')

    context = {
        'addresses': addresses,
        'total_addresses': addresses.count(),
    }

    return render(
        request,
        'dashboard/addresses.html',
        context
    )