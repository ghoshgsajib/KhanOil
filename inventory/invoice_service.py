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

    @staticmethod
    def _resolve_package_and_quantity(obj):
        package = getattr(obj, 'product_package', None)
        if package is None:
            package = getattr(obj, 'package', None)

        product = getattr(obj, 'product', None)
        if package is None and hasattr(obj, 'items'):
            try:
                first_item = obj.items.select_related('product_package', 'product_package__product').first()
            except Exception:
                first_item = None
            if first_item is not None:
                package = getattr(first_item, 'product_package', None)
                product = getattr(package, 'product', None)

        if package is None and product is not None:
            packages = getattr(product, 'packages', None)
            if packages is not None:
                try:
                    package = packages.filter(is_active=True).first()
                except Exception:
                    package = None

        quantity = getattr(obj, 'requested_cartons', None)
        if quantity is None:
            quantity = getattr(obj, 'quantity', None)
        if quantity is None:
            quantity = getattr(obj, 'carton_quantity', None)
        if quantity is None and hasattr(obj, 'items'):
            try:
                first_item = obj.items.first()
            except Exception:
                first_item = None
            if first_item is not None:
                quantity = getattr(first_item, 'carton_quantity', None)

        return package, quantity

    @classmethod
    def create_dealer_invoice(cls, request_obj, created_by=None, product_package=None):
        resolved_package, quantity_raw = cls._resolve_package_and_quantity(request_obj)
        product_package = product_package or resolved_package
        dealer = getattr(request_obj, 'dealer', None)
        if product_package is None or dealer is None:
            raise ValueError('A valid dealer stock request is required to generate an invoice.')

        product = getattr(product_package, 'product', None) or getattr(request_obj, 'product', None)
        quantity = Decimal(str(quantity_raw or 0))
        unit_price = cls._money(getattr(product_package, 'get_price_for_role', lambda role: getattr(product_package, 'price_per_carton', 0))('dealer'))
        total = cls._money(quantity * unit_price)

        dealer_stock_request = request_obj if request_obj.__class__.__name__ == 'DealerStockRequest' else None

        invoice = Invoice.objects.create(
            invoice_number=cls._next_invoice_number('SIN'),
            invoice_type='dealer_stock',
            dealer=dealer,
            seller=None,
            issuer=created_by,
            dealer_stock_request=dealer_stock_request,
            product_package=product_package,
            product=product,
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
        product_package, quantity_raw = cls._resolve_package_and_quantity(seller_order)
        dealer = getattr(seller_order, 'dealer', None)
        seller = getattr(seller_order, 'seller', None)
        if seller is None:
            seller = getattr(seller_order, 'sales_officer', None)

        if dealer is None or seller is None:
            raise ValueError('A valid seller order is required to generate an invoice.')

        product = getattr(product_package, 'product', None) or getattr(seller_order, 'product', None)
        quantity = Decimal(str(quantity_raw or 0))
        unit_price = cls._money(getattr(product_package, 'get_price_for_role', lambda role: getattr(seller_order, 'unit_price', 0) or 0)('seller'))
        if not product_package and getattr(seller_order, 'unit_price', None):
            unit_price = cls._money(getattr(seller_order, 'unit_price'))
        total = cls._money(quantity * unit_price)

        seller_order_ref = seller_order if seller_order.__class__.__name__ == 'SellerOrder' else None

        invoice = Invoice.objects.create(
            invoice_number=cls._next_invoice_number('SOUT'),
            invoice_type='seller_order',
            dealer=dealer,
            seller=seller,
            issuer=created_by,
            seller_order=seller_order_ref,
            product=product,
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
