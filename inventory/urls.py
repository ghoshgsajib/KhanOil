from django.urls import path

from . import views

app_name = 'inventory'

urlpatterns = [
    path('invoices/', views.invoice_list, name='invoice_list'),
    path('invoices/<int:invoice_id>/', views.invoice_detail, name='invoice_detail'),
    path('invoices/<int:invoice_id>/pay/', views.submit_payment, name='submit_payment'),
    path('invoices/<int:invoice_id>/approve-payment/', views.approve_payment, name='approve_payment'),
    path('invoices/<int:invoice_id>/pdf/', views.invoice_pdf, name='invoice_pdf'),
]
