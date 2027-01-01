from django.contrib import admin

from .models import Category, Coupon, Order, OrderItem, Product, Review, WishlistItem

admin.site.site_header = 'Tech Accessories Store Admin'
admin.site.site_title = 'Tech Accessories Admin'
admin.site.index_title = 'Store Management'


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name',)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'stock_qty', 'is_active', 'created_at')
    list_filter = ('category', 'is_active')
    search_fields = ('name', 'description')
    list_editable = ('price', 'stock_qty', 'is_active')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = (
        'code',
        'discount_type',
        'discount_value',
        'min_order_amount',
        'times_used',
        'usage_limit',
        'valid_until',
        'is_active',
    )
    list_filter = ('discount_type', 'is_active')
    search_fields = ('code',)
    list_editable = ('is_active',)


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    readonly_fields = (
        'product',
        'product_name_snapshot',
        'quantity',
        'price_at_purchase',
        'line_total',
    )


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    inlines = [OrderItemInline]
    list_display = (
        'order_number',
        'user',
        'full_name',
        'coupon_code_snapshot',
        'discount_amount',
        'total_amount',
        'payment_method',
        'status',
        'created_at',
    )
    list_filter = ('status', 'payment_method', 'created_at')
    search_fields = ('order_number', 'user__username', 'email', 'full_name')
    list_editable = ('status',)
    readonly_fields = (
        'order_number',
        'user',
        'coupon',
        'coupon_code_snapshot',
        'subtotal_amount',
        'discount_amount',
        'total_amount',
        'created_at',
    )


@admin.register(WishlistItem)
class WishlistItemAdmin(admin.ModelAdmin):
    list_display = ('user', 'product', 'created_at')
    search_fields = ('user__username', 'product__name')


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('product', 'user', 'rating', 'is_verified_purchase', 'created_at')
    list_filter = ('rating', 'is_verified_purchase', 'created_at')
    search_fields = ('product__name', 'user__username', 'title', 'comment')
