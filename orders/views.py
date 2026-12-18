from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST
from .models import MenuCategory, MenuItem, Order, OrderItem, HeroSlide
from .cart import Cart
from .forms import OrderCreateForm

def home(request):
    categories = MenuCategory.objects.filter(
        is_active=True, items__is_active=True, items__is_available=True,
    ).distinct().prefetch_related(
        Prefetch("items", queryset=MenuItem.objects.filter(is_active=True, is_available=True))
    )
    featured = MenuItem.objects.filter(
        is_featured=True, is_active=True, is_available=True
    ).select_related("category")
    return render(request, "home.html", {"categories": categories, "featured": featured})


@require_POST
def cart_add(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(MenuItem, id=product_id)

    try:
        quantity = int(request.POST.get('quantity', 1))
    except ValueError:
        quantity = 1

    override = request.POST.get('override') == 'True'

    cart.add(product=product, quantity=quantity, override_quantity=override)
    return redirect('orders:cart_detail')


def cart_remove(request, item_id):
    cart = Cart(request)
    product = get_object_or_404(MenuItem, id=item_id)
    cart.remove(product)
    return redirect('orders:cart_detail')


def cart_detail(request):
    cart = Cart(request)
    return render(request, 'orders/cart_detail.html', {'cart': cart})


def order_create(request):
    cart = Cart(request)
    if request.method == 'POST':
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            order = form.save()
            for item in cart:
                OrderItem.objects.create(
                    order=order,
                    product=item['product'],
                    price=item['price'],
                    quantity=item['quantity']
                )
            cart.clear()
            return render(request, 'orders/order_created.html', {'order': order})
    else:
        form = OrderCreateForm()
    return render(request, 'orders/order_create.html', {'cart': cart, 'form': form})
