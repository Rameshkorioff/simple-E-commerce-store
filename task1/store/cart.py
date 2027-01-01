from decimal import Decimal

from .models import Coupon, Product

CART_SESSION_KEY = 'cart'
COUPON_SESSION_KEY = 'coupon_code'


def get_session_coupon_code(request) -> str:
    code = request.session.get(COUPON_SESSION_KEY, '')
    return code.strip().upper() if isinstance(code, str) else ''


def set_session_coupon_code(request, code: str) -> None:
    request.session[COUPON_SESSION_KEY] = code.strip().upper()
    request.session.modified = True


def clear_session_coupon_code(request) -> None:
    if COUPON_SESSION_KEY in request.session:
        del request.session[COUPON_SESSION_KEY]
        request.session.modified = True


def evaluate_session_coupon(request, subtotal: Decimal) -> dict:
    """
    Re-validate the coupon code stored in session against the live server subtotal.

    Auto-clears the session coupon if the cart is empty or the coupon is no
    longer valid (expired, inactive, limit reached, or below min_order_amount).
    """
    code = get_session_coupon_code(request)
    if not code:
        return {
            'coupon': None,
            'coupon_code': '',
            'discount_amount': Decimal('0.00'),
            'total_amount': subtotal,
            'coupon_message': '',
        }

    if subtotal <= Decimal('0.00'):
        clear_session_coupon_code(request)
        return {
            'coupon': None,
            'coupon_code': '',
            'discount_amount': Decimal('0.00'),
            'total_amount': subtotal,
            'coupon_message': '',
        }

    coupon = Coupon.objects.filter(code=code).first()
    if coupon is None:
        clear_session_coupon_code(request)
        return {
            'coupon': None,
            'coupon_code': '',
            'discount_amount': Decimal('0.00'),
            'total_amount': subtotal,
            'coupon_message': f'Coupon {code} is no longer available and was removed.',
        }

    is_valid, err_msg = coupon.is_valid(subtotal)
    if not is_valid:
        clear_session_coupon_code(request)
        return {
            'coupon': None,
            'coupon_code': '',
            'discount_amount': Decimal('0.00'),
            'total_amount': subtotal,
            'coupon_message': f'{err_msg} Coupon removed.',
        }

    discount = coupon.calculate_discount(subtotal)
    return {
        'coupon': coupon,
        'coupon_code': coupon.code,
        'discount_amount': discount,
        'total_amount': subtotal - discount,
        'coupon_message': '',
    }


def get_session_cart(request) -> dict:
    """Return the raw session cart dict mapping {str(product_id): int_quantity}."""
    raw = request.session.get(CART_SESSION_KEY, {})
    if not isinstance(raw, dict):
        return {}
    return raw


def save_session_cart(request, cart: dict) -> None:
    """Persist the cart dict back into Django's SQLite-backed session."""
    request.session[CART_SESSION_KEY] = cart
    request.session.modified = True


def clear_session_cart(request) -> None:
    """Remove all items from the session cart."""
    request.session[CART_SESSION_KEY] = {}
    request.session.modified = True


def build_cart_context(request) -> dict:
    """
    Resolve session cart keys against active Product rows in the database.

    - Auto-prunes deleted, inactive, non-numeric, or non-positive entries.
    - Computes line totals, subtotal, and total item count strictly on the
      server using Decimal arithmetic.
    - Flags items whose requested quantity exceeds current stock_qty.
    """
    cart = get_session_cart(request)
    if not cart:
        return {
            'items': [],
            'subtotal': Decimal('0.00'),
            'total_item_count': 0,
            'has_stock_issues': False,
        }

    cleaned_ids = {}
    pruned = False
    for pid_key, qty_val in list(cart.items()):
        try:
            pid = int(pid_key)
            qty = int(qty_val)
        except (TypeError, ValueError):
            pruned = True
            continue
        if pid <= 0 or qty <= 0:
            pruned = True
            continue
        cleaned_ids[str(pid)] = qty

    products = {
        p.id: p
        for p in Product.objects.select_related('category').filter(
            id__in=[int(pid) for pid in cleaned_ids.keys()],
            is_active=True,
        )
    }

    items = []
    valid_cart = {}
    subtotal = Decimal('0.00')
    total_item_count = 0
    has_stock_issues = False

    for pid_str, qty in cleaned_ids.items():
        product = products.get(int(pid_str))
        if product is None:
            pruned = True
            continue

        unit_price = product.price
        line_total = unit_price * qty
        subtotal += line_total
        total_item_count += qty
        valid_cart[pid_str] = qty

        stock_warning = None
        if product.stock_qty == 0:
            stock_warning = f'{product.name} is currently out of stock.'
            has_stock_issues = True
        elif qty > product.stock_qty:
            stock_warning = (
                f'Only {product.stock_qty} unit(s) of {product.name} are available '
                f'(you have {qty} in your cart).'
            )
            has_stock_issues = True

        items.append(
            {
                'product': product,
                'product_id': product.id,
                'unit_price': unit_price,
                'quantity': qty,
                'stock_qty': product.stock_qty,
                'line_total': line_total,
                'stock_warning': stock_warning,
            }
        )

    if pruned or valid_cart != cart:
        save_session_cart(request, valid_cart)

    return {
        'items': items,
        'subtotal': subtotal,
        'total_item_count': total_item_count,
        'has_stock_issues': has_stock_issues,
    }
