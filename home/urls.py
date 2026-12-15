from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),

    path(
        'category/<slug:slug>/filter/',
        views.filter_category_products,
        name='filter_category_products'
    ),

    path(
        'category/<slug:slug>/',
        views.category_products,
        name='category_products'
    ),
]