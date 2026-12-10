
from django.shortcuts import render, get_object_or_404
from django.db.models import Q, Prefetch

from products.models import Product, Category


# ================= HOME PAGE =================

def index(request):

    search_query = request.GET.get('search', '').strip()

    # Fetch products and their related data efficiently.
    # Product images are stored in home_images to avoid
    # additional database queries inside the template.

    products = Product.objects.prefetch_related(
    Prefetch('product_images', to_attr='home_images'),
    'color_variant',
    'size_variant').order_by('display_order')

    # Handle homepage search.
    if search_query:
        products = products.filter(
            Q(product_name__icontains=search_query) |
            Q(product_description__icontains=search_query) |
            Q(category__category_name__icontains=search_query)
        ).distinct()

    # Fetch categories.
    categories = Category.objects.all()

    context = {
        'products': products,
        'categories': categories,
        'search_query': search_query,
    }

    return render(request, 'home/index.html', context)


# ================= CATEGORY PRODUCTS PAGE =================

def category_products(request, slug):

    category = get_object_or_404(
        Category,
        slug=slug
    )

    products = Product.objects.filter(
        category=category
    ).prefetch_related(
        'product_images',
        'color_variant',
        'size_variant'
    )

    context = {
        'category': category,
        'products': products,
        'categories': Category.objects.all(),
        'current_category_slug': category.slug,
    }

    return render(
        request,
        'product/selected_category_products.html',
        context
    )
