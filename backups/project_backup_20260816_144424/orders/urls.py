from django.urls import path
from . import views_public

app_name = 'orders'

urlpatterns = [
    path('invoices/', views_public.invoice_dealer_list, name='invoice_dealers'),
    path('invoices/list/', views_public.invoice_list, name='invoice_list'),
    path('invoices/seller/', views_public.invoice_list_seller, name='invoice_list_seller'),
    path('invoices/<int:pk>/', views_public.invoice_detail, name='invoice_detail'),
    path('invoices/<int:pk>/pdf/', views_public.invoice_pdf, name='invoice_pdf'),
]
