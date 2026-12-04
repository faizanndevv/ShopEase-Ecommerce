
from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard_home, name='dashboard_home'),
    path('products/', views.products_page, name='dashboard_products'),
    path('categories/', views.categories_page, name='dashboard_categories'),
    path('customers/', views.customers_page, name='dashboard_customers'),
    path('orders/', views.orders_page, name='dashboard_orders'),
    path('payments/', views.payments_page, name='dashboard_payments'),
    path('reports/', views.reports_page, name='dashboard_reports'),
    path('settings/', views.settings_page, name='dashboard_settings'),
    path('addresses/', views.addresses_page, name='dashboard_addresses'),
]
