from decimal import Decimal

from django.test import TestCase

from products.models import Category, Product, ProductPackage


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

    def test_package_role_price_multiplies_by_carton_size(self):
        category = Category.objects.create(name='🛢️ তেল', code='oil', icon='🛢️', description='Oil')
        product = Product.objects.create(
            name='Soybean Oil',
            code='SOY-12',
            category=category,
            unit='L',
            dealer_price=Decimal('240.00'),
            seller_price=Decimal('280.00'),
            base_price=Decimal('250.00'),
            admin_stock=Decimal('100'),
        )
        package = ProductPackage.objects.create(
            product=product,
            size='12L',
            bottles_per_carton=12,
            carton_weight_kg=Decimal('12.00'),
            price_per_carton=Decimal('0.00'),
            cost_price_per_carton=Decimal('0.00'),
            min_cartons=1,
            is_active=True,
        )

        self.assertEqual(package.get_price_for_role('dealer'), Decimal('2880.00'))
        self.assertEqual(package.get_price_for_role('seller'), Decimal('3360.00'))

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
