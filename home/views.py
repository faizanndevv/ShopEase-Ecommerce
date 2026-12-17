from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.template.loader import render_to_string
from django.db.models import Q, Prefetch, Min, Max, Avg, Count
from decimal import Decimal, InvalidOperation

from products.models import (
    Product,
    Category,
    ProductImage,
    ColorVariant,
    SizeVariant,
)


# ================= HOME PAGE =================

def index(request):

    search_query = request.GET.get('search', '').strip()

    # Fetch products and their related data efficiently.
    # Product images are stored in home_images to avoid
    # additional database queries inside the template.

    products = (
        Product.objects
        .annotate(average_rating=Avg('reviews__rating'), review_count=Count('reviews', distinct=True))
        .prefetch_related(Prefetch('product_images', to_attr='home_images'), 'color_variant', 'size_variant')
        .order_by('display_order'))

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
).annotate(
    average_rating=Avg('reviews__rating'),
    review_count=Count('reviews', distinct=True)
).prefetch_related(
    'product_images',
    'color_variant',
    'size_variant'
)

    # Calculate minimum and maximum product prices.
    price_range = products.aggregate(
        min_price=Min('price'),
        max_price=Max('price')
    )

    # Get the category's actual price limits.
    category_min_price = price_range['min_price'] or 0
    category_max_price = price_range['max_price'] or 0

    context = {
        'category': category,
        'products': products,
        'categories': Category.objects.all(),
        'current_category_slug': category.slug,

        # Category-specific price limits.
        'category_min_price': category_min_price,
        'category_max_price': category_max_price,
    }

    return render(
        request,
        'product/selected_category_products.html',
        context
    )






def filter_category_products(request, slug):
    import time

    start_time = time.perf_counter()

    category = get_object_or_404(Category, slug=slug)

    try:
        min_price = Decimal(request.GET.get('min_price', '0'))
        max_price = Decimal(request.GET.get('max_price', '0'))

    except (InvalidOperation, TypeError, ValueError):
        return JsonResponse(
            {'error': 'Invalid price range.'},
            status=400
        )

    if min_price < 0 or max_price < min_price:
        return JsonResponse(
            {'error': 'Invalid price range.'},
            status=400
        )

    # Fetch only the product fields required by the partial.
    products = Product.objects.filter(
    category=category,
    price__gte=min_price,
    price__lte=max_price
).annotate(
    average_rating=Avg('reviews__rating'),
    review_count=Count('reviews', distinct=True)
).only(
    'uid',
    'product_name',
    'slug',
    'price',
).prefetch_related(

    Prefetch(
        'product_images',
        queryset=ProductImage.objects.only(
            'uid',
            'product_id',
            'image',
        ),
        to_attr='filter_images'
    ),

    Prefetch(
        'color_variant',
        queryset=ColorVariant.objects.only('uid'),
        to_attr='filter_colors'
    ),

    Prefetch(
        'size_variant',
        queryset=SizeVariant.objects.only('uid'),
        to_attr='filter_sizes'
    )
)

    # Measure database fetching and prefetching separately.
    query_start = time.perf_counter()

    product_list = list(products)

    query_time = (time.perf_counter() - query_start) * 1000

    product_count = len(product_list)

    # Measure HTML rendering separately.
    render_start = time.perf_counter()

    html = render_to_string(
        'product/partials/category_product_results.html',
        {
            'category': category,
            'products': product_list,
        },
        request=request
    )

    render_time = (time.perf_counter() - render_start) * 1000

    total_time = (time.perf_counter() - start_time) * 1000

    print(f"AJAX FILTER QUERY TIME: {query_time:.2f} ms")
    print(f"AJAX FILTER RENDER TIME: {render_time:.2f} ms")
    print(f"AJAX FILTER TOTAL VIEW TIME: {total_time:.2f} ms")

    return JsonResponse({
        'html': html,
        'count': product_count,
    })
