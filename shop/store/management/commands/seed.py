from django.core.management.base import BaseCommand
from store.models import Category, Product

DATA = {
    "Electronics": [("Wireless Headphones", 2499, 25), ("Smart Watch", 3999, 15), ("Bluetooth Speaker", 1799, 30)],
    "Books": [("Python Crash Course", 899, 40), ("Clean Code", 1099, 20)],
    "Home": [("Ceramic Mug Set", 599, 50), ("LED Desk Lamp", 1299, 35)],
}


class Command(BaseCommand):
    help = "Load demo categories and products"

    def handle(self, *a, **kw):
        from django.utils.text import slugify
        for cat, items in DATA.items():
            c, _ = Category.objects.get_or_create(name=cat, slug=slugify(cat))
            for name, price, stock in items:
                Product.objects.get_or_create(slug=slugify(name), defaults=dict(
                    category=c, name=name, price=price, stock=stock,
                    description=f"{name} - a great pick from our {cat} range.",
                    image_url=f"https://picsum.photos/seed/{slugify(name)}/400/300"))
        self.stdout.write(self.style.SUCCESS("Demo data loaded."))
