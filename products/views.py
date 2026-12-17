from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.db.models import Avg
from django.views.decorators.http import require_POST

from .models import Product, ProductReview
from django.db.models import Avg



def get_products(request, slug):

    product = get_object_or_404(Product, slug=slug)

    context = {
    'product': product,

    # Customer reviews
    'reviews': product.reviews.select_related('user').all(),

    # Average rating and total reviews
    'average_rating': product.reviews.aggregate(
        average=Avg('rating')
    )['average'] or 0,

    'review_count': product.reviews.count(),

    # Logged-in customer's existing review
    'user_review': (
        product.reviews.filter(user=request.user).first()
        if request.user.is_authenticated
        else None
    ),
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


@require_POST
def submit_product_review(request, slug):

    # Customer must be logged in
    if not request.user.is_authenticated:
        return JsonResponse({
            'success': False,
            'message': 'Please log in to submit a review.'
        }, status=401)

    product = get_object_or_404(Product, slug=slug)

    # Get rating and review from AJAX POST
    rating = request.POST.get('rating')
    review_text = request.POST.get('review', '').strip()

    # Validate rating
    try:
        rating = int(rating)
    except (TypeError, ValueError):
        return JsonResponse({
            'success': False,
            'message': 'Please select a valid rating.'
        }, status=400)

    if rating < 1 or rating > 5:
        return JsonResponse({
            'success': False,
            'message': 'Rating must be between 1 and 5.'
        }, status=400)

    if not review_text:
        return JsonResponse({
            'success': False,
            'message': 'Please write your review.'
        }, status=400)

    # Create a new review or update the customer's existing review
    product_review, created = ProductReview.objects.update_or_create(
        product=product,
        user=request.user,
        defaults={
            'rating': rating,
            'review': review_text
        }
    )

    # Calculate updated average rating and review count
    review_stats = ProductReview.objects.filter(
        product=product
    ).aggregate(
        average=Avg('rating')
    )

    review_count = ProductReview.objects.filter(
        product=product
    ).count()

    average_rating = round(review_stats['average'] or 0, 1)

    return JsonResponse({
        'success': True,
        'message': 'Review submitted successfully!' if created else 'Review updated successfully!',
        'created': created,
        'rating': product_review.rating,
        'review': product_review.review,
        'average_rating': average_rating,
        'review_count': review_count,
        'username': request.user.username,
        'date': product_review.created_at.strftime('%b %d, %Y'),
        'review_uid': str(product_review.uid)
    })
