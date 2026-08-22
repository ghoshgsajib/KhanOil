from decimal import Decimal

from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from dealers.models import Dealer
from products.models import Product, ProductPackage
import uuid


class DealerStock(models.Model):
    """ডিলারের স্টক (ডিলারের কাছে কত প্রোডাক্ট আছে)"""
    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, related_name='dealer_stocks')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='dealer_stocks')
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Current stock quantity")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['dealer', 'product']
        unique_together = ['dealer', 'product']

    def __str__(self):
        return f"{self.dealer.name} - {self.product.name}: {self.quantity} {self.product.unit}"


class DealerStockRequest(models.Model):
    """ডিলারের স্টক রিকোয়েস্ট (ডিলার অ্যাডমিনের কাছে স্টক চাইলো)"""
    REQUEST_STATUS = [
        ('pending', 'Pending - অ্যাডমিন দেখেনি'),
        ('approved', 'Approved - অ্যাডমিন অনুমোদন করেছে'),
        ('rejected', 'Rejected - অ্যাডমিন অস্বীকার করেছে'),
    ]

    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, related_name='stock_requests')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, help_text="How much they want (in product unit)")
    status = models.CharField(max_length=20, choices=REQUEST_STATUS, default='pending')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_stock_requests')
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.dealer.name} request {self.quantity} {self.product.unit} of {self.product.name} ({self.get_status_display()})"


class SellerOrder(models.Model):
    """সেলারের অর্ডার (সেলার ডিলারের কাছে অর্ডার করেছে)"""
    ORDER_STATUS = [
        ('pending', 'Pending - ডিলার দেখেনি'),
        ('approved', 'Approved - ডিলার অনুমোদন করেছে'),
        ('rejected', 'Rejected - ডিলার অস্বীকার করেছে'),
        ('delivered', 'Delivered - প্রোডাক্ট দেওয়া হয়েছে'),
    ]

    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, related_name='seller_orders')
    seller = models.ForeignKey('sales_officers.SalesOfficer', on_delete=models.CASCADE, related_name='seller_orders')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, help_text="How much they ordered (in product unit)")
    status = models.CharField(max_length=20, choices=ORDER_STATUS, default='pending')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_seller_orders')
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.seller.name} order {self.quantity} {self.product.unit} of {self.product.name} from {self.dealer.name} ({self.get_status_display()})"


class Invoice(models.Model):
    """
    Professional Invoice Model
    - For Dealers: When admin approves stock requests
    - For Sellers: When dealer approves seller orders
    """
    INVOICE_TYPE = [
        ('dealer_stock', 'Dealer Stock Purchase'),
        ('seller_order', 'Seller Order'),
    ]
    
    PAYMENT_STATUS = [
        ('unpaid', 'Unpaid'),
        ('partial', 'Partially Paid'),
        ('paid', 'Paid'),
    ]

    PAYMENT_METHOD_CHOICES = [
        ('cash', 'Cash'),
        ('bkash', 'bKash'),
        ('nagad', 'Nagad'),
        ('rocket', 'Rocket'),
        ('bank', 'Bank Transfer'),
    ]

    # Invoice Identifiers
    invoice_number = models.CharField(max_length=50, unique=True, help_text="Format: INV-YYYY-MM-XXXX")
    invoice_type = models.CharField(max_length=20, choices=INVOICE_TYPE)
    
    # Relations
    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, related_name='inventory_invoices')
    seller = models.ForeignKey('sales_officers.SalesOfficer', on_delete=models.SET_NULL, null=True, blank=True, related_name='inventory_invoices_for_seller')
    issuer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, help_text="Who issued this invoice")
    
    # Links to source transactions
    dealer_stock_request = models.OneToOneField(DealerStockRequest, on_delete=models.SET_NULL, null=True, blank=True)
    product_package = models.ForeignKey(ProductPackage, on_delete=models.PROTECT, null=True, blank=True, related_name='invoices')
    seller_order = models.OneToOneField(SellerOrder, on_delete=models.SET_NULL, null=True, blank=True)
    source_order = models.OneToOneField('orders.Order', on_delete=models.SET_NULL, null=True, blank=True, related_name='inventory_invoice')
    
    # Invoice Details
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, help_text="Price per unit")
    
    # Calculation Fields
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, help_text="Quantity × Unit Price")
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=5, help_text="Tax percentage (e.g., 5 for 5%)")
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, help_text="Grand Total")
    
    # Payment Tracking
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default='unpaid')
    amount_paid = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, blank=True, default='')
    payment_reference = models.CharField(max_length=120, blank=True, default='')
    payment_notes = models.TextField(blank=True, default='')

    # Dates
    issue_date = models.DateField(auto_now_add=True)
    due_date = models.DateField(null=True, blank=True)
    
    # Metadata
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-issue_date']
        indexes = [
            models.Index(fields=['invoice_number']),
            models.Index(fields=['dealer', 'issue_date']),
            models.Index(fields=['invoice_type', 'payment_status']),
        ]

    def __str__(self):
        return f"{self.invoice_number} - {self.dealer.name}"

    def save(self, *args, **kwargs):
        """Auto-calculate totals"""
        if not self.subtotal:
            self.subtotal = self.quantity * self.unit_price
        
        if not self.tax_amount:
            self.tax_amount = (self.subtotal - self.discount) * (self.tax_rate / 100)
        
        if not self.total_amount:
            self.total_amount = self.subtotal - self.discount + self.tax_amount
        
        super().save(*args, **kwargs)

    @property
    def balance_due(self):
        """Amount still owed"""
        return max(self.total_amount - self.amount_paid, 0)

    @property
    def display_package(self):
        if self.product_package_id:
            return self.product_package
        return self.product.packages.filter(is_active=True).first()

    @property
    def individual_price(self):
        package = self.display_package
        if package and package.bottles_per_carton:
            return self.unit_price / package.bottles_per_carton
        return self.unit_price

    def update_payment_status(self):
        """Keep payment submissions in the admin review queue until approval.

        A dealer payment should first be visible to the admin, then the admin approves
        it and marks the invoice as fully paid. We therefore keep a full submission in
        'partial' state until approval is completed.
        """
        if self.amount_paid <= 0:
            self.payment_status = 'unpaid'
        else:
            self.payment_status = 'partial'
        return self.payment_status

    def add_payment(self, amount, method='', reference='', notes=''):
        amount = Decimal(str(amount or 0))
        if amount <= 0:
            raise ValueError('Payment amount must be greater than zero.')
        self.amount_paid += amount
        if method:
            self.payment_method = method
        if reference:
            self.payment_reference = reference
        if notes:
            self.payment_notes = notes
        self.payment_status = self.update_payment_status()
        self.save(update_fields=['amount_paid', 'payment_method', 'payment_reference', 'payment_notes', 'payment_status', 'updated_at'])
        return self

    @property
    def is_overdue(self):
        """Check if invoice is overdue"""
        if self.due_date and self.payment_status != 'paid':
            return self.due_date < timezone.now().date()
        return False
