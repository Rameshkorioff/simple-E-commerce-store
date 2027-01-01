# VoltGear — Tech Accessories E-Commerce Store

A full-stack e-commerce web application built with **Django**, **SQLite**, **Django Admin**, and **vanilla HTML5/CSS3/JavaScript**. Designed as a clean, mobile-first storefront for tech accessories with session-backed shopping carts, live search/filtering, atomic order processing, and user order history.

## Features

- **Product Catalog**: Browse by category (`Audio`, `Keyboards & Mice`, `Desk Setup`, `Cables & Power`), live debounced keyword search, and price/newest sorting powered by `/api/products/`.
- **Product Details**: High-contrast product view with live stock badges (`In Stock`, `Only X left`, `Out of Stock`), stock-capped quantity stepper, and related products.
- **Persistent Shopping Cart**: SQLite session-backed cart (`request.session['cart']`) that persists for guests across login/registration redirects, with live AJAX add/update/remove endpoints and server-side `Decimal` pricing.
- **Atomic Checkout & Order Processing**: Login-protected checkout wrapped in `transaction.atomic()` with conditional stock decrement (`F('stock_qty') - qty`), rollback on insufficient stock, price/name snapshotting in `OrderItem`, and simulated `MOCK_CARD` / `COD` payment options.
- **Order Confirmation & History**: Owner-only confirmation receipts (`404` for other users) and newest-first order history with expandable item breakdowns.
- **Authentication**: User registration with password hashing and case-insensitive unique email validation, login via **username or email**, and POST-only CSRF-protected logout.
- **Django Admin**: Branded management console with inline order items, quick stock/price editing, and order status updates.
- **Admin**: Branded management console with inline order items, quick stock/price editing, and order status updates.
- **Coupon Codes**: Percent and fixed-amount discount codes with minimum order amounts, expiry windows, usage limits, and atomic checkout redemption (demo codes: `SAVE10`, `FLAT15`, `EXPIRED20`).
- **User Wishlist**: Save favorite accessories across the catalog, toggle with live heart buttons and navbar counter, and move items directly to the cart.
- **Product Star Reviews**: Interactive 1–5 star ratings, star distribution breakdown, one review per user (editable/deletable), and automatic **Verified Purchase** badges.
- **Offline-Ready Visuals**: Idempotent `seed_products` command generates crisp local SVG product illustrations directly in `static/images/products/`.

## Tech Stack

- **Backend**: Python 3.12, Django, SQLite
- **Admin**: Django Admin
- **Frontend**: HTML5, Custom CSS3 (Grid/Flexbox, mobile-first), Vanilla JavaScript (`fetch` + CSRF)

## Folder Structure

```text
ecommerce_store/
├── config/
│   ├── __init__.py
│   ├── asgi.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── store/
│   ├── management/
│   │   ├── __init__.py
│   │   └── commands/
│   │       ├── __init__.py
│   │       └── seed_products.py
│   ├── migrations/
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── cart.py
│   ├── context_processors.py
│   ├── forms.py
│   ├── models.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── templates/
│   ├── base.html
│   └── store/
│       ├── cart.html
│       ├── checkout.html
│       ├── login.html
│       ├── order_confirmation.html
│       ├── order_history.html
│       ├── product_detail.html
│       ├── product_list.html
│       └── register.html
├── static/
│   ├── css/
│   │   └── styles.css
│   ├── images/
│   │   └── products/
│   └── js/
│       └── main.js
├── media/
│   └── products/
├── .gitignore
├── manage.py
├── README.md
└── requirements.txt
```

## Local Setup

### Windows (PowerShell)
```powershell
cd ecommerce_store
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_products
python manage.py createsuperuser
python manage.py runserver
```

### macOS / Linux
```bash
cd ecommerce_store
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_products
python manage.py createsuperuser
python manage.py runserver
```

Open `http://127.0.0.1:8000/` in your browser.

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `DJANGO_SECRET_KEY` | Local dev insecure key | Secret key for cryptographic signing (set a strong value in production). |
| `DJANGO_DEBUG` | `True` | Enables debug mode and local media serving when `True`. |
| `DJANGO_ALLOWED_HOSTS` | `127.0.0.1,localhost` | Comma-separated list of allowed hostnames. |

## Routes & JSON APIs

### Page Routes
| Route | Name | Auth | Description |
|---|---|---|---|
| `/` | `store:product_list` | Public | Catalog with search, category filter & sort |
| `/product/<slug>/` | `store:product_detail` | Public | Product details, stock badge & related items |
| `/cart/` | `store:cart` | Public | Session cart with live steppers, coupon box & stock warnings |
| `/wishlist/` | `store:wishlist` | Login | Saved wishlist items with Move to Cart & Remove |
| `/products/<slug>/reviews/` | `store:review_submit` | POST (Login) | Create or update the user's review for a product |
| `/reviews/<id>/delete/` | `store:review_delete` | POST (Owner) | Delete the user's own review |
| `/checkout/` | `store:checkout` | Login | Atomic checkout & shipping/payment form |
| `/orders/confirmation/<order_number>/` | `store:order_confirmation` | Owner | Order confirmation receipt |
| `/orders/` | `store:order_history` | Login | Past orders with item breakdowns |
| `/register/` | `store:register` | Public | Create a new user account |
| `/login/` | `store:login` | Public | Sign in with username or email |
| `/logout/` | `store:logout` | POST | CSRF-protected logout |
| `/admin/` | `admin:index` | Staff | Branded Django Admin dashboard |

### JSON API Endpoints
| Endpoint | Method | Payload / Query | Response |
|---|---|---|---|
| `/api/products/` | `GET` | `?q=&category=&sort=` | `{ ok, query, category, sort, count, products[] }` |
| `/api/cart/add/` | `POST` | `{ product_id, quantity }` | `{ ok, message, cart_item_count, subtotal }` |
| `/api/cart/update/` | `POST` | `{ product_id, quantity }` | `{ ok, message, item_quantity, line_total, subtotal, cart_item_count }` |
| `/api/cart/remove/` | `POST` | `{ product_id }` | `{ ok, message, subtotal, cart_item_count, coupon_code, discount_amount, total_amount }` |
| `/api/coupon/apply/` | `POST` | `{ code }` | `{ ok, message, coupon_code, subtotal, discount_amount, total_amount }` |
| `/api/coupon/remove/` | `POST` | `{}` | `{ ok, message, coupon_code, subtotal, discount_amount, total_amount }` |
| `/api/wishlist/toggle/` | `POST` | `{ product_id }` | `{ ok, wishlisted, wishlist_count, message }` (`401` if guest) |

## Demo Coupons

| Code | Type | Discount | Rules |
|---|---|---|---|
| `SAVE10` | Percent | `10% off` | Active, no minimum order |
| `FLAT15` | Fixed | `$15.00 off` | Active, `$60.00` minimum, usage limit `50` |
| `EXPIRED20` | Percent | `20% off` | Expired (for testing rejection handling) |

## Running Tests

```bash
python manage.py test
```

## End-to-End Demo Walkthrough

1. **Admin Management**: Visit `/admin/`, log in with your superuser account, inspect the 4 seeded categories and 12 products, and try adjusting `stock_qty` or `price`.
2. **Guest Browsing & Cart**: Open `/`, search for `Charger`, filter by `Desk Setup`, inspect the low-stock **Luma Monitor Light Bar** (`stock_qty=2`) and out-of-stock **Aero Buds Pro Earbuds** (`stock_qty=0`), and add available items to the cart.
3. **Auth & Persistent Cart**: Click **Proceed to Checkout**, register a new account (or log in via email), and confirm your cart items stay intact.
4. **Checkout & Order History**: Complete shipping details, select `COD` or `MOCK_CARD` (simulated demo), place the order, view the confirmation receipt, and verify stock decremented in `/admin/store/product/` and the order appears in `/orders/`.
