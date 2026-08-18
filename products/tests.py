from decimal import Decimal

from django.test import TestCase

from products.models import Category, Product


class ProductCategoryLogicTests(TestCase):
    def test_chal_dal_oil_config_mapping(self):
        self.assertEqual(Category.get_category_config('chal')['unit'], 'KG')
        self.assertEqual(Category.get_category_config('dal')['unit'], 'KG')
        self.assertEqual(Category.get_category_config('oil')['unit'], 'L')

    def test_role_price_visibility(self):
        category = Category.objects.create(name='🍚 চাল', code='chal', icon='🍚', description='Rice')
        product = Product.objects.create(
            name='Miniket Rice',
            code='MINIKET-01',
            category=category,
            unit='KG',
            dealer_price=Decimal('450.00'),
            seller_price=Decimal('520.00'),
            base_price=Decimal('500.00'),
            admin_stock=Decimal('1000'),
        )

        self.assertEqual(product.get_price_for_role('dealer'), Decimal('450.00'))
        self.assertEqual(product.get_price_for_role('seller'), Decimal('520.00'))

    def test_product_validation_rules(self):
        category = Category.objects.create(name='🫘 ডাল', code='dal', icon='🫘', description='Pulses')
        product = Product(
            name='Masur Dal',
            code='MASUR-01',
            category=category,
            unit='KG',
            dealer_price=Decimal('100'),
            seller_price=Decimal('100'),
            base_price=Decimal('0'),
        )

        errors = product.validate_pricing()
        self.assertIn('seller_price', errors)
        self.assertEqual(errors['seller_price'], 'Seller price must be greater than dealer price.')
