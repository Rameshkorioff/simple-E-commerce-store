from django.conf import settings

from .cart import build_cart_context, get_session_coupon_code
from .models import Category, WishlistItem


def cart_summary(request):
    cart_data = build_cart_context(request)
    if request.user.is_authenticated:
        wishlist_count = WishlistItem.objects.filter(user=request.user).count()
    else:
        wishlist_count = 0

    return {
        'cart_item_count': cart_data['total_item_count'],
        'cart_subtotal': cart_data['subtotal'],
        'all_categories': Category.objects.all(),
        'wishlist_count': wishlist_count,
        'active_coupon_code': get_session_coupon_code(request),
        'site_base_url': settings.SITE_BASE_URL,
        'local_business': settings.LOCAL_BUSINESS,
    }


cart_context = cart_summary
