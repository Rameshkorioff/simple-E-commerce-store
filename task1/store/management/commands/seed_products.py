from datetime import timedelta
from decimal import Decimal
from html import escape
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.text import slugify

from store.models import Category, Coupon, Product

CATEGORIES = [
    'Audio',
    'Keyboards & Mice',
    'Desk Setup',
    'Cables & Power',
]

PRODUCTS = [
    # Audio (3)
    {
        'category': 'Audio',
        'name': 'VoltGear Studio ANC Headphones',
        'price': Decimal('179.00'),
        'stock_qty': 18,
        'accent': '#0284c7',
        'bg': '#e0f2fe',
        'icon': 'headphones',
        'highlights': ['40h Battery', 'Hybrid ANC', 'BT 5.3'],
        'specs': [
            ('Driver Size', '40mm Neodymium'),
            ('Noise Control', 'Hybrid ANC (-38dB)'),
            ('Battery Life', 'Up to 40 Hours'),
            ('Charging', 'USB-C Fast Charge'),
        ],
        'box_items': [
            'VoltGear Studio ANC Headphones',
            'Hard-Shell Travel Case',
            'USB-C Charging Cable (1m)',
            '3.5mm Aux Audio Cable',
        ],
        'warranty': '12-Month VoltGear Warranty',
        'description': (
            'Closed-back wireless headphones with hybrid active noise cancellation, '
            '40-hour battery life, multipoint Bluetooth 5.3, and plush memory-foam cushions.'
        ),
    },
    {
        'category': 'Audio',
        'name': 'Pulse Mini Bluetooth Speaker',
        'price': Decimal('69.00'),
        'stock_qty': 25,
        'accent': '#0ea5e9',
        'bg': '#e0f2fe',
        'icon': 'speaker',
        'highlights': ['IPX6 Rated', '14h Playtime', '360° Sound'],
        'specs': [
            ('Output Power', '16W RMS Acoustic'),
            ('Water Rating', 'IPX6 Splashproof'),
            ('Playtime', 'Up to 14 Hours'),
            ('Weight', '410g Anodized Body'),
        ],
        'box_items': [
            'Pulse Mini Bluetooth Speaker',
            'USB-C Charging Cable',
            'Braided Carry Lanyard',
            'Quick Start Guide',
        ],
        'warranty': '12-Month VoltGear Warranty',
        'description': (
            'Pocket-sized aluminum speaker engineered for clear vocals and punchy bass. '
            'Features IPX6 water resistance and 14 hours of USB-C rechargeable playback.'
        ),
    },
    {
        'category': 'Audio',
        'name': 'Aero Buds Pro Earbuds',
        'price': Decimal('129.00'),
        'stock_qty': 0,  # Exactly 1 Out-of-Stock item for demo
        'accent': '#0369a1',
        'bg': '#f0f9ff',
        'icon': 'earbuds',
        'highlights': ['Low Latency', 'Dual Mic ENC', 'Wireless Case'],
        'specs': [
            ('Connectivity', 'Bluetooth 5.3'),
            ('Total Battery', '30 Hours w/ Case'),
            ('Microphones', 'Dual Beamforming'),
            ('Sweat Rating', 'IPX5 Workout Ready'),
        ],
        'box_items': [
            'Aero Buds Pro Earbuds (L/R)',
            'Wireless Charging Case',
            '3 Pairs Silicone Ear Tips',
            'USB-C Cable & Guide',
        ],
        'warranty': '12-Month VoltGear Warranty',
        'description': (
            'True wireless earbuds with low-latency gaming mode, dual-beamforming microphones '
            'for crisp calls, and a compact wireless-charging case.'
        ),
    },
    # Keyboards & Mice (3)
    {
        'category': 'Keyboards & Mice',
        'name': 'ByteBoard 75% Mechanical Keyboard',
        'price': Decimal('139.00'),
        'stock_qty': 12,
        'accent': '#4f46e5',
        'bg': '#eef2ff',
        'icon': 'keyboard',
        'highlights': ['Hot-Swap', 'PBT Keycaps', 'Rotary Knob'],
        'specs': [
            ('Layout', '75% Compact (82 Keys)'),
            ('Mount Style', 'Silicone Gasket Mount'),
            ('Connectivity', '2.4GHz / BT 5.1 / USB-C'),
            ('Keycaps', 'Double-Shot PBT'),
        ],
        'box_items': [
            'ByteBoard 75% Keyboard',
            'Coiled USB-C Data Cable',
            'Keycap & Switch Puller',
            '3 Extra Tactile Switches',
        ],
        'warranty': '24-Month Switch Warranty',
        'description': (
            'Gasket-mounted 75% wireless mechanical keyboard with hot-swappable tactile switches, '
            'PBT double-shot keycaps, and a rotary aluminum volume knob.'
        ),
    },
    {
        'category': 'Keyboards & Mice',
        'name': 'Glide Ergo Wireless Mouse',
        'price': Decimal('64.00'),
        'stock_qty': 20,
        'accent': '#6366f1',
        'bg': '#eef2ff',
        'icon': 'mouse',
        'highlights': ['4000 DPI', 'Silent Clicks', '3 Devices'],
        'specs': [
            ('Sensor', '4000 DPI Optical'),
            ('Multi-Host', 'Up to 3 Devices'),
            ('Battery Life', '70 Days / Charge'),
            ('Shape', 'Contoured Right-Hand'),
        ],
        'box_items': [
            'Glide Ergo Wireless Mouse',
            'USB-A 2.4GHz Receiver',
            'USB-C Charging Cable',
            'User Manual',
        ],
        'warranty': '12-Month VoltGear Warranty',
        'description': (
            'Ergonomic sculpted mouse with silent clicks, 4000 DPI optical tracking, '
            'mag-speed scroll wheel, and seamless switching across three devices.'
        ),
    },
    {
        'category': 'Keyboards & Mice',
        'name': 'Silent Keycap & Switch Care Kit',
        'price': Decimal('28.00'),
        'stock_qty': 32,
        'accent': '#4338ca',
        'bg': '#e0e7ff',
        'icon': 'keyboard',
        'highlights': ['Wire Puller', 'Switch Opener', '120 O-Rings'],
        'specs': [
            ('Compatibility', 'MX-Style Switches'),
            ('Dampeners', '120 Silicone O-Rings'),
            ('Brush', 'Anti-Static Soft Bristle'),
            ('Case', 'Zippered Organizer'),
        ],
        'box_items': [
            'Dual Wire Keycap Puller',
            'Aluminum Switch Opener',
            '120 Silicone O-Rings',
            'Anti-Static Dust Brush',
        ],
        'warranty': '12-Month VoltGear Warranty',
        'description': (
            'Complete desk maintenance bundle including a wire keycap puller, switch opener, '
            'silicone dampening rings, and soft anti-static dusting brush.'
        ),
    },
    # Desk Setup (3)
    {
        'category': 'Desk Setup',
        'name': 'Apex Aluminum Laptop Stand',
        'price': Decimal('49.00'),
        'stock_qty': 22,
        'accent': '#334155',
        'bg': '#f1f5f9',
        'icon': 'stand',
        'highlights': ['CNC Alloy', '11–16" Fit', 'Airflow'],
        'specs': [
            ('Material', 'Anodized Aluminum'),
            ('Laptop Size', '11" to 16" Laptops'),
            ('Max Load', '10 kg Supported'),
            ('Pads', 'Anti-Slip Silicone'),
        ],
        'box_items': [
            'Apex Aluminum Laptop Stand',
            'Hex Adjustment Wrench',
            'Spare Silicone Grip Pads',
            'Setup Card',
        ],
        'warranty': '24-Month Structural Warranty',
        'description': (
            'CNC-milled anodized aluminum riser that elevates 11–16" laptops to eye level '
            'for healthier posture and passive thermal airflow.'
        ),
    },
    {
        'category': 'Desk Setup',
        'name': 'Merino Felt Desk Mat',
        'price': Decimal('38.00'),
        'stock_qty': 28,
        'accent': '#475569',
        'bg': '#f1f5f9',
        'icon': 'mat',
        'highlights': ['90 × 40 cm', 'Wool Blend', 'Non-Slip'],
        'specs': [
            ('Dimensions', '90 × 40 × 0.4 cm'),
            ('Top Surface', 'Merino Wool Blend'),
            ('Base Layer', 'Natural Anti-Slip Felt'),
            ('Edges', 'Precision Cut Finish'),
        ],
        'box_items': [
            'Merino Felt Desk Mat (90×40)',
            'Reusable Felt Wrap Strap',
            'Care & Cleaning Card',
            'Recyclable Tube Sleeve',
        ],
        'warranty': '12-Month VoltGear Warranty',
        'description': (
            'Full-width 90 × 40 cm wool-felt desk pad that cushions wrists, dampens keyboard '
            'acoustics, and frames your entire workspace cleanly.'
        ),
    },
    {
        'category': 'Desk Setup',
        'name': 'Luma Monitor Light Bar',
        'price': Decimal('74.00'),
        'stock_qty': 2,  # Low-stock item for demo
        'accent': '#d97706',
        'bg': '#fffbeb',
        'icon': 'light',
        'highlights': ['Zero Glare', 'Wireless Puck', '2700K–6500K'],
        'specs': [
            ('Color Temp', '2700K to 6500K'),
            ('Color Index', 'CRI 95+ True Tone'),
            ('Monitor Fit', 'Flat & Curved (1–5cm)'),
            ('Control', 'Wireless Rotary Puck'),
        ],
        'box_items': [
            'Luma Monitor Light Bar',
            'Weighted Counterbalance Clip',
            'Wireless Dimmer Puck',
            'USB-C Power Cable (1.5m)',
        ],
        'warranty': '12-Month VoltGear Warranty',
        'description': (
            'Zero-glare asymmetrical LED light bar with wireless brightness/warmth puck '
            'that clips onto flat or curved monitors to reduce late-night eye strain.'
        ),
    },
    # Cables & Power (3)
    {
        'category': 'Cables & Power',
        'name': 'VoltGaN 100W 3-Port Charger',
        'price': Decimal('59.00'),
        'stock_qty': 30,
        'accent': '#059669',
        'bg': '#ecfdf5',
        'icon': 'charger',
        'highlights': ['100W GaN', '3 Ports', 'Foldable Plug'],
        'specs': [
            ('Max Output', '100W USB-C PD 3.0'),
            ('Ports', '2× USB-C + 1× USB-A'),
            ('Technology', 'GaN III Cool-Run'),
            ('Safety', 'Over-Temp & Surge'),
        ],
        'box_items': [
            'VoltGaN 100W 3-Port Charger',
            'Microfiber Travel Pouch',
            'Power Allocation Chart',
            'Safety & Warranty Card',
        ],
        'warranty': '24-Month VoltGear Warranty',
        'description': (
            'Ultra-compact GaN wall adapter featuring two USB-C PD ports and one USB-A port '
            'to fast-charge a laptop, tablet, and phone simultaneously.'
        ),
    },
    {
        'category': 'Cables & Power',
        'name': 'Braided USB-C 240W Cable (2m)',
        'price': Decimal('22.00'),
        'stock_qty': 45,
        'accent': '#0d9488',
        'bg': '#f0fdfa',
        'icon': 'cable',
        'highlights': ['240W EPR', '2m Length', 'E-Marker'],
        'specs': [
            ('Power Rating', '240W (48V / 5A EPR)'),
            ('Data Speed', 'USB 2.0 (480 Mbps)'),
            ('Jacket', 'Double-Braided Nylon'),
            ('Bend Lifespan', '30,000+ Bend Cycles'),
        ],
        'box_items': [
            'Braided USB-C 240W Cable (2m)',
            'Silicone Cable Organizer Tie',
            'Connector Care Card',
            'Warranty Slip',
        ],
        'warranty': '24-Month Cable Warranty',
        'description': (
            'Reinforced nylon-braided USB-C to USB-C cable with E-Marker chip supporting '
            'up to 240W Power Delivery and 480 Mbps data sync.'
        ),
    },
    {
        'category': 'Cables & Power',
        'name': 'ChargeCore 20K Power Bank',
        'price': Decimal('84.00'),
        'stock_qty': 14,
        'accent': '#0f766e',
        'bg': '#ccfbf1',
        'icon': 'powerbank',
        'highlights': ['20,000 mAh', '65W PD', 'Airline Safe'],
        'specs': [
            ('Capacity', '20,000 mAh (74Wh)'),
            ('USB-C Output', '65W Laptop Charging'),
            ('Display', 'Digital LED Percent'),
            ('Pass-Through', 'Supported'),
        ],
        'box_items': [
            'ChargeCore 20K Power Bank',
            'USB-C to USB-C Cable (0.5m)',
            'Mesh Travel Sleeve',
            'User Guide',
        ],
        'warranty': '12-Month VoltGear Warranty',
        'description': (
            'Airline-safe 20,000 mAh portable battery with 65W USB-C output, LED percentage '
            'readout, and pass-through charging for travel and commutes.'
        ),
    },
]

ICON_PATHS = {
    'headphones': (
        '<path d="M180 235v-35a120 120 0 0 1 240 0v35" stroke="{a}" stroke-width="16" stroke-linecap="round" fill="none"/>'
        '<rect x="160" y="218" width="46" height="86" rx="18" fill="{a}"/>'
        '<rect x="394" y="218" width="46" height="86" rx="18" fill="{a}"/>'
    ),
    'speaker': (
        '<rect x="200" y="108" width="200" height="220" rx="28" fill="none" stroke="{a}" stroke-width="14"/>'
        '<circle cx="300" cy="175" r="24" fill="{a}"/>'
        '<circle cx="300" cy="258" r="46" fill="none" stroke="{a}" stroke-width="14"/>'
        '<circle cx="300" cy="258" r="18" fill="{a}"/>'
    ),
    'earbuds': (
        '<path d="M225 145a38 38 0 0 1 38 38v45a28 28 0 0 1-56 0v-45a38 38 0 0 1 18-32z" fill="{a}"/>'
        '<rect x="225" y="220" width="22" height="72" rx="11" fill="{a}"/>'
        '<path d="M375 145a38 38 0 0 0-38 38v45a28 28 0 0 0 56 0v-45a38 38 0 0 0-18-32z" fill="{a}"/>'
        '<rect x="353" y="220" width="22" height="72" rx="11" fill="{a}"/>'
    ),
    'keyboard': (
        '<rect x="135" y="148" width="330" height="145" rx="20" fill="none" stroke="{a}" stroke-width="14"/>'
        '<g fill="{a}">'
        '<rect x="165" y="178" width="32" height="24" rx="5"/>'
        '<rect x="209" y="178" width="32" height="24" rx="5"/>'
        '<rect x="253" y="178" width="32" height="24" rx="5"/>'
        '<rect x="297" y="178" width="32" height="24" rx="5"/>'
        '<rect x="341" y="178" width="32" height="24" rx="5"/>'
        '<rect x="385" y="178" width="50" height="24" rx="5"/>'
        '<rect x="165" y="214" width="50" height="24" rx="5"/>'
        '<rect x="227" y="214" width="32" height="24" rx="5"/>'
        '<rect x="271" y="214" width="32" height="24" rx="5"/>'
        '<rect x="315" y="214" width="32" height="24" rx="5"/>'
        '<rect x="359" y="214" width="76" height="24" rx="5"/>'
        '<rect x="205" y="250" width="190" height="20" rx="6"/>'
        '</g>'
    ),
    'mouse': (
        '<rect x="230" y="102" width="140" height="232" rx="70" fill="none" stroke="{a}" stroke-width="14"/>'
        '<line x1="300" y1="104" x2="300" y2="195" stroke="{a}" stroke-width="12"/>'
        '<rect x="288" y="142" width="24" height="44" rx="12" fill="{a}"/>'
    ),
    'stand': (
        '<path d="M165 268l135-95 135 95" fill="none" stroke="{a}" stroke-width="16" stroke-linecap="round" stroke-linejoin="round"/>'
        '<line x1="150" y1="298" x2="450" y2="298" stroke="{a}" stroke-width="16" stroke-linecap="round"/>'
        '<line x1="210" y1="205" x2="390" y2="205" stroke="{a}" stroke-width="12" stroke-linecap="round"/>'
    ),
    'mat': (
        '<rect x="120" y="138" width="360" height="175" rx="18" fill="{a}" opacity="0.18"/>'
        '<rect x="120" y="138" width="360" height="175" rx="18" fill="none" stroke="{a}" stroke-width="14"/>'
        '<line x1="160" y1="225" x2="440" y2="225" stroke="{a}" stroke-width="8" stroke-dasharray="14 14" stroke-linecap="round"/>'
    ),
    'light': (
        '<rect x="130" y="150" width="340" height="28" rx="14" fill="{a}"/>'
        '<path d="M175 186L135 288h330l-40-102z" fill="{a}" opacity="0.18"/>'
        '<rect x="278" y="178" width="44" height="42" rx="8" fill="{a}"/>'
    ),
    'charger': (
        '<rect x="210" y="128" width="180" height="165" rx="28" fill="none" stroke="{a}" stroke-width="14"/>'
        '<polygon points="310,162 272,222 302,222 290,262 328,202 298,202" fill="{a}"/>'
        '<rect x="255" y="96" width="18" height="32" rx="6" fill="{a}"/>'
        '<rect x="327" y="96" width="18" height="32" rx="6" fill="{a}"/>'
    ),
    'cable': (
        '<path d="M180 280c0-85 240-85 240-165" fill="none" stroke="{a}" stroke-width="16" stroke-linecap="round"/>'
        '<rect x="160" y="264" width="40" height="54" rx="8" fill="{a}"/>'
        '<rect x="400" y="82" width="40" height="54" rx="8" fill="{a}"/>'
    ),
    'powerbank': (
        '<rect x="200" y="106" width="200" height="232" rx="26" fill="none" stroke="{a}" stroke-width="14"/>'
        '<rect x="236" y="148" width="128" height="38" rx="8" fill="{a}" opacity="0.22"/>'
        '<polygon points="310,204 276,258 302,258 290,296 324,242 298,242" fill="{a}"/>'
    ),
}


def _svg_slide_1_showcase(item: dict) -> str:
    """Slide 1: Main Amazon/Flipkart-style product showcase card."""
    a = item['accent']
    bg = item['bg']
    icon = ICON_PATHS.get(item['icon'], ICON_PATHS['charger']).format(a=a)
    pills = []
    pill_xs = [70, 224, 378]
    for idx, text in enumerate(item['highlights'][:3]):
        x = pill_xs[idx]
        pills.append(
            f'<rect x="{x}" y="382" width="142" height="34" rx="17" fill="#ffffff" stroke="{a}" stroke-opacity="0.35" stroke-width="1.5"/>'
            f'<text x="{x + 71}" y="404" text-anchor="middle" fill="#0f172a" font-family="system-ui, -apple-system, sans-serif" font-size="13" font-weight="700">{escape(text)}</text>'
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 450" fill="none">
  <rect width="600" height="450" fill="{bg}"/>
  <rect x="28" y="24" width="116" height="28" rx="14" fill="{a}"/>
  <text x="86" y="42" text-anchor="middle" fill="#ffffff" font-family="system-ui, -apple-system, sans-serif" font-size="11" font-weight="800" letter-spacing="1.2">VOLTGEAR</text>
  <rect x="442" y="24" width="130" height="28" rx="14" fill="#ffffff"/>
  <text x="507" y="42" text-anchor="middle" fill="{a}" font-family="system-ui, -apple-system, sans-serif" font-size="11" font-weight="700">{escape(item['category'].upper())}</text>
  <circle cx="300" cy="206" r="134" fill="#ffffff" opacity="0.82"/>
  <g transform="translate(0,-12)">{icon}</g>
  <text x="300" y="362" text-anchor="middle" fill="#0f172a" font-family="system-ui, -apple-system, sans-serif" font-size="18" font-weight="800">{escape(item['name'])}</text>
  {''.join(pills)}
</svg>
"""


def _svg_slide_2_specs(item: dict) -> str:
    """Slide 2: Technical Specifications infographic (like Amazon/Flipkart A+ image)."""
    a = item['accent']
    bg = item['bg']
    cards = []
    positions = [(40, 128), (312, 128), (40, 260), (312, 260)]
    for idx, (label, val) in enumerate(item['specs'][:4]):
        x, y = positions[idx]
        cards.append(
            f'<rect x="{x}" y="{y}" width="248" height="106" rx="14" fill="#ffffff" stroke="{a}" stroke-opacity="0.25" stroke-width="1.5"/>'
            f'<rect x="{x + 18}" y="{y + 20}" width="32" height="5" rx="2.5" fill="{a}"/>'
            f'<text x="{x + 18}" y="{y + 48}" fill="#64748b" font-family="system-ui, -apple-system, sans-serif" font-size="12" font-weight="700" letter-spacing="0.8">{escape(label.upper())}</text>'
            f'<text x="{x + 18}" y="{y + 78}" fill="#0f172a" font-family="system-ui, -apple-system, sans-serif" font-size="17" font-weight="800">{escape(val)}</text>'
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 450" fill="none">
  <rect width="600" height="450" fill="{bg}"/>
  <rect x="0" y="0" width="600" height="92" fill="#0f172a"/>
  <text x="40" y="42" fill="{a}" font-family="system-ui, -apple-system, sans-serif" font-size="11" font-weight="800" letter-spacing="1.4">TECHNICAL SPECIFICATIONS</text>
  <text x="40" y="70" fill="#ffffff" font-family="system-ui, -apple-system, sans-serif" font-size="20" font-weight="800">{escape(item['name'])}</text>
  {''.join(cards)}
  <text x="300" y="410" text-anchor="middle" fill="#475569" font-family="system-ui, -apple-system, sans-serif" font-size="12" font-weight="600">Engineered by VoltGear &#183; Quality Tested Before Dispatch</text>
</svg>
"""


def _svg_slide_3_box(item: dict) -> str:
    """Slide 3: What's in the Box & Warranty infographic."""
    a = item['accent']
    rows = []
    for idx, entry in enumerate(item['box_items'][:4]):
        y = 132 + idx * 54
        rows.append(
            f'<circle cx="62" cy="{y + 14}" r="12" fill="{a}"/>'
            f'<path d="M57 {y + 14}l3.5 3.5L67 {y + 10}" stroke="#ffffff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<text x="88" y="{y + 20}" fill="#0f172a" font-family="system-ui, -apple-system, sans-serif" font-size="16" font-weight="600">{escape(entry)}</text>'
            f'<line x1="48" y1="{y + 38}" x2="552" y2="{y + 38}" stroke="#e2e8f0" stroke-width="1"/>'
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 450" fill="none">
  <rect width="600" height="450" fill="#ffffff"/>
  <rect x="0" y="0" width="600" height="10" fill="{a}"/>
  <text x="48" y="56" fill="{a}" font-family="system-ui, -apple-system, sans-serif" font-size="12" font-weight="800" letter-spacing="1.4">PACKAGE CONTENTS</text>
  <text x="48" y="90" fill="#0f172a" font-family="system-ui, -apple-system, sans-serif" font-size="26" font-weight="800">What&apos;s in the Box</text>
  {''.join(rows)}
  <rect x="48" y="362" width="504" height="54" rx="12" fill="#f8fafc" stroke="#e2e8f0" stroke-width="1.5"/>
  <text x="300" y="394" text-anchor="middle" fill="#0f172a" font-family="system-ui, -apple-system, sans-serif" font-size="14" font-weight="700">&#128737; {escape(item['warranty'])} &#183; 30-Day Easy Returns</text>
</svg>
"""


def _svg_slide_4_highlights(item: dict) -> str:
    """Slide 4: Why VoltGear / Brand Highlights graphic."""
    a = item['accent']
    pillars = [
        ('FAST DISPATCH', 'Packed & shipped within 1–2 business days'),
        ('SAFE CHECKOUT', 'Server-verified pricing & atomic stock lock'),
        ('BUILT TO LAST', 'Durable anodized & reinforced materials'),
        ('EXPERT SUPPORT', 'Easy order tracking & receipt history'),
    ]
    boxes = []
    coords = [(44, 152), (310, 152), (44, 272), (310, 272)]
    for idx, (title, sub) in enumerate(pillars):
        x, y = coords[idx]
        boxes.append(
            f'<rect x="{x}" y="{y}" width="246" height="100" rx="14" fill="rgba(255,255,255,0.08)" stroke="rgba(255,255,255,0.18)" stroke-width="1.2"/>'
            f'<text x="{x + 20}" y="{y + 38}" fill="#ffffff" font-family="system-ui, -apple-system, sans-serif" font-size="13" font-weight="800" letter-spacing="0.8">{title}</text>'
            f'<text x="{x + 20}" y="{y + 64}" fill="#cbd5e1" font-family="system-ui, -apple-system, sans-serif" font-size="12">{escape(sub)}</text>'
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 450" fill="none">
  <rect width="600" height="450" fill="#0f172a"/>
  <rect x="44" y="42" width="60" height="6" rx="3" fill="{a}"/>
  <text x="44" y="84" fill="#ffffff" font-family="system-ui, -apple-system, sans-serif" font-size="28" font-weight="800">Why Choose VoltGear</text>
  <text x="44" y="114" fill="#94a3b8" font-family="system-ui, -apple-system, sans-serif" font-size="15">{escape(item['name'])} &#183; ${item['price']:.2f}</text>
  {''.join(boxes)}
  <text x="300" y="414" text-anchor="middle" fill="#64748b" font-family="system-ui, -apple-system, sans-serif" font-size="12" font-weight="600">VoltGear Official Storefront</text>
</svg>
"""


class Command(BaseCommand):
    help = 'Idempotently seed Tech Accessories categories, products, 4-image galleries, and coupons.'

    def handle(self, *args, **options):
        img_dir = Path(settings.BASE_DIR) / 'static' / 'images' / 'products'
        img_dir.mkdir(parents=True, exist_ok=True)

        category_map = {}
        cat_created = 0
        for name in CATEGORIES:
            slug = slugify(name)
            category, created = Category.objects.get_or_create(
                slug=slug,
                defaults={'name': name},
            )
            if category.name != name:
                category.name = name
                category.save(update_fields=['name'])
            category_map[name] = category
            if created:
                cat_created += 1

        prod_created = 0
        prod_updated = 0
        images_written = 0
        for item in PRODUCTS:
            slug = slugify(item['name'])
            slides = [
                (f'{slug}-1.svg', _svg_slide_1_showcase(item)),
                (f'{slug}-2.svg', _svg_slide_2_specs(item)),
                (f'{slug}-3.svg', _svg_slide_3_box(item)),
                (f'{slug}-4.svg', _svg_slide_4_highlights(item)),
                (f'{slug}.svg', _svg_slide_1_showcase(item)),
            ]
            for filename, svg_content in slides:
                (img_dir / filename).write_text(svg_content, encoding='utf-8')
                images_written += 1

            _, created = Product.objects.update_or_create(
                slug=slug,
                defaults={
                    'category': category_map[item['category']],
                    'name': item['name'],
                    'description': item['description'],
                    'price': item['price'],
                    'stock_qty': item['stock_qty'],
                    'is_active': True,
                },
            )
            if created:
                prod_created += 1
            else:
                prod_updated += 1

        # Seed sample coupons idempotently
        now = timezone.now()
        coupons_data = [
            {
                'code': 'SAVE10',
                'discount_type': 'PERCENT',
                'discount_value': Decimal('10.00'),
                'min_order_amount': Decimal('0.00'),
                'max_discount_amount': None,
                'valid_from': None,
                'valid_until': now + timedelta(days=365),
                'usage_limit': None,
                'is_active': True,
            },
            {
                'code': 'FLAT15',
                'discount_type': 'FIXED',
                'discount_value': Decimal('15.00'),
                'min_order_amount': Decimal('60.00'),
                'max_discount_amount': None,
                'valid_from': None,
                'valid_until': now + timedelta(days=180),
                'usage_limit': 50,
                'is_active': True,
            },
            {
                'code': 'EXPIRED20',
                'discount_type': 'PERCENT',
                'discount_value': Decimal('20.00'),
                'min_order_amount': Decimal('0.00'),
                'max_discount_amount': None,
                'valid_from': now - timedelta(days=60),
                'valid_until': now - timedelta(days=1),
                'usage_limit': None,
                'is_active': True,
            },
        ]
        coupon_created = 0
        coupon_updated = 0
        for c_data in coupons_data:
            code = c_data.pop('code')
            _, created = Coupon.objects.update_or_create(code=code, defaults=c_data)
            if created:
                coupon_created += 1
            else:
                coupon_updated += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Seed complete: {len(category_map)} categories ({cat_created} created), '
                f'{len(PRODUCTS)} products ({prod_created} created, {prod_updated} updated), '
                f'{len(coupons_data)} coupons ({coupon_created} created, {coupon_updated} updated), '
                f'{images_written} SVG images generated.'
            )
        )
