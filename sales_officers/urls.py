# sales_officers/urls.py
from django.urls import path
from . import views_public

app_name = 'sellers'

urlpatterns = [
    # ========== Public URLs (সবার জন্য) ==========
    path('', views_public.home, name='home'),  # Homepage
    path('signup/', views_public.seller_signup, name='signup'),
    path('signup-submitted/', views_public.signup_submitted, name='signup_submitted'),

    # ========== Dashboard URLs (শুধু Seller এর জন্য) ==========
    path('dashboard/', views_public.seller_dashboard, name='dashboard'),
    path('orders/', views_public.seller_dashboard, name='orders'),
    path('create-shop/', views_public.create_shop, name='create_shop'),
    path('profile/', views_public.seller_profile, name='profile'),
    path('profile/edit/', views_public.seller_profile_edit, name='edit_profile'),
    path('products/', views_public.product_list, name='product_list'),
    path('products/<int:product_id>/order/', views_public.product_order, name='product_order'),
    path('products/<int:product_id>/request/', views_public.product_request, name='product_request'),
    path('shops/<int:shop_id>/orders/', views_public.shop_orders, name='shop_orders'),
    path('dealer-stock/', views_public.dealer_stock, name='dealer_stock'),
    # Dealer requests (for sellers)
    path('dealer-requests/', views_public.dealer_requests, name='dealer_requests'),
    path('requests/<int:pr_id>/fulfill/', views_public.fulfill_request, name='fulfill_request'),
]
