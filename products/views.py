from django.shortcuts import render, get_object_or_404
from .models import Product


def get_products(request, slug):

    product = get_object_or_404(Product, slug=slug)

    context = {
        'product': product,
    }

    selected_size = request.GET.get('size')
    selected_color = request.GET.get('color')

    price = product.price

    if selected_size:
        size = product.size_variant.filter(size_name=selected_size).first()

        if size:
            price += size.price
            context['selected_size'] = selected_size

    if selected_color:
        color = product.color_variant.filter(color_name=selected_color).first()

        if color:
            price += color.price
            context['selected_color'] = selected_color

    if selected_size or selected_color:
        context['updated_price'] = price

    return render(request, 'product/product.html', context)