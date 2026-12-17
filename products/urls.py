from django.urls import path
from . import views

urlpatterns = [
    path('<slug:slug>/review/', views.submit_product_review, name='submit_product_review'),
    path('<slug:slug>/', views.get_products, name='get_product'),
]