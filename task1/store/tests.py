import json
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Category, Coupon, Order, OrderItem, Product, Review, WishlistItem


class EcommerceStoreTests(TestCase):
    def setUp(self):
        self.cat_audio = Category.objects.create(name='Audio', slug='audio')
        self.cat_power = Category.objects.create(name='Cables & Power', slug='cables-power')

        self.headphones = Product.objects.create(
            category=self.cat_audio,
            name='Studio ANC Headphones',
            slug='studio-anc-headphones',
            description='Active noise cancelling wireless headphones.',
            price=Decimal('150.00'),
            stock_qty=5,
            is_active=True,
        )
        self.charger = Product.objects.create(
            category=self.cat_power,
            name='GaN 65W Charger',
            slug='gan-65w-charger',
            description='Compact fast USB-C wall charger.',
            price=Decimal('45.00'),
            stock_qty=10,
            is_active=True,
        )
        self.out_of_stock = Product.objects.create(
            category=self.cat_audio,
            name='Sold Out Earbuds',
            slug='sold-out-earbuds',
            description='Temporarily unavailable.',
            price=Decimal('99.00'),
            stock_qty=0,
            is_active=True,
        )

        self.user_a = User.objects.create_user(
            username='alice',
            email='alice@example.com',
            password='SafePassword123!',
        )
        self.user_b = User.objects.create_user(
            username='bob',
            email='bob@example.com',
            password='SafePassword456!',
        )
        self.staff_user = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='AdminPassword789!',
        )

    # -----------------------------------------------------------------------
    # Authentication tests
    # -----------------------------------------------------------------------

    def test_registration_success_and_password_hashing(self):
        resp = self.client.post(
            reverse('store:register'),
            {
                'username': 'charlie',
                'first_name': 'Charlie',
                'last_name': 'Lee',
                'email': 'charlie@example.com',
                'password1': 'VeryStrongPass99!',
                'password2': 'VeryStrongPass99!',
            },
        )
        self.assertRedirects(resp, reverse('store:product_list'))
        user = User.objects.get(username='charlie')
        self.assertNotEqual(user.password, 'VeryStrongPass99!')
        self.assertTrue(user.check_password('VeryStrongPass99!'))

    def test_registration_duplicate_email_case_insensitive_rejected(self):
        resp = self.client.post(
            reverse('store:register'),
            {
                'username': 'alice2',
                'email': 'ALICE@EXAMPLE.COM',
                'password1': 'VeryStrongPass99!',
                'password2': 'VeryStrongPass99!',
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'already exists')
        self.assertFalse(User.objects.filter(username='alice2').exists())

    def test_registration_mismatched_passwords_rejected(self):
        resp = self.client.post(
            reverse('store:register'),
            {
                'username': 'dave',
                'email': 'dave@example.com',
                'password1': 'StrongPass111!',
                'password2': 'DifferentPass222!',
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(User.objects.filter(username='dave').exists())

    def test_login_username_email_invalid_and_post_only_logout(self):
        # Username login
        resp = self.client.post(
            reverse('store:login'),
            {'username': 'alice', 'password': 'SafePassword123!'},
        )
        self.assertRedirects(resp, reverse('store:product_list'))

        # GET logout blocked (405 Method Not Allowed)
        get_logout = self.client.get(reverse('store:logout'))
        self.assertEqual(get_logout.status_code, 405)

        # POST logout succeeds -> redirects to login
        post_logout = self.client.post(reverse('store:logout'))
        self.assertRedirects(post_logout, reverse('store:login'))

        # Email login (case-insensitive)
        resp_email = self.client.post(
            reverse('store:login'),
            {'username': 'ALICE@example.com', 'password': 'SafePassword123!'},
        )
        self.assertRedirects(resp_email, reverse('store:product_list'))
        self.client.post(reverse('store:logout'))

        # Invalid password rejected
        resp_bad = self.client.post(
            reverse('store:login'),
            {'username': 'alice', 'password': 'WrongPassword!'},
        )
        self.assertEqual(resp_bad.status_code, 200)
        self.assertFalse(resp_bad.wsgi_request.user.is_authenticated)

    # -----------------------------------------------------------------------
    # Catalog & JSON /api/products/ tests
    # -----------------------------------------------------------------------

    def test_catalog_list_search_category_sort_and_detail(self):
        # Guest visiting home is redirected to login page first
        home_url = reverse('store:product_list')
        self.assertRedirects(self.client.get(home_url), f"{reverse('store:login')}?next={home_url}")

        self.client.force_login(self.user_a)
        resp = self.client.get(home_url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Studio ANC Headphones')

        # Search
        search = self.client.get(reverse('store:product_list'), {'q': 'Charger'})
        self.assertContains(search, 'GaN 65W Charger')
        self.assertNotContains(search, 'Studio ANC Headphones')

        # Category filter
        cat_resp = self.client.get(reverse('store:product_list'), {'category': 'audio'})
        self.assertContains(cat_resp, 'Studio ANC Headphones')
        self.assertNotContains(cat_resp, 'GaN 65W Charger')

        # Sort price_asc
        sorted_resp = self.client.get(reverse('store:product_list'), {'sort': 'price_asc'})
        prices = [p.price for p in sorted_resp.context['products']]
        self.assertEqual(prices, sorted(prices))

        # Product detail 200 vs 404
        detail = self.client.get(
            reverse('store:product_detail', args=[self.headphones.slug])
        )
        self.assertEqual(detail.status_code, 200)
        missing = self.client.get(reverse('store:product_detail', args=['does-not-exist']))
        self.assertEqual(missing.status_code, 404)

    def test_api_products_filtering(self):
        self.client.force_login(self.user_a)
        resp = self.client.get(
            reverse('store:api_products'),
            {'category': 'audio', 'sort': 'price_desc'},
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data['ok'])
        self.assertEqual(data['count'], 2)
        self.assertEqual(data['products'][0]['slug'], 'studio-anc-headphones')

    # -----------------------------------------------------------------------
    # Cart API tests
    # -----------------------------------------------------------------------

    def _post_json(self, url, payload):
        return self.client.post(
            url,
            data=json.dumps(payload),
            content_type='application/json',
        )

    def test_cart_apis_add_increment_update_remove_and_stock_limit(self):
        self.client.force_login(self.user_a)
        # Add 2 units
        r1 = self._post_json(
            reverse('store:api_cart_add'),
            {'product_id': self.headphones.id, 'quantity': 2},
        )
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r1.json()['cart_item_count'], 2)
        self.assertEqual(r1.json()['subtotal'], '300.00')

        # Increment by 1 -> total 3
        r2 = self._post_json(
            reverse('store:api_cart_add'),
            {'product_id': self.headphones.id, 'quantity': 1},
        )
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r2.json()['cart_item_count'], 3)

        # Exceed stock_qty (3 + 3 > 5) rejected with 400
        r_over = self._post_json(
            reverse('store:api_cart_add'),
            {'product_id': self.headphones.id, 'quantity': 3},
        )
        self.assertEqual(r_over.status_code, 400)
        self.assertFalse(r_over.json()['ok'])

        # Out-of-stock item rejected
        r_oos = self._post_json(
            reverse('store:api_cart_add'),
            {'product_id': self.out_of_stock.id, 'quantity': 1},
        )
        self.assertEqual(r_oos.status_code, 400)

        # Update to 0 removes item
        r_zero = self._post_json(
            reverse('store:api_cart_update'),
            {'product_id': self.headphones.id, 'quantity': 0},
        )
        self.assertEqual(r_zero.status_code, 200)
        self.assertEqual(r_zero.json()['cart_item_count'], 0)

        # Add charger then remove via remove endpoint
        self._post_json(
            reverse('store:api_cart_add'),
            {'product_id': self.charger.id, 'quantity': 2},
        )
        r_rem = self._post_json(
            reverse('store:api_cart_remove'),
            {'product_id': self.charger.id},
        )
        self.assertEqual(r_rem.status_code, 200)
        self.assertEqual(r_rem.json()['cart_item_count'], 0)
        self.assertEqual(r_rem.json()['subtotal'], '0.00')

    # -----------------------------------------------------------------------
    # Checkout, route protection, price integrity & privacy tests
    # -----------------------------------------------------------------------

    def test_route_protection_redirects_guest(self):
        checkout_url = reverse('store:checkout')
        orders_url = reverse('store:order_history')
        login_url = reverse('store:login')

        self.assertRedirects(self.client.get(checkout_url), f'{login_url}?next={checkout_url}')
        self.assertRedirects(self.client.get(orders_url), f'{login_url}?next={orders_url}')

    def test_empty_cart_checkout_redirects_to_cart(self):
        self.client.force_login(self.user_a)
        resp = self.client.get(reverse('store:checkout'))
        self.assertRedirects(resp, reverse('store:cart'))

    def test_full_checkout_price_integrity_and_order_privacy(self):
        self.client.force_login(self.user_a)
        self._post_json(
            reverse('store:api_cart_add'),
            {'product_id': self.headphones.id, 'quantity': 2},
        )

        resp = self.client.post(
            reverse('store:checkout'),
            {
                'full_name': 'Alice Smith',
                'email': 'alice@example.com',
                'phone': '555-0100',
                'shipping_address': '42 Market Street',
                'city': 'San Francisco',
                'postal_code': '94105',
                'payment_method': 'COD',
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Order.objects.count(), 1)

        order = Order.objects.first()
        self.assertEqual(order.total_amount, Decimal('300.00'))
        self.assertEqual(order.status, 'Pending')
        self.assertEqual(order.items.count(), 1)

        item = OrderItem.objects.first()
        self.assertEqual(item.price_at_purchase, Decimal('150.00'))
        self.assertEqual(item.product_name_snapshot, 'Studio ANC Headphones')

        # Stock decremented
        self.headphones.refresh_from_db()
        self.assertEqual(self.headphones.stock_qty, 3)

        # Cart cleared
        self.assertEqual(self.client.session.get('cart'), {})

        # Historical price integrity: change catalog price after checkout
        self.headphones.price = Decimal('220.00')
        self.headphones.save(update_fields=['price'])
        item.refresh_from_db()
        order.refresh_from_db()
        self.assertEqual(item.price_at_purchase, Decimal('150.00'))
        self.assertEqual(order.total_amount, Decimal('300.00'))

        # Privacy check: User B receives 404 for User A's confirmation URL
        confirm_url = reverse('store:order_confirmation', args=[order.order_number])
        self.assertEqual(self.client.get(confirm_url).status_code, 200)

        self.client.force_login(self.user_b)
        self.assertEqual(self.client.get(confirm_url).status_code, 404)

    # -----------------------------------------------------------------------
    # Admin smoke test
    # -----------------------------------------------------------------------

    def test_admin_product_and_order_changelists(self):
        self.client.force_login(self.staff_user)
        self.assertEqual(self.client.get('/admin/store/product/').status_code, 200)
        self.assertEqual(self.client.get('/admin/store/order/').status_code, 200)


class CouponTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name='Audio', slug='audio')
        self.headphones = Product.objects.create(
            category=self.category,
            name='ANC Headphones',
            slug='anc-headphones',
            description='Noise cancelling.',
            price=Decimal('100.00'),
            stock_qty=10,
            is_active=True,
        )
        self.cable = Product.objects.create(
            category=self.category,
            name='Audio Cable',
            slug='audio-cable',
            description='Braided cable.',
            price=Decimal('20.00'),
            stock_qty=10,
            is_active=True,
        )
        self.user = User.objects.create_user(
            username='buyer',
            email='buyer@example.com',
            password='BuyerPassword123!',
        )
        now = timezone.now()
        self.save10 = Coupon.objects.create(
            code='save10',  # Should normalize to SAVE10
            discount_type='PERCENT',
            discount_value=Decimal('10.00'),
            min_order_amount=Decimal('0.00'),
            is_active=True,
        )
        self.flat50 = Coupon.objects.create(
            code='FLAT50',
            discount_type='FIXED',
            discount_value=Decimal('50.00'),
            min_order_amount=Decimal('60.00'),
            is_active=True,
        )
        self.expired = Coupon.objects.create(
            code='EXPIRED20',
            discount_type='PERCENT',
            discount_value=Decimal('20.00'),
            valid_until=now - timedelta(days=1),
            is_active=True,
        )
        self.limited = Coupon.objects.create(
            code='ONCE',
            discount_type='FIXED',
            discount_value=Decimal('5.00'),
            usage_limit=1,
            times_used=1,
            is_active=True,
        )

    def _post_json(self, url, payload):
        return self.client.post(
            url,
            data=json.dumps(payload),
            content_type='application/json',
        )

    def test_save10_case_insensitive_apply_and_remove(self):
        self.client.force_login(self.user)
        self._post_json(
            reverse('store:api_cart_add'),
            {'product_id': self.headphones.id, 'quantity': 1},
        )
        r_apply = self._post_json(reverse('store:api_coupon_apply'), {'code': '  save10 '})
        self.assertEqual(r_apply.status_code, 200)
        data = r_apply.json()
        self.assertTrue(data['ok'])
        self.assertEqual(data['coupon_code'], 'SAVE10')
        self.assertEqual(data['discount_amount'], '10.00')
        self.assertEqual(data['total_amount'], '90.00')

        r_remove = self._post_json(reverse('store:api_coupon_remove'), {})
        self.assertEqual(r_remove.status_code, 200)
        self.assertEqual(r_remove.json()['discount_amount'], '0.00')
        self.assertEqual(r_remove.json()['total_amount'], '100.00')

    def test_fixed_coupon_clamping_and_rejections(self):
        self.client.force_login(self.user)
        # Clamping: discount never exceeds subtotal
        clamped = Coupon.objects.create(
            code='BIG100',
            discount_type='FIXED',
            discount_value=Decimal('100.00'),
            is_active=True,
        )
        self.assertEqual(clamped.calculate_discount(Decimal('20.00')), Decimal('20.00'))

        # Below min_order_amount rejected
        self._post_json(
            reverse('store:api_cart_add'),
            {'product_id': self.cable.id, 'quantity': 1},
        )
        r_min = self._post_json(reverse('store:api_coupon_apply'), {'code': 'FLAT50'})
        self.assertEqual(r_min.status_code, 400)
        self.assertFalse(r_min.json()['ok'])

        # Expired rejected
        r_exp = self._post_json(reverse('store:api_coupon_apply'), {'code': 'EXPIRED20'})
        self.assertEqual(r_exp.status_code, 400)

        # Usage limit exhausted rejected
        r_lim = self._post_json(reverse('store:api_coupon_apply'), {'code': 'ONCE'})
        self.assertEqual(r_lim.status_code, 400)

    def test_coupon_auto_removed_when_subtotal_drops_below_min(self):
        self.client.force_login(self.user)
        self._post_json(
            reverse('store:api_cart_add'),
            {'product_id': self.headphones.id, 'quantity': 1},
        )
        self._post_json(
            reverse('store:api_cart_add'),
            {'product_id': self.cable.id, 'quantity': 1},
        )
        r_apply = self._post_json(reverse('store:api_coupon_apply'), {'code': 'FLAT50'})
        self.assertEqual(r_apply.status_code, 200)

        # Remove headphones -> remaining $20 < $60 min -> auto-removed
        r_rem = self._post_json(
            reverse('store:api_cart_remove'),
            {'product_id': self.headphones.id},
        )
        self.assertEqual(r_rem.status_code, 200)
        data = r_rem.json()
        self.assertEqual(data['coupon_code'], '')
        self.assertEqual(data['discount_amount'], '0.00')
        self.assertIn('coupon_message', data)

    def test_checkout_applies_coupon_increments_usage_and_clears_session(self):
        self.client.force_login(self.user)
        self._post_json(
            reverse('store:api_cart_add'),
            {'product_id': self.headphones.id, 'quantity': 1},
        )
        self._post_json(reverse('store:api_coupon_apply'), {'code': 'SAVE10'})

        resp = self.client.post(
            reverse('store:checkout'),
            {
                'full_name': 'Buyer Test',
                'email': 'buyer@example.com',
                'phone': '555-0199',
                'shipping_address': '100 Tech Ave',
                'city': 'Seattle',
                'postal_code': '98101',
                'payment_method': 'MOCK_CARD',
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        order = Order.objects.first()
        self.assertEqual(order.coupon_code_snapshot, 'SAVE10')
        self.assertEqual(order.subtotal_amount, Decimal('100.00'))
        self.assertEqual(order.discount_amount, Decimal('10.00'))
        self.assertEqual(order.total_amount, Decimal('90.00'))

        self.save10.refresh_from_db()
        self.assertEqual(self.save10.times_used, 1)
        self.assertNotIn('coupon_code', self.client.session)


class WishlistTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name='Desk Setup', slug='desk-setup')
        self.product = Product.objects.create(
            category=self.category,
            name='Aluminum Stand',
            slug='aluminum-stand',
            description='Ergonomic stand.',
            price=Decimal('49.00'),
            stock_qty=5,
            is_active=True,
        )
        self.user_a = User.objects.create_user(
            username='w_alice', email='wa@example.com', password='Password123!'
        )
        self.user_b = User.objects.create_user(
            username='w_bob', email='wb@example.com', password='Password123!'
        )

    def _post_json(self, url, payload):
        return self.client.post(
            url,
            data=json.dumps(payload),
            content_type='application/json',
        )

    def test_guest_wishlist_toggle_401_and_page_redirect(self):
        r = self._post_json(reverse('store:api_wishlist_toggle'), {'product_id': self.product.id})
        self.assertEqual(r.status_code, 401)
        self.assertTrue(r.json()['login_required'])

        wl_url = reverse('store:wishlist')
        self.assertRedirects(self.client.get(wl_url), f"{reverse('store:login')}?next={wl_url}")

    def test_authenticated_toggle_privacy_and_move_to_cart(self):
        self.client.force_login(self.user_a)
        r_add = self._post_json(
            reverse('store:api_wishlist_toggle'), {'product_id': self.product.id}
        )
        self.assertEqual(r_add.status_code, 200)
        self.assertTrue(r_add.json()['wishlisted'])
        self.assertEqual(r_add.json()['wishlist_count'], 1)
        self.assertEqual(WishlistItem.objects.count(), 1)

        # User A sees it on /wishlist/
        page_a = self.client.get(reverse('store:wishlist'))
        self.assertContains(page_a, 'Aluminum Stand')

        # User B does not see User A's wishlist item
        self.client.force_login(self.user_b)
        page_b = self.client.get(reverse('store:wishlist'))
        self.assertNotContains(page_b, 'Aluminum Stand')

        # Move to cart works
        r_cart = self._post_json(
            reverse('store:api_cart_add'),
            {'product_id': self.product.id, 'quantity': 1},
        )
        self.assertEqual(r_cart.status_code, 200)

        # User A toggles off -> removed cleanly
        self.client.force_login(self.user_a)
        r_rem = self._post_json(
            reverse('store:api_wishlist_toggle'), {'product_id': self.product.id}
        )
        self.assertEqual(r_rem.status_code, 200)
        self.assertFalse(r_rem.json()['wishlisted'])
        self.assertEqual(r_rem.json()['wishlist_count'], 0)
        self.assertEqual(WishlistItem.objects.count(), 0)


class ReviewTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name='Cables', slug='cables')
        self.product = Product.objects.create(
            category=self.category,
            name='USB-C Cable',
            slug='usb-c-cable',
            description='240W braided cable.',
            price=Decimal('22.00'),
            stock_qty=10,
            is_active=True,
        )
        self.buyer = User.objects.create_user(
            username='rev_buyer', email='rb@example.com', password='Password123!'
        )
        self.other = User.objects.create_user(
            username='rev_other', email='ro@example.com', password='Password123!'
        )
        order = Order.objects.create(
            user=self.buyer,
            full_name='Buyer',
            email='rb@example.com',
            phone='555-0001',
            shipping_address='1 Main St',
            city='Austin',
            postal_code='78701',
            payment_method='COD',
            total_amount=Decimal('22.00'),
            status='Delivered',
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name_snapshot=self.product.name,
            quantity=1,
            price_at_purchase=self.product.price,
        )

    def test_guest_review_post_redirects_to_login(self):
        url = reverse('store:review_submit', args=[self.product.slug])
        resp = self.client.post(url, {'rating': 5, 'title': 'Great', 'comment': 'Love it'})
        self.assertRedirects(resp, f"{reverse('store:login')}?next={url}")

    def test_review_create_update_verified_badge_validation_and_annotations(self):
        url = reverse('store:review_submit', args=[self.product.slug])
        self.client.force_login(self.buyer)

        # Invalid rating (>5) rejected
        self.client.post(url, {'rating': 6, 'title': 'Bad', 'comment': 'Out of range'})
        self.assertEqual(Review.objects.count(), 0)

        # Valid verified purchase review
        self.client.post(url, {'rating': 4, 'title': 'Solid', 'comment': 'Works well.'})
        self.assertEqual(Review.objects.count(), 1)
        rev = Review.objects.first()
        self.assertTrue(rev.is_verified_purchase)

        # Updating own review updates instead of creating duplicate
        self.client.post(url, {'rating': 5, 'title': 'Even Better', 'comment': 'Zero issues!'})
        self.assertEqual(Review.objects.count(), 1)
        rev.refresh_from_db()
        self.assertEqual(rev.rating, 5)
        self.assertEqual(rev.title, 'Even Better')

        # Non-buyer review is not verified purchase
        self.client.force_login(self.other)
        self.client.post(url, {'rating': 3, 'title': 'Okay', 'comment': 'Looks fine.'})
        other_rev = Review.objects.get(user=self.other)
        self.assertFalse(other_rev.is_verified_purchase)

        # Annotations accurate on /api/products/ (avg of 5 and 3 = 4.0, count = 2)
        api_resp = self.client.get(reverse('store:api_products'))
        p_data = api_resp.json()['products'][0]
        self.assertEqual(p_data['avg_rating'], 4.0)
        self.assertEqual(p_data['review_count'], 2)

        # User B cannot delete User A's review (404)
        del_url = reverse('store:review_delete', args=[rev.id])
        self.assertEqual(self.client.post(del_url).status_code, 404)

        # Owner can delete own review
        self.client.force_login(self.buyer)
        self.assertRedirects(
            self.client.post(del_url),
            reverse('store:product_detail', args=[self.product.slug]),
        )
        self.assertEqual(Review.objects.filter(pk=rev.id).count(), 0)
