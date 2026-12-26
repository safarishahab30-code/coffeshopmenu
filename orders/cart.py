from decimal import Decimal
from .models import MenuItem


class Cart:
    def __init__(self, request):
        """مقداردهی اولیه سبد خرید در سشن کاربر و اعتبارسنجی اقلام فعال"""
        self.session = request.session
        cart = self.session.get('cart')
        if not cart or not isinstance(cart, dict):
            cart = self.session['cart'] = {}
        self.cart = cart
        self.clean_inactive_items()

    def clean_inactive_items(self):
        """اعتبارسنجی و پاکسازی آیتم‌های غیرفعال یا حذف‌شده"""
        if not self.cart:
            return

        item_keys = list(self.cart.keys())
        available = MenuItem.objects.filter(
            pk__in=item_keys,
            is_active=True,
            category__is_active=True,
        )
        valid_ids = {str(pk) for pk in available.values_list('pk', flat=True)}
        invalid_ids = [k for k in item_keys if str(k) not in valid_ids]

        if invalid_ids:
            for item_id in invalid_ids:
                if item_id in self.cart:
                    del self.cart[item_id]
            self.save()

    def add(self, product, quantity=1, override_quantity=False):
        """افزودن محصول به سبد خرید با فیلتر مقادیر نامعتبر"""
        item_id = str(product.id)
        try:
            quantity = int(quantity)
        except (ValueError, TypeError):
            return

        # نادیده گرفتن مقادیر صفر یا خارج از سقف مجاز (۱ الی ۲۰)
        if quantity <= 0 or quantity > 20:
            return

        if item_id not in self.cart:
            self.cart[item_id] = {
                'quantity': 0,
                'price': str(product.price)
            }

        self.cart[item_id]['price'] = str(product.price)

        if override_quantity:
            self.cart[item_id]['quantity'] = quantity
        else:
            self.cart[item_id]['quantity'] += quantity

        self.save()

    def save(self):
        """علامت‌گذاری سشن به عنوان تغییریافته"""
        self.session['cart'] = self.cart
        self.session.modified = True

    def remove(self, product):
        """حذف یک محصول از سبد خرید"""
        item_id = str(product.id)
        if item_id in self.cart:
            del self.cart[item_id]
            self.save()

    def __iter__(self):
        """پیمایش اقلام سبد خرید"""
        self.clean_inactive_items()
        item_ids = list(self.cart.keys())
        menu_items = MenuItem.objects.filter(id__in=item_ids, is_active=True)
        products = {str(item.id): item for item in menu_items}

        for item_id, item in list(self.cart.items()):
            product = products.get(str(item_id))
            if not product:
                continue
            item_copy = item.copy()
            item_copy['product'] = product
            item_copy['item'] = product
            item_copy['price'] = Decimal(item_copy['price'])
            item_copy['total_price'] = item_copy['price'] * int(item_copy['quantity'])
            yield item_copy

    def __len__(self):
        """محاسبه کل تعداد اقلام موجود در سبد خرید"""
        self.clean_inactive_items()
        return sum(int(item.get('quantity', 0)) for item in self.cart.values())

    def get_total_price(self):
        """محاسبه مبلغ کل سبد خرید"""
        self.clean_inactive_items()
        return sum(Decimal(item['price']) * int(item['quantity']) for item in self.cart.values())

    def clear(self):
        """پاکسازی کامل سبد خرید پس از ثبت سفارش"""
        self.cart = {}
        self.session['cart'] = {}
        self.save()
