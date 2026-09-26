from pathlib import Path
import re


BASE_DIR = Path(__file__).resolve().parent


# ============================================================
# 1. ADD DJANGO HUMANIZE
# ============================================================

settings_file = BASE_DIR / "config" / "settings.py"

settings_text = settings_file.read_text()

if '"django.contrib.humanize",' not in settings_text:
    settings_text = settings_text.replace(
        '"django.contrib.staticfiles",',
        '"django.contrib.staticfiles",\n    "django.contrib.humanize",',
        1,
    )

    settings_file.write_text(settings_text)


# ============================================================
# 2. TEMPLATE FILES
# ============================================================

template_files = [
    "store/templates/store/public_store.html",
    "store/templates/store/product_detail.html",
    "store/templates/store/cart.html",
    "store/templates/store/checkout.html",
    "store/templates/store/products.html",
    "store/templates/store/orders.html",
    "store/templates/store/analytics.html",
]


def add_humanize(template):
    """
    Ensure the template has access to Django's intcomma filter.
    """
    if "{% load humanize %}" not in template:
        template = "{% load humanize %}\n" + template

    return template


def replace_price(template):

    replacements = {

        # Product prices
        "{{ product.price|floatformat:2 }}":
            "UGX {{ product.price|floatformat:0|intcomma }}",

        "{{ product.price }}":
            "UGX {{ product.price|floatformat:0|intcomma }}",

        # Cart item subtotal
        "{{ item.subtotal|floatformat:2 }}":
            "UGX {{ item.subtotal|floatformat:0|intcomma }}",

        "{{ item.subtotal }}":
            "UGX {{ item.subtotal|floatformat:0|intcomma }}",

        # Cart total
        "{{ total|floatformat:2 }}":
            "UGX {{ total|floatformat:0|intcomma }}",

        # Order total
        "{{ order.total|floatformat:2 }}":
            "UGX {{ order.total|floatformat:0|intcomma }}",

        "{{ order.total }}":
            "UGX {{ order.total|floatformat:0|intcomma }}",

        # Analytics sales
        "{{ completed_sales|floatformat:2 }}":
            "UGX {{ completed_sales|floatformat:0|intcomma }}",

        "{{ completed_sales }}":
            "UGX {{ completed_sales|floatformat:0|intcomma }}",
    }

    for old, new in replacements.items():
        template = template.replace(old, new)

    return template


for relative_path in template_files:

    file_path = BASE_DIR / relative_path

    if not file_path.exists():
        print(f"Skipping missing file: {relative_path}")
        continue

    content = file_path.read_text()

    content = add_humanize(content)
    content = replace_price(content)

    file_path.write_text(content)

    print(f"Updated: {relative_path}")


# ============================================================
# 3. UPDATE WHATSAPP ORDER MESSAGE
# ============================================================

views_file = BASE_DIR / "store" / "views.py"

if views_file.exists():

    views = views_file.read_text()

    views = views.replace(
        'f"{product.name} x {quantity} = {item_total:.2f}"',
        'f"{product.name} x {quantity} = UGX {item_total:,.0f}"',
    )

    views = views.replace(
        'f"Total: {total:.2f}"',
        'f"Total: UGX {total:,.0f}"',
    )

    views_file.write_text(views)

    print("Updated: store/views.py")


print()
print("UGX currency update completed.")
