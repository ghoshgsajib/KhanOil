# dealers/urls.py
from django.urls import path
from . import views
from . import views_public

app_name = 'dealers'

urlpatterns = [
    path('', views.dealer_dashboard, name='index'),
    path('signup/', views_public.dealer_signup, name='signup'),
    path('request-dealership/', views_public.request_dealership, name='request_dealership'),
    path('request-submitted/', views_public.request_submitted, name='request_submitted'),
    path('dashboard/', views.dealer_dashboard, name='dashboard'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('products/', views.dealer_products, name='product_list'),
    path('products/<int:package_id>/', views.dealer_product_detail, name='product_detail'),
    path('products/<int:package_id>/order/', views.create_order_from_seller, name='product_order_from_dealer'),
    path('products/<int:package_id>/request/', views.product_request_from_dealer, name='product_request'),
    path('products/<int:package_id>/receive-from-seller/', views.receive_from_seller, name='receive_from_seller'),
    path('quick-stats/', views.quick_stats, name='quick_stats'),
    path('profile/', views_public.profile, name='profile'),
    path('profile/edit/', views_public.edit_profile, name='edit_profile'),
    path('view/<int:dealer_id>/', views_public.dealer_public_profile, name='public_profile'),
    path('sales-officers/', views.dealer_sales_officers, name='sales_officers'),
    path('seller/<int:seller_id>/orders/', views.seller_orders, name='seller_orders'),
    path('seller/<int:seller_id>/', views.seller_detail, name='seller_detail'),
    path('orders/', views.dealer_orders, name='orders'),
    path('stock/', views_public.stock_list, name='stock_list'),
    path('confirm-order/<int:order_id>/', views.confirm_order, name='confirm_order'),
    path('reject-order/<int:order_id>/', views.reject_order, name='reject_order'),
    # Seller regional approvals
    path('pending-region/', views_public.pending_requests_for_region, name='pending_requests'),
    path('approve-by-seller/<int:dealer_id>/', views_public.seller_approve_dealer, name='approve_by_seller'),
    # Dealer-side pending seller approvals
    path('pending-sellers/', views.dealer_dashboard, name='pending_sellers'),  # reusing dashboard view which now supplies pending_sellers
    path('approve-seller/<int:sales_officer_id>/', views.approve_seller, name='approve_seller'),
    path('reject-seller/<int:sales_officer_id>/', views.reject_seller, name='reject_seller'),
    # Invoice / printable
    path('invoice/<int:order_id>/', views.invoice_detail, name='invoice_detail'),
]