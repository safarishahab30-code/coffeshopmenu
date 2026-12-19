from django.db import transaction
from django.db.models import Prefetch
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST

from .models import MenuCategory, MenuItem, Order, OrderItem, HeroSlide, CafeSettings
from .cart import Cart
from .forms import CartAddProductForm, OrderCreateForm


def home(request):
    categories = MenuCategory.objects.filter(is_active=True)
    slides = HeroSlide.objects.filter(is_active=True)
    featured_items = MenuItem.objects.filter(is_active=True, is_featured=True)
    cafe_settings = CafeSettings.load()  # خواندن امن تنظیمات یکتا
    
    context = {
        'categories': categories,
        'slides': slides,
        'featured_items': featured_items,
        'cafe_settings': cafe_settings,
    }
    return render(request, 'home.html', context)

@require_POST
def cart_add(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(MenuItem, id=product_id)
    
    # گرفتن تعداد از فرم (اگر بود، وگرنه پیش‌فرض 1)
    form = CartAddProductForm(request.POST)
    if form.is_valid():
        quantity = form.cleaned_data['quantity']
        override = form.cleaned_data['override']
    else:
        quantity = 1
        override = False

    cart.add(
        product=product,
        quantity=quantity,
        override_quantity=override
    )
    
    # بازگشت به همان نقطه در صفحه بدون پرش به بالا
    referer = request.META.get('HTTP_REFERER')
    if referer:
        # اگر لنگر در آدرس قبلی بود، حفظش می‌کنیم یا اضافه می‌کنیم
        base_url = referer.split('#')[0]
        return redirect(f"{base_url}#product-{product_id}")
    return redirect('orders:cart_detail')

@require_POST
def cart_remove(request, item_id):
    cart = Cart(request)
    product = get_object_or_404(MenuItem, id=item_id)
    cart.remove(product)
    return redirect("orders:cart_detail")


def cart_detail(request):
    cart = Cart(request)
    for item in cart:
        item['update_quantity_form'] = CartAddProductForm(initial={
            'quantity': item['quantity'],
            'override': True
        })
    return render(request, 'orders/cart_detail.html', {'cart': cart})


def order_create(request):
    cart = Cart(request)
    if request.method == "POST":
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                order = form.save()
                for item in cart:
                    OrderItem.objects.create(
                        order=order,
                        menu_item=item["product"],  # اصلاح از product به menu_item
                        price=item["price"],
                        quantity=item["quantity"],
                    )
            cart.clear()
            return render(request, "orders/order_created.html", {"order": order})
    else:
        form = OrderCreateForm()
    return render(request, "orders/order_create.html", {"cart": cart, "form": form})
