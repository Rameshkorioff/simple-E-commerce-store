import json
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Avg, Count, F, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .cart import (
    build_cart_context,
    clear_session_cart,
    clear_session_coupon_code,
    evaluate_session_coupon,
    get_session_cart,
    save_session_cart,
    set_session_coupon_code,
)
from .forms import CheckoutForm, RegisterForm, ReviewForm, StyledLoginForm
from .models import Category, Coupon, Order, OrderItem, Product, Review, WishlistItem


def _parse_json_body(request):
    try:
        data = json.loads(request.body.decode('utf-8') or '{}')
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None, 'Invalid JSON request body.'
    if not isinstance(data, dict):
        return None, 'JSON payload must be an object.'
    return data, None


def _parse_positive_int(value):
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None
    if parsed <= 0:
        return None
    return parsed


def _parse_non_negative_int(value):
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None
    if parsed < 0:
        return None
    return parsed


def _get_wishlisted_ids(request):
    if not request.user.is_authenticated:
        return set()
    return set(
        WishlistItem.objects.filter(user=request.user).values_list('product_id', flat=True)
    )


def _annotated_products_qs():
    return (
        Product.objects.select_related('category')
        .filter(is_active=True)
        .annotate(
            avg_rating=Avg('reviews__rating'),
            num_reviews=Count('reviews', distinct=True),
        )
    )


# ---------------------------------------------------------------------------
# Catalog & Auth views
# ---------------------------------------------------------------------------

def _filter_products(request):
    products = _annotated_products_qs()
    query = request.GET.get('q', '').strip()
    category_slug = request.GET.get('category', '').strip()
    sort = request.GET.get('sort', 'newest').strip()

    if query:
        products = products.filter(
            Q(name__icontains=query)
            | Q(description__icontains=query)
            | Q(category__name__icontains=query)
        )

    active_category = None
    if category_slug:
        active_category = Category.objects.filter(slug=category_slug).first()
        if active_category:
            products = products.filter(category=active_category)

    sort_map = {
        'newest': ('-created_at', 'name'),
        'price_asc': ('price', 'name'),
        'price_desc': ('-price', 'name'),
        'rating_desc': (F('avg_rating').desc(nulls_last=True), '-num_reviews', 'name'),
    }
    products = products.order_by(*sort_map.get(sort, ('-created_at', 'name')))
    return products, query, category_slug, active_category, sort


@login_required
def product_list_view(request):
    products, query, category_slug, active_category, sort = _filter_products(request)
    categories = Category.objects.all()
    return render(
        request,
        'store/product_list.html',
        {
            'products': products,
            'categories': categories,
            'active_category': active_category,
            'category_slug': category_slug,
            'query': query,
            'sort': sort,
            'wishlisted_ids': _get_wishlisted_ids(request),
        },
    )


@login_required
def product_detail_view(request, slug):
    product = get_object_or_404(_annotated_products_qs(), slug=slug)
    related_products = (
        _annotated_products_qs()
        .filter(category=product.category)
        .exclude(pk=product.pk)
        .order_by('-created_at')[:4]
    )
    reviews = product.reviews.select_related('user').all()
    wishlisted_ids = _get_wishlisted_ids(request)

    user_review = None
    review_form = None
    if request.user.is_authenticated:
        user_review = reviews.filter(user=request.user).first()
        review_form = ReviewForm(instance=user_review)

    # Star distribution (5 -> 1)
    total_reviews = product.num_reviews
    counts = {star: 0 for star in range(1, 6)}
    for r in reviews:
        counts[r.rating] = counts.get(r.rating, 0) + 1
    star_breakdown = [
        {
            'star': star,
            'count': counts[star],
            'percent': round((counts[star] / total_reviews) * 100) if total_reviews else 0,
        }
        for star in range(5, 0, -1)
    ]

    return render(
        request,
        'store/product_detail.html',
        {
            'product': product,
            'related_products': related_products,
            'reviews': reviews,
            'user_review': user_review,
            'review_form': review_form,
            'star_breakdown': star_breakdown,
            'wishlisted_ids': wishlisted_ids,
            'in_wishlist': product.id in wishlisted_ids,
        },
    )


@login_required
def api_products_view(request):
    products, query, category_slug, _active_cat, sort = _filter_products(request)
    wishlisted_ids = _get_wishlisted_ids(request)
    payload = [
        {
            'id': p.id,
            'name': p.name,
            'slug': p.slug,
            'category': p.category.name,
            'category_slug': p.category.slug,
            'price': f'{p.price:.2f}',
            'stock_qty': p.stock_qty,
            'in_stock': p.in_stock,
            'image': p.display_image,
            'url': reverse('store:product_detail', kwargs={'slug': p.slug}),
            'avg_rating': p.average_rating,
            'review_count': p.review_count,
            'in_wishlist': p.id in wishlisted_ids,
        }
        for p in products
    ]
    return JsonResponse(
        {
            'ok': True,
            'query': query,
            'category': category_slug,
            'sort': sort,
            'count': len(payload),
            'products': payload,
        }
    )


def register_view(request):
    if request.user.is_authenticated:
        return redirect('store:product_list')
    next_url = request.POST.get('next') or request.GET.get('next') or ''
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome to VoltGear, {user.username}!')
            return redirect(next_url or 'store:product_list')
    else:
        form = RegisterForm()
    return render(request, 'store/register.html', {'form': form, 'next': next_url})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('store:product_list')
    next_url = request.POST.get('next') or request.GET.get('next') or ''
    if request.method == 'POST':
        form = StyledLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            return redirect(next_url or 'store:product_list')
    else:
        form = StyledLoginForm()
    return render(request, 'store/login.html', {'form': form, 'next': next_url})


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been signed out.')
    return redirect('store:login')


# ---------------------------------------------------------------------------
# Cart, Checkout & Order HTML views
# ---------------------------------------------------------------------------

@login_required
def cart_view(request):
    cart_data = build_cart_context(request)
    coupon_data = evaluate_session_coupon(request, cart_data['subtotal'])
    if coupon_data['coupon_message']:
        messages.warning(request, coupon_data['coupon_message'])

    return render(
        request,
        'store/cart.html',
        {
            'items': cart_data['items'],
            'subtotal': cart_data['subtotal'],
            'total_item_count': cart_data['total_item_count'],
            'has_stock_issues': cart_data['has_stock_issues'],
            'applied_coupon': coupon_data['coupon'],
            'coupon_code': coupon_data['coupon_code'],
            'discount_amount': coupon_data['discount_amount'],
            'total_amount': coupon_data['total_amount'],
        },
    )


@login_required
def checkout_view(request):
    cart_data = build_cart_context(request)
    if not cart_data['items']:
        clear_session_coupon_code(request)
        messages.warning(request, 'Your cart is empty. Add items before checking out.')
        return redirect('store:cart')

    coupon_data = evaluate_session_coupon(request, cart_data['subtotal'])
    if coupon_data['coupon_message'] and request.method == 'GET':
        messages.warning(request, coupon_data['coupon_message'])

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            session_cart = get_session_cart(request)
            if not session_cart:
                clear_session_coupon_code(request)
                messages.warning(request, 'Your cart is empty. Add items before checking out.')
                return redirect('store:cart')

            session_coupon_code = coupon_data['coupon_code']
            clear_coupon_on_error = False

            try:
                with transaction.atomic():
                    order_items_to_create = []
                    subtotal_amount = Decimal('0.00')

                    for pid_str, raw_qty in session_cart.items():
                        qty = _parse_positive_int(raw_qty)
                        if qty is None:
                            raise ValueError('Your cart contains an invalid quantity.')

                        try:
                            product = Product.objects.get(pk=int(pid_str), is_active=True)
                        except (Product.DoesNotExist, TypeError, ValueError):
                            raise ValueError(
                                'One or more products in your cart are no longer available.'
                            )

                        if qty > product.stock_qty:
                            raise ValueError(
                                f'Insufficient stock for {product.name}. '
                                f'Only {product.stock_qty} available.'
                            )

                        updated_rows = Product.objects.filter(
                            pk=product.pk,
                            stock_qty__gte=qty,
                        ).update(stock_qty=F('stock_qty') - qty)

                        if updated_rows == 0:
                            raise ValueError(
                                f'Insufficient stock for {product.name}. '
                                f'Please update your cart and try again.'
                            )

                        unit_price = product.price
                        subtotal_amount += unit_price * qty
                        order_items_to_create.append(
                            {
                                'product': product,
                                'product_name_snapshot': product.name,
                                'quantity': qty,
                                'price_at_purchase': unit_price,
                            }
                        )

                    if not order_items_to_create:
                        raise ValueError('Your cart is empty.')

                    applied_coupon = None
                    coupon_code_snapshot = ''
                    discount_amount = Decimal('0.00')

                    if session_coupon_code:
                        applied_coupon = (
                            Coupon.objects.select_for_update()
                            .filter(code=session_coupon_code)
                            .first()
                        )
                        if applied_coupon is None:
                            clear_coupon_on_error = True
                            raise ValueError(
                                f'Coupon {session_coupon_code} is no longer available.'
                            )

                        is_valid, err_msg = applied_coupon.is_valid(subtotal_amount)
                        if not is_valid:
                            clear_coupon_on_error = True
                            raise ValueError(err_msg)

                        coupon_updated = (
                            Coupon.objects.filter(pk=applied_coupon.pk)
                            .filter(Q(usage_limit__isnull=True) | Q(times_used__lt=F('usage_limit')))
                            .update(times_used=F('times_used') + 1)
                        )
                        if coupon_updated == 0:
                            clear_coupon_on_error = True
                            raise ValueError(
                                f'Coupon {applied_coupon.code} has reached its usage limit.'
                            )

                        coupon_code_snapshot = applied_coupon.code
                        discount_amount = applied_coupon.calculate_discount(subtotal_amount)

                    final_total = subtotal_amount - discount_amount

                    order = form.save(commit=False)
                    order.user = request.user
                    order.coupon = applied_coupon
                    order.coupon_code_snapshot = coupon_code_snapshot
                    order.subtotal_amount = subtotal_amount
                    order.discount_amount = discount_amount
                    order.total_amount = final_total
                    order.status = 'Pending'
                    order.save()

                    OrderItem.objects.bulk_create(
                        [
                            OrderItem(
                                order=order,
                                product=item['product'],
                                product_name_snapshot=item['product_name_snapshot'],
                                quantity=item['quantity'],
                                price_at_purchase=item['price_at_purchase'],
                            )
                            for item in order_items_to_create
                        ]
                    )

            except ValueError as exc:
                if clear_coupon_on_error:
                    clear_session_coupon_code(request)
                messages.error(request, str(exc))
                return redirect('store:cart')

            clear_session_cart(request)
            clear_session_coupon_code(request)
            messages.success(
                request,
                f'Order {order.order_number} placed successfully!',
            )
            return redirect('store:order_confirmation', order_number=order.order_number)
    else:
        initial = {
            'full_name': request.user.get_full_name() or request.user.username,
            'email': request.user.email,
        }
        form = CheckoutForm(initial=initial)

    return render(
        request,
        'store/checkout.html',
        {
            'form': form,
            'items': cart_data['items'],
            'subtotal': cart_data['subtotal'],
            'total_item_count': cart_data['total_item_count'],
            'has_stock_issues': cart_data['has_stock_issues'],
            'coupon_code': coupon_data['coupon_code'],
            'discount_amount': coupon_data['discount_amount'],
            'total_amount': coupon_data['total_amount'],
        },
    )


@login_required
def order_confirmation_view(request, order_number):
    order = get_object_or_404(
        Order.objects.prefetch_related('items', 'items__product'),
        order_number=order_number,
        user=request.user,
    )
    return render(request, 'store/order_confirmation.html', {'order': order})


@login_required
def order_history_view(request):
    orders = Order.objects.filter(user=request.user).prefetch_related(
        'items',
        'items__product',
    )
    return render(request, 'store/order_history.html', {'orders': orders})


# ---------------------------------------------------------------------------
# Wishlist & Review views
# ---------------------------------------------------------------------------

@login_required
def wishlist_view(request):
    wishlist_items = (
        WishlistItem.objects.filter(user=request.user, product__is_active=True)
        .select_related('product', 'product__category')
        .annotate(
            avg_rating=Avg('product__reviews__rating'),
            num_reviews=Count('product__reviews', distinct=True),
        )
    )
    for w in wishlist_items:
        w.product.avg_rating = w.avg_rating
        w.product.num_reviews = w.num_reviews
    return render(request, 'store/wishlist.html', {'wishlist_items': wishlist_items})


@require_POST
def api_wishlist_toggle_view(request):
    if not request.user.is_authenticated:
        login_url = reverse('store:login')
        return JsonResponse(
            {
                'ok': False,
                'login_required': True,
                'login_url': login_url,
                'message': 'Please log in to save items to your wishlist.',
            },
            status=401,
        )

    payload, err = _parse_json_body(request)
    if err:
        return JsonResponse({'ok': False, 'message': err}, status=400)

    product_id = _parse_positive_int(payload.get('product_id'))
    if product_id is None:
        return JsonResponse(
            {'ok': False, 'message': 'A valid product_id is required.'},
            status=400,
        )

    product = Product.objects.filter(pk=product_id, is_active=True).first()
    if product is None:
        return JsonResponse(
            {'ok': False, 'message': 'Product not found or unavailable.'},
            status=404,
        )

    existing = WishlistItem.objects.filter(user=request.user, product=product).first()
    if existing:
        existing.delete()
        wishlisted = False
        msg = f'Removed {product.name} from your wishlist.'
    else:
        WishlistItem.objects.create(user=request.user, product=product)
        wishlisted = True
        msg = f'Saved {product.name} to your wishlist.'

    wishlist_count = WishlistItem.objects.filter(user=request.user).count()
    return JsonResponse(
        {
            'ok': True,
            'wishlisted': wishlisted,
            'wishlist_count': wishlist_count,
            'message': msg,
        }
    )


@login_required
@require_POST
def review_submit_view(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    existing = Review.objects.filter(product=product, user=request.user).first()
    form = ReviewForm(request.POST, instance=existing)

    if form.is_valid():
        review = form.save(commit=False)
        review.product = product
        review.user = request.user
        review.is_verified_purchase = (
            OrderItem.objects.filter(order__user=request.user, product=product)
            .exclude(order__status='Cancelled')
            .exists()
        )
        review.save()
        if existing:
            messages.success(request, 'Your review has been updated.')
        else:
            messages.success(request, 'Thank you! Your review has been posted.')
    else:
        first_error = next(iter(form.errors.values()))[0] if form.errors else 'Invalid review.'
        messages.error(request, first_error)

    return redirect('store:product_detail', slug=product.slug)


@login_required
@require_POST
def review_delete_view(request, review_id):
    review = get_object_or_404(Review, pk=review_id, user=request.user)
    slug = review.product.slug
    review.delete()
    messages.info(request, 'Your review has been deleted.')
    return redirect('store:product_detail', slug=slug)


# ---------------------------------------------------------------------------
# CSRF-protected JSON API views (POST only)
# ---------------------------------------------------------------------------

@require_POST
def api_coupon_apply_view(request):
    if not request.user.is_authenticated:
        return JsonResponse(
            {'ok': False, 'login_required': True, 'login_url': reverse('store:login'), 'message': 'Please log in first.'},
            status=401,
        )
    payload, err = _parse_json_body(request)
    if err:
        return JsonResponse({'ok': False, 'message': err}, status=400)

    raw_code = payload.get('code', '')
    code = raw_code.strip().upper() if isinstance(raw_code, str) else ''
    if not code:
        return JsonResponse(
            {'ok': False, 'message': 'Please enter a coupon code.'},
            status=400,
        )

    cart_data = build_cart_context(request)
    if not cart_data['items']:
        return JsonResponse(
            {'ok': False, 'message': 'Add items to your cart before applying a coupon.'},
            status=400,
        )

    coupon = Coupon.objects.filter(code=code).first()
    if coupon is None:
        return JsonResponse(
            {'ok': False, 'message': f'Coupon code "{code}" was not found.'},
            status=400,
        )

    is_valid, err_msg = coupon.is_valid(cart_data['subtotal'])
    if not is_valid:
        return JsonResponse({'ok': False, 'message': err_msg}, status=400)

    set_session_coupon_code(request, coupon.code)
    discount = coupon.calculate_discount(cart_data['subtotal'])
    total_amount = cart_data['subtotal'] - discount

    return JsonResponse(
        {
            'ok': True,
            'message': f'Coupon {coupon.code} applied!',
            'coupon_code': coupon.code,
            'subtotal': f'{cart_data["subtotal"]:.2f}',
            'discount_amount': f'{discount:.2f}',
            'total_amount': f'{total_amount:.2f}',
        }
    )


@require_POST
def api_coupon_remove_view(request):
    if not request.user.is_authenticated:
        return JsonResponse(
            {'ok': False, 'login_required': True, 'login_url': reverse('store:login'), 'message': 'Please log in first.'},
            status=401,
        )
    clear_session_coupon_code(request)
    cart_data = build_cart_context(request)
    return JsonResponse(
        {
            'ok': True,
            'message': 'Coupon removed.',
            'coupon_code': '',
            'subtotal': f'{cart_data["subtotal"]:.2f}',
            'discount_amount': '0.00',
            'total_amount': f'{cart_data["subtotal"]:.2f}',
        }
    )


@require_POST
def api_cart_add_view(request):
    if not request.user.is_authenticated:
        return JsonResponse(
            {'ok': False, 'login_required': True, 'login_url': reverse('store:login'), 'message': 'Please log in first.'},
            status=401,
        )
    payload, err = _parse_json_body(request)
    if err:
        return JsonResponse({'ok': False, 'message': err}, status=400)

    product_id = _parse_positive_int(payload.get('product_id'))
    quantity = _parse_positive_int(payload.get('quantity', 1))

    if product_id is None:
        return JsonResponse(
            {'ok': False, 'message': 'A valid product_id is required.'},
            status=400,
        )
    if quantity is None:
        return JsonResponse(
            {'ok': False, 'message': 'Quantity must be a positive integer.'},
            status=400,
        )

    try:
        product = Product.objects.get(pk=product_id, is_active=True)
    except Product.DoesNotExist:
        return JsonResponse(
            {'ok': False, 'message': 'Product not found or unavailable.'},
            status=404,
        )

    cart = dict(get_session_cart(request))
    pid = str(product.pk)
    existing_qty = int(cart.get(pid, 0) or 0)
    new_qty = existing_qty + quantity

    if new_qty > product.stock_qty:
        return JsonResponse(
            {
                'ok': False,
                'message': (
                    f'Cannot add {quantity} unit(s) of {product.name}. '
                    f'Only {product.stock_qty} in stock (you already have {existing_qty} in your cart).'
                ),
            },
            status=400,
        )

    cart[pid] = new_qty
    save_session_cart(request, cart)
    cart_data = build_cart_context(request)

    return JsonResponse(
        {
            'ok': True,
            'message': f'Added {product.name} to your cart.',
            'cart_item_count': cart_data['total_item_count'],
            'subtotal': str(cart_data['subtotal']),
        }
    )


@require_POST
def api_cart_update_view(request):
    if not request.user.is_authenticated:
        return JsonResponse(
            {'ok': False, 'login_required': True, 'login_url': reverse('store:login'), 'message': 'Please log in first.'},
            status=401,
        )
    payload, err = _parse_json_body(request)
    if err:
        return JsonResponse({'ok': False, 'message': err}, status=400)

    product_id = _parse_positive_int(payload.get('product_id'))
    quantity = _parse_non_negative_int(payload.get('quantity'))

    if product_id is None:
        return JsonResponse(
            {'ok': False, 'message': 'A valid product_id is required.'},
            status=400,
        )
    if quantity is None:
        return JsonResponse(
            {'ok': False, 'message': 'Quantity must be a non-negative integer.'},
            status=400,
        )

    cart = dict(get_session_cart(request))
    pid = str(product_id)

    if quantity == 0:
        cart.pop(pid, None)
        save_session_cart(request, cart)
        cart_data = build_cart_context(request)
        coupon_data = evaluate_session_coupon(request, cart_data['subtotal'])
        resp = {
            'ok': True,
            'message': 'Item removed from your cart.',
            'item_quantity': 0,
            'line_total': '0.00',
            'subtotal': str(cart_data['subtotal']),
            'cart_item_count': cart_data['total_item_count'],
            'coupon_code': coupon_data['coupon_code'],
            'discount_amount': f'{coupon_data["discount_amount"]:.2f}',
            'total_amount': f'{coupon_data["total_amount"]:.2f}',
        }
        if coupon_data['coupon_message']:
            resp['coupon_message'] = coupon_data['coupon_message']
        return JsonResponse(resp)

    try:
        product = Product.objects.get(pk=product_id, is_active=True)
    except Product.DoesNotExist:
        cart.pop(pid, None)
        save_session_cart(request, cart)
        return JsonResponse(
            {'ok': False, 'message': 'Product not found or unavailable.'},
            status=404,
        )

    if product.stock_qty == 0:
        return JsonResponse(
            {
                'ok': False,
                'message': f'{product.name} is currently out of stock.',
            },
            status=400,
        )

    clamped_qty = min(quantity, product.stock_qty)
    cart[pid] = clamped_qty
    save_session_cart(request, cart)
    cart_data = build_cart_context(request)
    coupon_data = evaluate_session_coupon(request, cart_data['subtotal'])
    line_total = product.price * clamped_qty

    if clamped_qty < quantity:
        msg = (
            f'Quantity for {product.name} adjusted to maximum available stock '
            f'({product.stock_qty}).'
        )
    else:
        msg = f'Updated quantity for {product.name}.'

    resp = {
        'ok': True,
        'message': msg,
        'item_quantity': clamped_qty,
        'line_total': str(line_total),
        'subtotal': str(cart_data['subtotal']),
        'cart_item_count': cart_data['total_item_count'],
        'coupon_code': coupon_data['coupon_code'],
        'discount_amount': f'{coupon_data["discount_amount"]:.2f}',
        'total_amount': f'{coupon_data["total_amount"]:.2f}',
    }
    if coupon_data['coupon_message']:
        resp['coupon_message'] = coupon_data['coupon_message']
    return JsonResponse(resp)


@require_POST
def api_cart_remove_view(request):
    if not request.user.is_authenticated:
        return JsonResponse(
            {'ok': False, 'login_required': True, 'login_url': reverse('store:login'), 'message': 'Please log in first.'},
            status=401,
        )
    payload, err = _parse_json_body(request)
    if err:
        return JsonResponse({'ok': False, 'message': err}, status=400)

    product_id = _parse_positive_int(payload.get('product_id'))
    if product_id is None:
        return JsonResponse(
            {'ok': False, 'message': 'A valid product_id is required.'},
            status=400,
        )

    cart = dict(get_session_cart(request))
    removed = cart.pop(str(product_id), None) is not None
    save_session_cart(request, cart)
    cart_data = build_cart_context(request)
    coupon_data = evaluate_session_coupon(request, cart_data['subtotal'])

    resp = {
        'ok': True,
        'message': 'Item removed from your cart.' if removed else 'Item was not in your cart.',
        'subtotal': str(cart_data['subtotal']),
        'cart_item_count': cart_data['total_item_count'],
        'coupon_code': coupon_data['coupon_code'],
        'discount_amount': f'{coupon_data["discount_amount"]:.2f}',
        'total_amount': f'{coupon_data["total_amount"]:.2f}',
    }
    if coupon_data['coupon_message']:
        resp['coupon_message'] = coupon_data['coupon_message']
    return JsonResponse(resp)
