from django.conf import settings
from django.http import HttpResponse
from django.urls import reverse

from .models import Category, Product


def robots_txt_view(request):
    base = settings.SITE_BASE_URL
    lines = [
        'User-agent: *',
        'Allow: /login/',
        'Allow: /register/',
        'Disallow: /admin/',
        'Disallow: /cart/',
        'Disallow: /checkout/',
        'Disallow: /orders/',
        'Disallow: /wishlist/',
        'Disallow: /api/',
        f'Sitemap: {base}/sitemap.xml',
    ]
    return HttpResponse('\n'.join(lines) + '\n', content_type='text/plain; charset=utf-8')


def sitemap_xml_view(request):
    base = settings.SITE_BASE_URL
    urls = [
        (f'{base}{reverse("store:login")}', '0.6', 'monthly'),
        (f'{base}{reverse("store:register")}', '0.6', 'monthly'),
        (f'{base}{reverse("store:product_list")}', '1.0', 'daily'),
    ]
    for product in Product.objects.filter(is_active=True).only('slug', 'updated_at'):
        urls.append(
            (f'{base}{reverse("store:product_detail", kwargs={"slug": product.slug})}', '0.8', 'weekly')
        )

    entries = []
    for loc, priority, freq in urls:
        entries.append(
            f'  <url>\n'
            f'    <loc>{loc}</loc>\n'
            f'    <changefreq>{freq}</changefreq>\n'
            f'    <priority>{priority}</priority>\n'
            f'  </url>'
        )

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + '\n'.join(entries)
        + '\n</urlset>\n'
    )
    return HttpResponse(xml, content_type='application/xml; charset=utf-8')


def llms_txt_view(request):
    base = settings.SITE_BASE_URL
    categories = ', '.join(Category.objects.values_list('name', flat=True))
    product_lines = [
        f'- [{p.name}]({base}{reverse("store:product_detail", kwargs={"slug": p.slug})}): '
        f'${p.price} — {p.description[:140]}'
        for p in Product.objects.filter(is_active=True).select_related('category')
    ]
    content = (
        '# VoltGear — Tech Accessories Store\n\n'
        '> Modern full-stack e-commerce storefront offering curated tech accessories '
        'built with Django, SQLite, HTML5, CSS3, and vanilla JavaScript.\n\n'
        f'## Categories\n{categories}\n\n'
        '## Key Pages\n'
        f'- [Login]({base}/login/)\n'
        f'- [Register]({base}/register/)\n'
        f'- [Shop Catalog]({base}/)\n\n'
        '## Active Products\n'
        + '\n'.join(product_lines)
        + '\n'
    )
    return HttpResponse(content, content_type='text/plain; charset=utf-8')
