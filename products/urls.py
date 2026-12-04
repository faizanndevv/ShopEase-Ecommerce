from django.urls import path
from . import views

urlpatterns = [
    path('<slug:slug>/', views.get_products, name='get_product'),
]