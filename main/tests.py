from datetime import datetime
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import override
from rest_framework.test import APIClient

from .models import Cart, CartProduct, Category, Product, Sale, User
from .translation import translate_product


@override_settings(AUTO_TRANSLATE=False)
class ApiSmokeTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.category = Category.objects.create(name='Test kategoriya', is_active=True)
        self.product = Product.objects.create(
            category=self.category,
            name='Test mahsulot',
            description='API test mahsuloti',
            price='100000.00',
            count=10,
        )

    def test_public_catalog(self):
        response = self.client.get('/api/products/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 1)

        response = self.client.get(f'/api/products/{self.product.code}/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['name'], self.product.name)

        response = self.client.get('/api/categories/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 1)

    def test_product_sections(self):
        Category.objects.create(name="Bo'sh kategoriya", is_active=True)

        response = self.client.get('/api/product-sections/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 1)

        section = response.data['results'][0]
        self.assertEqual(section['category']['id'], self.category.id)
        self.assertEqual(len(section['products']), 1)
        self.assertEqual(section['products'][0]['code'], str(self.product.code))

    def test_product_sections_respects_limits(self):
        categories = [self.category]
        for index in range(3):
            category = Category.objects.create(
                name=f'Limit kategoriya {index}', is_active=True
            )
            Product.objects.create(
                category=category,
                name=f'Limit mahsulot {index}',
                description='Limit testi',
                price='50000.00',
                count=5,
            )
            categories.append(category)

        response = self.client.get('/api/product-sections/?sections=2&limit=1')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 2)
        self.assertEqual(len(response.data['results']), 2)
        for section in response.data['results']:
            self.assertLessEqual(len(section['products']), 1)

    def test_product_sections_invalid_params_fall_back(self):
        response = self.client.get('/api/product-sections/?sections=abc&limit=-5')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(len(response.data['results'][0]['products']), 1)

    @patch('main.telegram.send_phone_verification_code', return_value=True)
    def test_register_cart_and_checkout(self, mock_send):
        verification = self.client.post(
            '/api/auth/phone/request/',
            {'phone': '998901112233'},
            format='json',
        )
        self.assertEqual(verification.status_code, 201)
        verified = self.client.post(
            '/api/auth/phone/verify/',
            {
                'token': verification.data['token'],
                'code': verification.data['debug_code'],
            },
            format='json',
        )
        self.assertEqual(verified.status_code, 200)

        response = self.client.post(
            '/api/auth/register/',
            {
                'username': 'api_test_user',
                'password': 'secret123',
                'confirm_password': 'secret123',
                'phone': '998901112233',
                'verification_token': verified.data['verification_token'],
            },
            format='json',
        )
        self.assertEqual(response.status_code, 201)
        self.assertIn('token', response.data)
        token = response.data['token']

        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')

        response = self.client.post(
            '/api/cart/items/',
            {'product_code': str(self.product.code), 'count': 2},
            format='json',
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['total_quantity'], 2)

        item_code = response.data['items'][0]['code']
        response = self.client.patch(
            f'/api/cart/items/{item_code}/', {'count': 3}, format='json'
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['total_quantity'], 3)

        with patch('main.api_views.queue_order_notification') as send_mock:
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(
                    '/api/orders/checkout/',
                    {
                        'phone': '998901112233',
                        'address': 'Toshkent, test manzil',
                        'latitude': 41.311081,
                        'longitude': 69.240562,
                    },
                    format='json',
                )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['status'], 2)
        send_mock.assert_called_once()

        self.product.refresh_from_db()
        self.assertEqual(self.product.count, 7)
        self.assertEqual(Cart.objects.filter(user__username='api_test_user', status=2).count(), 1)

        response = self.client.get('/api/orders/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 1)


def fake_translation(text, target_language):
    return f'[{target_language}] {text}'


class AutoTranslationTests(TestCase):
    def test_category_is_translated_on_create(self):
        with patch(
            'main.translation.translate_text', side_effect=fake_translation
        ):
            category = Category.objects.create(name='Unitazlar', is_active=True)

        category.refresh_from_db()
        self.assertEqual(category.name_ru, '[ru] Unitazlar')
        self.assertEqual(category.name_en, '[en] Unitazlar')
        with override('ru'):
            self.assertEqual(category.display_name, '[ru] Unitazlar')
        with override('en'):
            self.assertEqual(category.display_name, '[en] Unitazlar')
        with override('uz'):
            self.assertEqual(category.display_name, 'Unitazlar')

    def test_product_is_translated_on_create(self):
        with patch(
            'main.translation.translate_text', side_effect=fake_translation
        ):
            category = Category.objects.create(name='Unitazlar')
            product = Product.objects.create(
                category=category,
                name='Keramik unitaz',
                description='Qulay va gigienik.',
                price='100000.00',
                count=3,
            )

        product.refresh_from_db()
        self.assertEqual(product.name_ru, '[ru] Keramik unitaz')
        self.assertEqual(product.name_en, '[en] Keramik unitaz')
        self.assertEqual(product.description_ru, '[ru] Qulay va gigienik.')
        self.assertEqual(product.description_en, '[en] Qulay va gigienik.')
        with override('ru'):
            self.assertEqual(product.display_name, '[ru] Keramik unitaz')
            self.assertEqual(
                product.display_description, '[ru] Qulay va gigienik.'
            )

    def test_existing_translation_is_not_overwritten(self):
        with patch(
            'main.translation.translate_text', side_effect=fake_translation
        ):
            category = Category.objects.create(name='Unitazlar')
            product = Product.objects.create(
                category=category,
                name='Keramik unitaz',
                name_ru='Qo‘lda yozilgan',
                description='Qulay va gigienik.',
                price='100000.00',
                count=3,
            )

        product.refresh_from_db()
        self.assertEqual(product.name_ru, 'Qo‘lda yozilgan')
        self.assertEqual(product.name_en, '[en] Keramik unitaz')

        with patch('main.translation.translate_text', return_value='Yangi tarjima'):
            translate_product(product, force=True)

        product.refresh_from_db()
        self.assertEqual(product.name_ru, 'Yangi tarjima')
        self.assertEqual(product.name_en, 'Yangi tarjima')
        self.assertEqual(product.description_ru, 'Yangi tarjima')
        self.assertEqual(product.description_en, 'Yangi tarjima')

    def test_failed_translation_falls_back_to_source(self):
        with patch('main.translation.translate_text', return_value=None):
            category = Category.objects.create(name='Unitazlar')
            product = Product.objects.create(
                category=category,
                name='Keramik unitaz',
                description='Qulay va gigienik.',
                price='100000.00',
                count=3,
            )

        product.refresh_from_db()
        self.assertEqual(product.name_ru, '')
        self.assertEqual(product.name_en, '')
        with override('ru'):
            self.assertEqual(product.display_name, 'Keramik unitaz')
            self.assertEqual(product.display_description, 'Qulay va gigienik.')

    def test_api_exposes_translations(self):
        with patch(
            'main.translation.translate_text', side_effect=fake_translation
        ):
            category = Category.objects.create(name='Unitazlar')
            product = Product.objects.create(
                category=category,
                name='Keramik unitaz',
                description='Qulay va gigienik.',
                price='100000.00',
                count=3,
            )

        client = APIClient()
        response = client.get(
            f'/api/products/{product.code}/', HTTP_ACCEPT_LANGUAGE='ru'
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['name_ru'], '[ru] Keramik unitaz')
        self.assertEqual(response.data['display_name'], '[ru] Keramik unitaz')
        self.assertEqual(response.data['category']['name_ru'], '[ru] Unitazlar')
        self.assertEqual(
            response.data['category']['display_name'], '[ru] Unitazlar'
        )


@override_settings(AUTO_TRANSLATE=False)
class RegistrationSecurityTests(TestCase):
    def setUp(self):
        self.existing = User.objects.create_user(
            username='Thebestprogrammer0@outlook.com', password='secret123'
        )

    def _register(self, username, password='secret123', confirm=None):
        return self.client.post(
            reverse('register'),
            {
                'username': username,
                'phone': '',
                'password': password,
                'confirm_password': password if confirm is None else confirm,
            },
        )

    def test_duplicate_email_registration_shows_friendly_error(self):
        response = self._register('Thebestprogrammer0@outlook.com')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Bu email allaqachon ro')
        self.assertEqual(
            User.objects.filter(
                username__iexact='Thebestprogrammer0@outlook.com'
            ).count(),
            1,
        )

    def test_duplicate_email_is_detected_case_insensitively(self):
        response = self._register('THEBESTPROGRAMMER0@OUTLOOK.COM')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Bu email allaqachon ro')

    def test_duplicate_plain_login_shows_login_error(self):
        User.objects.create_user(username='mijoz', password='secret123')

        response = self._register('mijoz')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Bu login allaqachon band")

    def test_blank_login_is_rejected(self):
        response = self._register('   ')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Ma`lumotlarni to`g`ri to`ldiring')

    def test_profile_rejects_taken_username(self):
        User.objects.create_user(username='mijoz', password='secret123')
        self.client.force_login(self.existing)

        response = self.client.post(
            reverse('profile'),
            {
                'username': 'mijoz',
                'first_name': 'Ali',
                'last_name': 'Valiyev',
                'phone': '',
                'address': '',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Bu login allaqachon band")
        self.existing.refresh_from_db()
        self.assertEqual(self.existing.username, 'Thebestprogrammer0@outlook.com')


@override_settings(AUTO_TRANSLATE=False)
class WebsiteResilienceTests(TestCase):
    def setUp(self):
        category = Category.objects.create(name='Test kategoriya')
        Product.objects.create(
            category=category,
            name='Test mahsulot',
            description='Test',
            price='50000.00',
            count=1,
        )

    def test_catalog_survives_invalid_filter_values(self):
        for query in (
            '?category=not-a-number',
            '?category=999999',
            '?min_price=abc&max_price=abc',
            '?price=abc',
        ):
            with self.subTest(query=query):
                response = self.client.get(f'/all-products/{query}')
                self.assertEqual(response.status_code, 200)


@override_settings(AUTO_TRANSLATE=False)
class ProductPaginationTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name='Pagination kategoriya')
        Product.objects.bulk_create([
            Product(
                category=self.category,
                name=f'Mahsulot {index:02d}',
                description='Test',
                price='50000.00',
                count=1,
            )
            for index in range(25)
        ])

    def test_homepage_shows_20_products_and_next_page(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['products']), 20)
        self.assertContains(response, 'class="pagination"')
        self.assertContains(response, 'page=2')

        response = self.client.get('/?page=2')
        self.assertEqual(len(response.context['products']), 5)

    def test_catalog_pagination_keeps_filters(self):
        response = self.client.get('/all-products/?q=Mahsulot&page=2')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['products']), 5)
        self.assertEqual(response.context['total_products'], 25)
        self.assertContains(response, 'q=Mahsulot')


@override_settings(AUTO_TRANSLATE=False)
class CartAccessTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username='owner', password='secret123'
        )
        self.other = User.objects.create_user(
            username='other', password='secret123'
        )
        self.category = Category.objects.create(name='Test kategoriya')
        self.product = Product.objects.create(
            category=self.category,
            name='Test mahsulot',
            description='Test',
            price='50000.00',
            count=10,
        )
        self.cart = Cart.objects.create(user=self.owner)
        self.item = CartProduct.objects.create(
            cart=self.cart, product=self.product, count=2
        )

    def test_other_user_cannot_increase_cart_item_count(self):
        self.client.force_login(self.other)

        response = self.client.get(
            reverse('cart_product_count_pilus', args=[self.item.code])
        )

        self.assertEqual(response.status_code, 404)
        self.item.refresh_from_db()
        self.assertEqual(self.item.count, 2)

    def test_other_user_cannot_decrease_cart_item_count(self):
        self.client.force_login(self.other)

        response = self.client.get(
            reverse('cart_product_count_minus', args=[self.item.code])
        )

        self.assertEqual(response.status_code, 404)
        self.item.refresh_from_db()
        self.assertEqual(self.item.count, 2)

    def test_other_user_cannot_access_order(self):
        self.client.force_login(self.other)

        response = self.client.get(
            reverse('order', args=[str(self.cart.code)])
        )

        self.assertEqual(response.status_code, 404)
        self.cart.refresh_from_db()
        self.assertEqual(self.cart.status, 1)


@override_settings(AUTO_TRANSLATE=False)
class ApiSecurityTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='api_user', password='secret123'
        )
        self.category = Category.objects.create(name='Test kategoriya')
        self.product = Product.objects.create(
            category=self.category,
            name='Test mahsulot',
            description='Test',
            price='50000.00',
            count=10,
        )

    def test_private_endpoints_require_authentication(self):
        for path in (
            '/api/cart/',
            '/api/orders/',
            '/api/wishlist/',
            '/api/auth/me/',
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertIn(response.status_code, (401, 403))

    def test_anonymous_cannot_change_cart(self):
        response = self.client.post(
            '/api/cart/items/',
            {'product_code': str(self.product.code), 'count': 1},
            format='json',
        )

        self.assertIn(response.status_code, (401, 403))

    def test_public_catalog_stays_open_and_json_only(self):
        response = self.client.get('/api/products/')

        self.assertEqual(response.status_code, 200)
        self.assertIn('application/json', response['Content-Type'])

        # Brauzer interfeysi o'chirilgan: HTML so'roviga 406 qaytadi.
        html_response = self.client.get(
            '/api/products/', HTTP_ACCEPT='text/html'
        )
        self.assertEqual(html_response.status_code, 406)

    def test_api_root_and_docs_are_staff_only(self):
        for path in ('/api/', '/swagger/', '/redoc/'):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertIn(response.status_code, (401, 403))

        staff = User.objects.create_user(
            username='staff', password='secret123', is_staff=True
        )
        self.client.force_login(staff)
        self.assertEqual(self.client.get('/api/').status_code, 200)
        self.assertEqual(self.client.get('/swagger/').status_code, 200)

    def test_api_duplicate_registration_returns_friendly_400(self):
        response = self.client.post(
            '/api/auth/register/',
            {
                'username': 'api_user',
                'password': 'secret123',
                'confirm_password': 'secret123',
            },
            format='json',
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('login allaqachon band', str(response.data['username'][0]))

    @patch('main.telegram.send_phone_verification_code', return_value=True)
    def test_registration_requires_verified_phone(self, mock_send):
        response = self.client.post(
            '/api/auth/register/',
            {
                'username': 'unverified_user',
                'password': 'secret123',
                'confirm_password': 'secret123',
                'phone': '998900000001',
                'verification_token': 'not-a-real-token',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('verification_token', response.data)
        self.assertFalse(User.objects.filter(username='unverified_user').exists())

        requested = self.client.post(
            '/api/auth/phone/request/',
            {'phone': '998900000001'},
            format='json',
        )
        self.assertEqual(requested.status_code, 201)

        actual_code = requested.data['debug_code']
        wrong_code = '000000' if actual_code != '000000' else '111111'
        wrong = self.client.post(
            '/api/auth/phone/verify/',
            {'token': requested.data['token'], 'code': wrong_code},
            format='json',
        )
        self.assertEqual(wrong.status_code, 400)
        self.assertIn('code', wrong.data)

    def test_registration_rejects_invalid_email(self):
        response = self.client.post(
            '/api/auth/register/',
            {
                'username': 'bad_email_user',
                'email': 'fghfghf',
                'password': 'secret123',
                'confirm_password': 'secret123',
                'phone': '998900000009',
                'verification_token': 'not-a-real-token',
            },
            format='json',
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('email', response.data)
        self.assertFalse(User.objects.filter(username='bad_email_user').exists())


@override_settings(AUTO_TRANSLATE=False)
class PosApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.staff = User.objects.create_user(
            username='pos_staff', password='secret123', is_staff=True
        )
        self.customer = User.objects.create_user(
            username='pos_customer', password='secret123'
        )
        self.category = Category.objects.create(name='POS kategoriya')
        self.product = Product.objects.create(
            category=self.category,
            name='POS mahsulot',
            description='POS test',
            price='100000.00',
            discount_price='90000.00',
            discount_status=True,
            count=5,
        )

    def test_product_barcode_is_generated_and_valid(self):
        self.assertIsNotNone(self.product.barcode)
        self.assertEqual(len(self.product.barcode), 13)
        self.assertTrue(self.product.barcode.isdigit())
        body, digit = self.product.barcode[:12], self.product.barcode[-1]
        total = sum(
            (1 if index % 2 == 0 else 3) * int(value)
            for index, value in enumerate(body)
        )
        self.assertEqual(str((10 - total % 10) % 10), digit)

    def test_pos_requires_staff(self):
        self.assertIn(
            self.client.post(
                '/api/pos/scan/',
                {'barcode': self.product.barcode},
                format='json',
            ).status_code,
            (401, 403),
        )
        self.client.force_authenticate(self.customer)
        self.assertIn(
            self.client.post(
                '/api/pos/scan/',
                {'barcode': self.product.barcode},
                format='json',
            ).status_code,
            (401, 403),
        )

    def test_scan_returns_product(self):
        self.client.force_authenticate(self.staff)
        response = self.client.post(
            '/api/pos/scan/',
            {'barcode': self.product.barcode},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['barcode'], self.product.barcode)
        self.assertEqual(response.data['display_name'], 'POS mahsulot')

    def test_sale_decrements_stock_and_uses_discount_price(self):
        self.client.force_authenticate(self.staff)
        response = self.client.post(
            '/api/pos/sales/create/',
            {
                'payment_type': 'cash',
                'items': [
                    {'barcode': self.product.barcode, 'count': 2},
                ],
            },
            format='json',
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(str(response.data['total']), '180000.00')
        self.assertEqual(response.data['items_count'], 2)
        self.product.refresh_from_db()
        self.assertEqual(self.product.count, 3)
        self.assertEqual(str(response.data['items'][0]['price']), '90000.00')

    def test_sale_rejects_insufficient_stock(self):
        self.client.force_authenticate(self.staff)
        response = self.client.post(
            '/api/pos/sales/create/',
            {
                'payment_type': 'card',
                'items': [
                    {'barcode': self.product.barcode, 'count': 99},
                ],
            },
            format='json',
        )
        self.assertEqual(response.status_code, 400)
        self.product.refresh_from_db()
        self.assertEqual(self.product.count, 5)
        self.assertFalse(
            self.product.__class__.objects.get(
                pk=self.product.pk
            ).saleitem_set.exists()
        )

    def test_profile_exposes_is_staff(self):
        self.client.force_authenticate(self.staff)
        response = self.client.get('/api/auth/me/')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['is_staff'])


@override_settings(AUTO_TRANSLATE=False)
class AnalyticsFilterTests(TestCase):
    def setUp(self):
        self.now = timezone.make_aware(datetime(2026, 11, 20, 10, 0))
        self.staff = User.objects.create_user(
            username='analytics_staff',
            password='secret123',
            is_staff=True,
            is_superuser=True,
        )
        self.customer = User.objects.create_user(
            username='analytics_customer', password='secret123'
        )
        self.category = Category.objects.create(name='Analitika kategoriyasi')
        self.product = Product.objects.create(
            category=self.category,
            name='Analitika mahsuloti',
            description='Filtr testi',
            price='100000.00',
            count=50,
        )

        self._create_sale(2026, 5, 10, '120000.00')
        self._create_sale(2026, 11, 10, '200000.00')
        self._create_sale(2025, 5, 10, '70000.00')
        self._create_cart(2026, 5, 15, count=1)
        self._create_cart(2026, 11, 15, count=2)
        self._create_cart(2025, 5, 15, count=1)

        self.api = APIClient()
        self.api.force_authenticate(user=self.staff)

    def _at(self, year, month, day):
        return timezone.make_aware(datetime(year, month, day, 12, 0))

    def _create_sale(self, year, month, day, total):
        sale = Sale.objects.create(
            seller=self.staff, payment_type='card', total=total
        )
        Sale.objects.filter(pk=sale.pk).update(
            created_at=self._at(year, month, day)
        )

    def _create_cart(self, year, month, day, count):
        cart = Cart.objects.create(user=self.customer, status=2)
        Cart.objects.filter(pk=cart.pk).update(date=self._at(year, month, day))
        CartProduct.objects.create(cart=cart, product=self.product, count=count)

    def _get_analytics(self, query=''):
        with patch('main.api_views.timezone.now', return_value=self.now):
            return self.api.get(f'/api/analytics/{query}')

    def test_empty_year_uses_current_year_for_selected_month(self):
        response = self._get_analytics('?year=&month=5')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data['period'],
            {'start': '2026-05-01', 'end': '2026-05-31'},
        )
        self.assertEqual(
            response.data['sales_count'], {'pos': 1, 'online': 1, 'total': 2}
        )
        self.assertEqual(
            response.data['revenue'],
            {'pos': 120000.0, 'online': 100000.0, 'total': 220000.0},
        )

    def test_explicit_year_and_month(self):
        response = self._get_analytics('?year=2025&month=5')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data['period'],
            {'start': '2025-05-01', 'end': '2025-05-31'},
        )
        self.assertEqual(response.data['sales_count']['pos'], 1)
        self.assertEqual(response.data['revenue']['pos'], 70000.0)

    def test_missing_params_use_current_month(self):
        response = self._get_analytics()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data['period'],
            {'start': '2026-11-01', 'end': '2026-11-30'},
        )
        self.assertEqual(response.data['revenue']['pos'], 200000.0)

    def test_empty_month_uses_current_month_of_selected_year(self):
        response = self._get_analytics('?year=2025&month=')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data['period'],
            {'start': '2025-11-01', 'end': '2025-11-30'},
        )
        self.assertEqual(response.data['sales_count']['pos'], 0)

    def test_invalid_month_returns_400(self):
        response = self._get_analytics('?year=2026&month=13')

        self.assertEqual(response.status_code, 400)

    def test_dashboard_restores_year_and_month_controls(self):
        self.client.force_login(self.staff)

        with patch('main.api_views.timezone.now', return_value=self.now):
            response = self.client.get('/analytics/?year=&month=5')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '2026-05-01')
        self.assertContains(response, '2026-05-31')
        self.assertContains(response, '<option value="2026" selected>2026</option>')
        self.assertContains(response, '<option value="5" selected>May</option>')
        self.assertNotContains(response, '<option value=""')
