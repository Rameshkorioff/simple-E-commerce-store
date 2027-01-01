from django.urls import path

from . import views

app_name = 'store'

urlpatterns = [
    path('', views.product_list_view, name='product_list'),
    path('product/<slug:slug>/', views.product_detail_view, name='product_detail'),
    path(
        'products/<slug:slug>/reviews/',
        views.review_submit_view,
        name='review_submit',
    ),
    path(
        'reviews/<int:review_id>/delete/',
        views.review_delete_view,
        name='review_delete',
    ),
    path('wishlist/', views.wishlist_view, name='wishlist'),
    path('cart/', views.cart_view, name='cart'),
    path('checkout/', views.checkout_view, name='checkout'),
    path(
        'orders/confirmation/<str:order_number>/',
        views.order_confirmation_view,
        name='order_confirmation',
    ),
    path('orders/', views.order_history_view, name='order_history'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('api/products/', views.api_products_view, name='api_products'),
    path('api/cart/add/', views.api_cart_add_view, name='api_cart_add'),
    path('api/cart/update/', views.api_cart_update_view, name='api_cart_update'),
    path('api/cart/remove/', views.api_cart_remove_view, name='api_cart_remove'),
    path('api/coupon/apply/', views.api_coupon_apply_view, name='api_coupon_apply'),
    path('api/coupon/remove/', views.api_coupon_remove_view, name='api_coupon_remove'),
    path('api/wishlist/toggle/', views.api_wishlist_toggle_view, name='api_wishlist_toggle'),
]
