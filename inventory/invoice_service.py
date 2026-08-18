from datetime import timedelta
from decimal import Decimal

from django.utils import timezone

from .models import Invoice


class InvoiceGenerator:
    @staticmethod
    def _money(value):
        return Decimal(str(value or 0)).quantize(Decimal('0.01'))

    @staticmethod
    def _next_invoice_number(prefix='INV'):
        today = timezone.now().strftime('%Y%m%d')
        count = Invoice.objects.filter(invoice_number__startswith=f'{prefix}{today}').count() + 1
        return f'{prefix}{today}{count:04d}'

    @classmethod
    def create_dealer_invoice(cls, request_obj, created_by=None):
        product_package = getattr(request_obj, 'product_package', None)
        dealer = getattr(request_obj, 'dealer', None)
        if product_package is None or dealer is None:
            raise ValueError('A valid dealer stock request is required to generate an invoice.')

        quantity = Decimal(str(getattr(request_obj, 'requested_cartons', 0) or 0))
        unit_price = cls._money(getattr(product_package, 'get_price_for_role', lambda role: product_package.price_per_carton)('dealer'))
        total = cls._money(quantity * unit_price)

        invoice = Invoice.objects.create(
            invoice_number=cls._next_invoice_number(),
            invoice_type='dealer_stock',
            dealer=dealer,
            seller=None,
            issuer=created_by,
            dealer_stock_request=getattr(request_obj, 'id', None) and request_obj if hasattr(request_obj, 'status') else None,
            product=product_package.product,
            quantity=quantity,
            unit_price=unit_price,
            subtotal=total,
            discount=Decimal('0.00'),
            tax_rate=Decimal('0.00'),
            tax_amount=Decimal('0.00'),
            total_amount=total,
            payment_status='unpaid',
            amount_paid=Decimal('0.00'),
            issue_date=timezone.now().date(),
            due_date=timezone.now().date() + timedelta(days=30),
            notes=f'Stock IN invoice generated for approved request #{getattr(request_obj, "id", "")}',
        )
        return invoice

    @classmethod
    def create_seller_invoice(cls, seller_order, created_by=None):
        product_package = getattr(seller_order, 'product_package', None)
        dealer = getattr(seller_order, 'dealer', None)
        seller = getattr(seller_order, 'seller', None)

        if dealer is None or seller is None:
            raise ValueError('A valid seller order is required to generate an invoice.')

        quantity = Decimal(str(getattr(seller_order, 'quantity', 0) or 0))
        unit_price = cls._money(getattr(seller_order, 'unit_price', 0) or 0)
        total = cls._money(quantity * unit_price)

        invoice = Invoice.objects.create(
            invoice_number=cls._next_invoice_number(),
            invoice_type='seller_order',
            dealer=dealer,
            seller=seller,
            issuer=created_by,
            seller_order=seller_order,
            product=getattr(seller_order, 'product', None),
            quantity=quantity,
            unit_price=unit_price,
            subtotal=total,
            discount=Decimal('0.00'),
            tax_rate=Decimal('0.00'),
            tax_amount=Decimal('0.00'),
            total_amount=total,
            payment_status='unpaid',
            amount_paid=Decimal('0.00'),
            issue_date=timezone.now().date(),
            due_date=timezone.now().date() + timedelta(days=30),
            notes=f'Seller order invoice generated for order #{getattr(seller_order, "id", "")}',
        )
        return invoice
