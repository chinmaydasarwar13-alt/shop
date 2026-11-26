from decimal import Decimal
from .models import Product


class Cart:
    KEY = "cart"

    def __init__(self, request):
        self.session = request.session
        self.data = self.session.setdefault(self.KEY, {})

    def add(self, product, qty=1):
        pid = str(product.id)
        new = self.data.get(pid, 0) + qty
        self.data[pid] = min(new, product.stock)
        self.session.modified = True

    def remove(self, product_id):
        self.data.pop(str(product_id), None)
        self.session.modified = True

    def clear(self):
        self.session[self.KEY] = {}
        self.session.modified = True

    def items(self):
        products = Product.objects.filter(id__in=self.data.keys(), active=True)
        for p in products:
            q = self.data[str(p.id)]
            yield {"product": p, "quantity": q, "subtotal": p.price * q}

    def total(self):
        return sum((i["subtotal"] for i in self.items()), Decimal("0"))

    def count(self):
        return sum(self.data.values())
