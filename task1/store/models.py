import uuid
from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.templatetags.static import static
from django.utils import timezone
from django.utils.text import slugify


class Category(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Categories'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Product(models.Model):
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='products',
    )
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock_qty = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    image_url = models.URLField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at', 'name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    @property
    def in_stock(self):
        return self.stock_qty > 0

    @property
    def display_image(self):
        if self.image:
            return self.image.url
        if self.image_url:
            return self.image_url
        img_dir = settings.BASE_DIR / 'static' / 'images' / 'products'
        for ext in ('.jpg', '.jpeg', '.png', '.webp'):
            if (img_dir / f'{self.slug}{ext}').exists():
                return static(f'images/products/{self.slug}{ext}')
        primary_svg = img_dir / f'{self.slug}-1.svg'
        if primary_svg.exists():
            return static(f'images/products/{self.slug}-1.svg')
        local_svg = img_dir / f'{self.slug}.svg'
        if local_svg.exists():
            return static(f'images/products/{self.slug}.svg')
        return static('images/products/placeholder.svg')

    @property
    def gallery_images(self):
        images = []
        if self.image:
            images.append(
                {
                    'url': self.image.url,
                    'label': 'Photo',
                    'alt': f'{self.name} uploaded photo',
                }
            )
        img_dir = settings.BASE_DIR / 'static' / 'images' / 'products'
        has_real_photo = False
        for ext in ('.jpg', '.jpeg', '.png', '.webp'):
            if (img_dir / f'{self.slug}{ext}').exists():
                images.append(
                    {
                        'url': static(f'images/products/{self.slug}{ext}'),
                        'label': 'Product',
                        'alt': f'{self.name} product photograph',
                    }
                )
                has_real_photo = True
                break

        labels = [
            (1, 'Overview', f'{self.name} — main product showcase'),
            (2, 'Key Specs', f'{self.name} — key specifications and features infographic'),
            (3, 'In the Box', f'{self.name} — package contents and warranty details'),
            (4, 'Highlights', f'{self.name} — build quality and everyday highlights'),
        ]
        for idx, label, alt in labels:
            if idx == 1 and has_real_photo:
                continue
            filename = f'{self.slug}-{idx}.svg'
            if (img_dir / filename).exists():
                images.append(
                    {
                        'url': static(f'images/products/{filename}'),
                        'label': label,
                        'alt': alt,
                    }
                )
        if not images:
            images.append(
                {
                    'url': self.display_image,
                    'label': 'Overview',
                    'alt': self.name,
                }
            )
        return images

    @property
    def average_rating(self):
        if hasattr(self, 'avg_rating'):
            return round(float(self.avg_rating), 1) if self.avg_rating is not None else None
        agg = self.reviews.aggregate(avg=models.Avg('rating'))['avg']
        return round(float(agg), 1) if agg is not None else None

    @property
    def review_count(self):
        if hasattr(self, 'num_reviews'):
            return self.num_reviews
        return self.reviews.count()


class Coupon(models.Model):
    DISCOUNT_TYPE_CHOICES = [
        ('PERCENT', 'Percentage'),
        ('FIXED', 'Fixed Amount'),
    ]

    code = models.CharField(max_length=32, unique=True)
    discount_type = models.CharField(max_length=10, choices=DISCOUNT_TYPE_CHOICES)
    discount_value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    min_order_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    max_discount_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    valid_from = models.DateTimeField(null=True, blank=True)
    valid_until = models.DateTimeField(null=True, blank=True)
    usage_limit = models.PositiveIntegerField(null=True, blank=True)
    times_used = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.code

    def is_valid(self, subtotal):
        subtotal = Decimal(str(subtotal))
        now = timezone.now()
        if not self.is_active:
            return False, f'Coupon {self.code} is no longer active.'
        if self.valid_from and now < self.valid_from:
            return False, f'Coupon {self.code} is not valid yet.'
        if self.valid_until and now > self.valid_until:
            return False, f'Coupon {self.code} has expired.'
        if self.usage_limit is not None and self.times_used >= self.usage_limit:
            return False, f'Coupon {self.code} has reached its usage limit.'
        if subtotal < self.min_order_amount:
            return (
                False,
                f'Coupon {self.code} requires a minimum order of ${self.min_order_amount:.2f}.',
            )
        return True, ''

    def calculate_discount(self, subtotal):
        subtotal = Decimal(str(subtotal))
        if subtotal <= Decimal('0.00'):
            return Decimal('0.00')
        if self.discount_type == 'PERCENT':
            raw = (subtotal * self.discount_value) / Decimal('100')
            discount = raw.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            if self.max_discount_amount is not None:
                discount = min(discount, self.max_discount_amount)
        else:
            discount = self.discount_value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        return min(discount, subtotal)


class Order(models.Model):
    PAYMENT_METHOD_CHOICES = [
        ('COD', 'Cash on Delivery'),
        ('MOCK_CARD', 'Mock Card Payment'),
    ]

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Processing', 'Processing'),
        ('Shipped', 'Shipped'),
        ('Delivered', 'Delivered'),
        ('Cancelled', 'Cancelled'),
    ]

    order_number = models.CharField(max_length=12, unique=True, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='orders',
    )
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=30)
    shipping_address = models.TextField()
    city = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
    )
    coupon = models.ForeignKey(
        Coupon,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='orders',
    )
    coupon_code_snapshot = models.CharField(max_length=32, blank=True, default='')
    subtotal_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    discount_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Pending',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = f'ORD-{uuid.uuid4().hex[:8].upper()}'
        super().save(*args, **kwargs)

    def __str__(self):
        return self.order_number


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items',
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
    )
    product_name_snapshot = models.CharField(max_length=200)
    quantity = models.PositiveIntegerField()
    price_at_purchase = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f'{self.quantity} x {self.product_name_snapshot}'

    @property
    def line_total(self):
        return self.quantity * self.price_at_purchase


class WishlistItem(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='wishlist_items',
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='wishlisted_by',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'product'],
                name='unique_user_wishlist_item',
            ),
        ]

    def __str__(self):
        return f'{self.user.username} — {self.product.name}'


class Review(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='reviews',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reviews',
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    title = models.CharField(max_length=120, blank=True, default='')
    comment = models.TextField()
    is_verified_purchase = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['product', 'user'],
                name='unique_product_user_review',
            ),
        ]

    def __str__(self):
        return f'{self.product.name} ({self.rating}/5) by {self.user.username}'
