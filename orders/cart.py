from decimal import Decimal
from .models import MenuItem


class Cart:
    def __init__(self, request):
        self.session = request.session
        cart = self.session.get("cart")
        if not cart:
            cart = self.session["cart"] = {}
        self.cart = cart
        if cart:
            available = MenuItem.objects.filter(pk__in=cart, is_active=True, category__is_active=True)
            valid_ids = {str(pk) for pk in available.values_list("pk", flat=True)}
            for key in cart.keys() - valid_ids:
                del cart[key]
                self.save()

    def add(self, product, quantity=1, override_quantity=False):
        product_id = str(product.id)
        if product_id not in self.cart:
            self.cart[product_id] = {"quantity": 0, "price": str(product.price)}
        if override_quantity:
            self.cart[product_id]["quantity"] = quantity
        else:
            self.cart[product_id]["quantity"] += quantity
        self.save()

    def save(self):
        self.session.modified = True

    def remove(self, product):
        product_id = str(product.id)
        if product_id in self.cart:
            del self.cart[product_id]
            self.save()

    def __iter__(self):
        product_ids = self.cart.keys()
        products = MenuItem.objects.filter(id__in=product_ids)
        
        product_dict = {str(p.id): p for p in products}
        
        for product_id, item in self.cart.items():
            item = item.copy()
            item["product"] = product_dict.get(product_id)
            item["price"] = Decimal(item["price"])
            item["total_price"] = item["price"] * item["quantity"]
            if item["product"]:
                yield item

    def __len__(self):
        return sum(item["quantity"] for item in self.cart.values())

    def get_total_price(self):
        return sum(Decimal(item["price"]) * item["quantity"] for item in self.cart.values())

    def clear(self):
        if "cart" in self.session:
            del self.session["cart"]
            self.save()
