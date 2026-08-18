"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.authtoken.views import obtain_auth_token
from dealers import views as dealer_views
from sales_officers import views_public as seller_views
from accounts.views_public import home
from .views import (
    about,
    admin_add_product,
    admin_locations,
    admin_notifications,
    admin_orders,
    admin_payments,
    admin_product_requests,
    admin_products,
    admin_profile,
    admin_reports,
    admin_revenue,
    admin_sales,
    admin_settings,
    admin_stock,
    admin_users,
    approve_product_request,
    contact,
    product_detail,
    products_catalog,
    reject_product_request,
)

urlpatterns = [
    # Custom admin pages must be registered before Django's built-in admin prefix.
    path('admin/products/', admin_products, name='admin_products'),
    path('admin/products/add/', admin_add_product, name='admin_add_product'),
    path('admin/orders/', admin_orders, name='admin_orders'),
    path('admin/users/', admin_users, name='admin_users'),
    path('admin/sales/', admin_sales, name='admin_sales'),
    path('admin/revenue/', admin_revenue, name='admin_revenue'),
    path('admin/locations/', admin_locations, name='admin_locations'),
    path('admin/payments/', admin_payments, name='admin_payments'),
    path('admin/reports/', admin_reports, name='admin_reports'),
    path('admin/settings/', admin_settings, name='admin_settings'),
    path('admin/notifications/', admin_notifications, name='admin_notifications'),
    path('admin/profile/', admin_profile, name='admin_profile'),
    path('admin/stock/', admin_stock, name='admin_stock'),
    path('admin/requests/', admin_product_requests, name='admin_product_requests'),
    path('admin/requests/<int:request_id>/approve/', approve_product_request, name='approve_product_request'),
    path('admin/requests/<int:request_id>/reject/', reject_product_request, name='reject_product_request'),

    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('dealers/', include('dealers.urls')),
    path('sellers/', include('sales_officers.urls')),
    path('orders/', include('orders.urls')),
    path('inventory/', include('inventory.urls')),
    path('api/', include('config.api_urls')),
    path('api-token-auth/', obtain_auth_token, name='api_token_auth'),

    # Convenience dashboard URLs
    path('dealer-dashboard/', dealer_views.dealer_dashboard, name='dealer_dashboard'),
    path('seller-dashboard/', seller_views.seller_dashboard, name='seller_dashboard'),

    # Public navigation pages
    path('', home, name='home'),
    path('products/<slug:slug>/', product_detail, name='product_detail'),
    path('products/', products_catalog, name='products_catalog'),
    path('about/', about, name='about'),
    path('contact/', contact, name='contact'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
