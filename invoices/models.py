from django.db import models
from django.contrib.auth.models import User
from dealers.models import Dealer, ProductRequest
from orders.models import Order
from products.models import ProductPackage


class Invoice(models.Model):
    INVOICE_TYPE_CHOICES = [
        ('stock_in', 'Stock In'),
        ('stock_out', 'Stock Out'),
    ]
    
    PAYMENT_STATUS_CHOICES = [
        ('due', 'Due'),
        ('partial', 'Partial'),
        ('paid', 'Paid'),
    ]

    invoice_number = models.CharField(max_length=50, unique=True)
    invoice_type = models.CharField(max_length=20, choices=INVOICE_TYPE_CHOICES)
    issued_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='issued_invoices')
    received_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='received_invoices')
    dealer = models.ForeignKey(Dealer, on_delete=models.SET_NULL, null=True, related_name='invoice_records')
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    amount_paid = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='due')
    issued_date = models.DateTimeField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f'INV-{self.invoice_number}'
    
    @property
    def due_amount(self):
        return max(self.total_amount - self.amount_paid, 0)


class InvoiceItem(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='items')
    product_package = models.ForeignKey(ProductPackage, on_delete=models.CASCADE)
    quantity = models.IntegerField()
    price_per_unit = models.DecimalField(max_digits=10, decimal_places=2)
    total_price = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
