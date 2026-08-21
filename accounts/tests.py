from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class RoleAccessTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username='admin_user', email='admin@example.com', password='pass123')
        self.admin.profile.role = 'admin'
        self.admin.profile.save()

        self.dealer = User.objects.create_user(username='dealer_user', email='dealer@example.com', password='pass123')
        self.dealer.profile.role = 'dealer'
        self.dealer.profile.save()
        from dealers.models import Dealer
        self.dealer_model = Dealer.objects.create(
            user=self.dealer,
            name='Test Dealer',
            owner_name='Owner',
            phone='123456',
            email='dealer@example.com',
            address='Address',
            trade_license='TL-001',
            vat_reg='VAT-001',
            status='approved',
        )

        self.seller = User.objects.create_user(username='seller_user', email='seller@example.com', password='pass123')
        self.seller.profile.role = 'seller'
        self.seller.profile.save()
        from sales_officers.models import SalesOfficer
        self.sales_officer = SalesOfficer.objects.create(
            user=self.seller,
            dealer=self.dealer_model,
            name='Test Seller',
            employee_id='SO-001',
            phone='654321',
            email='seller@example.com',
            address='Address',
            is_active=True,
        )

    def test_seller_cannot_access_dealer_dashboard(self):
        self.client.login(username='seller_user', password='pass123')
        response = self.client.get(reverse('dealer_dashboard'))
        self.assertEqual(response.status_code, 403)

    def test_dealer_cannot_access_seller_dashboard(self):
        self.client.login(username='dealer_user', password='pass123')
        response = self.client.get(reverse('seller_dashboard'))
        self.assertEqual(response.status_code, 403)

    def test_admin_can_access_admin_dashboard(self):
        self.client.login(username='admin_user', password='pass123')
        response = self.client.get(reverse('dealers:admin_dashboard'))
        self.assertEqual(response.status_code, 200)

    def test_login_redirects_to_original_protected_page(self):
        response = self.client.post(
            reverse('accounts:login') + '?next=/inventory/invoices/',
            {'email': 'dealer@example.com', 'password': 'pass123'},
            follow=False,
        )
        self.assertRedirects(response, '/inventory/invoices/')

    def test_dealer_root_route_and_stock_route_are_available(self):
        self.client.login(username='dealer_user', password='pass123')
        response = self.client.get('/dealers/')
        self.assertEqual(response.status_code, 200)
        stock_response = self.client.get('/dealers/stock/')
        self.assertEqual(stock_response.status_code, 200)

    def test_dealer_nav_shows_dealer_links(self):
        self.client.login(username='dealer_user', password='pass123')
        response = self.client.get(reverse('dealer_dashboard'))
        self.assertContains(response, 'Dashboard')
        self.assertContains(response, 'Products')
        self.assertContains(response, 'Orders')
        self.assertContains(response, 'Stock')

    def test_seller_nav_shows_seller_links(self):
        self.client.login(username='seller_user', password='pass123')
        response = self.client.get(reverse('seller_dashboard'))
        self.assertContains(response, 'Dashboard')
        self.assertContains(response, 'Products')
        self.assertContains(response, 'Orders')
        self.assertContains(response, 'Create Shop')
        self.assertContains(response, 'Dealer')

    def test_public_nav_shows_public_links(self):
        response = self.client.get(reverse('home'))
        self.assertContains(response, 'Home')
        self.assertContains(response, 'Products')
        self.assertContains(response, 'About')
        self.assertContains(response, 'Contact')
        self.assertContains(response, 'Log in')
        self.assertContains(response, 'Sign up')

    def test_admin_nav_shows_admin_links(self):
        self.client.login(username='admin_user', password='pass123')
        response = self.client.get(reverse('dealers:admin_dashboard'))
        self.assertContains(response, 'Dashboard')
        self.assertContains(response, 'Products')
        self.assertContains(response, 'Orders')
        self.assertContains(response, 'Users')

    # Stock Management Navigation Tests
    def test_admin_can_access_stock_dashboard(self):
        """Admin can access /admin/stock/"""
        self.client.login(username='admin_user', password='pass123')
        response = self.client.get(reverse('admin_stock'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Stock Management')

    def test_dealer_cannot_access_admin_stock(self):
        """Dealer cannot access /admin/stock/"""
        self.client.login(username='dealer_user', password='pass123')
        response = self.client.get(reverse('admin_stock'))
        self.assertEqual(response.status_code, 403)

    def test_seller_cannot_access_admin_stock(self):
        """Seller cannot access /admin/stock/"""
        self.client.login(username='seller_user', password='pass123')
        response = self.client.get(reverse('admin_stock'))
        self.assertEqual(response.status_code, 403)

    def test_dealer_can_access_own_stock(self):
        """Dealer can access /dealers/stock/"""
        self.client.login(username='dealer_user', password='pass123')
        response = self.client.get(reverse('dealers:stock_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'dealer')

    def test_seller_cannot_access_dealer_stock_page(self):
        """Seller cannot access /dealers/stock/"""
        self.client.login(username='seller_user', password='pass123')
        response = self.client.get(reverse('dealers:stock_list'))
        self.assertEqual(response.status_code, 403)  # Forbidden (seller not allowed)

    def test_seller_can_access_dealer_stock_view(self):
        """Seller can access /sellers/dealer-stock/"""
        self.client.login(username='seller_user', password='pass123')
        response = self.client.get(reverse('sellers:dealer_stock'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'dealer')

    def test_dealer_cannot_access_seller_dealer_stock(self):
        """Dealer cannot access /sellers/dealer-stock/"""
        self.client.login(username='dealer_user', password='pass123')
        response = self.client.get(reverse('sellers:dealer_stock'))
        self.assertEqual(response.status_code, 403)

    def test_admin_cannot_access_seller_dealer_stock(self):
        """Admin cannot access /sellers/dealer-stock/"""
        self.client.login(username='admin_user', password='pass123')
        response = self.client.get(reverse('sellers:dealer_stock'))
        self.assertEqual(response.status_code, 403)

    def test_admin_stock_page_is_accessible(self):
        self.client.login(username='admin_user', password='pass123')
        response = self.client.get(reverse('admin_stock'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Stock Management')

    def test_seller_stock_page_is_accessible(self):
        self.client.login(username='seller_user', password='pass123')
        response = self.client.get(reverse('sellers:dealer_stock'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Dealer Stock')

    def test_admin_approving_product_request_creates_invoice(self):
        from products.models import Category, Product, ProductPackage
        from dealers.models import ProductRequest
        from inventory.models import Invoice

        category = Category.objects.create(name='Rice', code='chal')
        product = Product.objects.create(
            name='Miniket Rice',
            code='rice-001',
            category=category,
            base_price=250,
            dealer_price=450,
            seller_price=520,
            unit='KG',
        )
        package = ProductPackage.objects.create(
            product=product,
            size='25KG',
            bottles_per_carton=1,
            carton_weight_kg=25,
            price_per_carton=450,
            cost_price_per_carton=350,
            min_cartons=1,
            is_active=True,
        )

        pr = ProductRequest.objects.create(
            dealer=self.dealer_model,
            product_package=package,
            requested_cartons=10,
            status='pending',
        )

        self.client.login(username='admin_user', password='pass123')
        response = self.client.post(reverse('approve_product_request', args=[pr.id]))

        self.assertEqual(response.status_code, 302)
        invoice = Invoice.objects.filter(dealer=self.dealer_model, invoice_type='dealer_stock').first()
        self.assertIsNotNone(invoice)
        self.assertEqual(invoice.invoice_type, 'dealer_stock')
        self.assertEqual(invoice.total_amount, 4500)
        self.assertEqual(invoice.payment_status, 'unpaid')
