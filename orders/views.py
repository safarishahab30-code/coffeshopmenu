# orders/views.py
import re
from urllib.parse import urlencode
from django.db import transaction
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from django.http import JsonResponse

from .models import MenuCategory, MenuItem, Order, OrderItem, HeroSlide, CafeSettings, Reservation
from .cart import Cart
from .forms import CartAddProductForm, OrderCreateForm


def home(request):
    categories = MenuCategory.objects.filter(is_active=True)
    slides = HeroSlide.objects.filter(is_active=True)
    featured_items = MenuItem.objects.filter(is_active=True, is_featured=True)
    cafe_settings = CafeSettings.load()
    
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
    
    referer = request.META.get('HTTP_REFERER')
    if referer:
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
    
    # میزهایی که هنوز سر میز نشسته‌اند (pending, preparing یا served)
    active_orders = Order.objects.filter(status__in=["pending", "preparing", "served"])
    occupied_tables = set()
    for o in active_orders:
        nums = re.findall(r'\d+', o.table_number or "")
        if nums:
            occupied_tables.add(int(nums[0]))

    # لیست میزهای ۱ تا ۱۰ که خالی هستند
    all_table_numbers = list(range(1, 11))
    available_tables = [t for t in all_table_numbers if t not in occupied_tables]

    if request.method == "POST":
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                order = form.save(commit=False)
                
                # خواندن شماره میز انتخابی
                selected_table = request.POST.get("table_number") or request.session.get("table_number", "")
                selected_table = str(selected_table).strip()
                
                clean_table = selected_table.replace("میز", "").strip()
                
                if clean_table and clean_table.isdigit():
                    order.table_number = f"میز {clean_table}"
                elif "بیرون" in selected_table or clean_table.lower() == "takeaway":
                    order.table_number = "نامشخص / بیرون‌بر"
                elif clean_table:
                    order.table_number = f"میز {clean_table}"
                else:
                    order.table_number = "نامشخص / بیرون‌بر"
                
                order.save()
                
                for item in cart:
                    OrderItem.objects.create(
                        order=order,
                        menu_item=item["product"],
                        price=item["price"],
                        quantity=item["quantity"],
                    )
            cart.clear()
            return render(request, "orders/order_created.html", {"order": order})
    else:
        form = OrderCreateForm()

    context = {
        "cart": cart,
        "form": form,
        "available_tables": available_tables,
    }
    return render(request, "orders/order_create.html", context)


@staff_member_required
def tables_dashboard(request):
    """
    داشبورد گرافیکی میزهای کافه:
    نمایش وضعیت زنده هر میز و سفارش‌های فعال
    """
    ALL_TABLES = [f"میز {i}" for i in range(1, 11)] + ["نامشخص / بیرون‌بر"]
    selected_table = request.GET.get("table")

    # فیلتر سفارش‌های فعال (pending, preparing و served)
    active_orders = Order.objects.filter(
        status__in=["pending", "preparing", "served"]
    ).prefetch_related("items__menu_item").order_by("-created_at")

    def match_table(order_table_str, target_table):
        raw = (order_table_str or "").strip()
        if target_table == "نامشخص / بیرون‌بر":
            return "بیرون" in raw or "نامشخص" in raw or not raw
        
        target_num = re.findall(r'\d+', target_table)
        order_num = re.findall(r'\d+', raw)
        
        if target_num and order_num:
            return target_num[0] == order_num[0]
        return raw == target_table

    tables_data = []
    for tbl in ALL_TABLES:
        tbl_orders = [o for o in active_orders if match_table(o.table_number, tbl)]
        tables_data.append({
            "name": tbl,
            "has_order": len(tbl_orders) > 0,
            "active_orders_count": len(tbl_orders),
            "orders": tbl_orders,
        })

    displayed_orders = []
    if selected_table:
        displayed_orders = [o for o in active_orders if match_table(o.table_number, selected_table)]

    context = {
        "tables_data": tables_data,
        "selected_table": selected_table,
        "displayed_orders": displayed_orders,
    }
    return render(request, "orders/tables_dashboard.html", context)


@staff_member_required
@require_POST
def update_order_status(request, order_id):
    """
    تغییر وضعیت سفارش و تسویه میز از داخل داشبورد
    """
    order = get_object_or_404(Order, id=order_id)
    new_status = request.POST.get("status")
    
    valid_statuses = [c[0] for c in Order.STATUS_CHOICES]
    if new_status in valid_statuses:
        order.status = new_status
        # اگر تسویه نهایی شد، فیلد paid هم خودکار تایید می‌شود
        if new_status == 'completed':
            order.paid = True
        order.save()
        messages.success(request, f"وضعیت سفارش #{order.id} بروزرسانی شد.")

    table = request.POST.get("table")
    dashboard_url = reverse("orders:tables_dashboard")
    if table:
        return redirect(f"{dashboard_url}?{urlencode({'table': table})}")
    return redirect(dashboard_url)


@staff_member_required
def check_new_orders(request):
    """بررسی سریع وجود سفارش جدید یا تغییر تعداد سفارشات فعال برای اعلان صوتی و رفرش"""
    active_orders = Order.objects.filter(status__in=['pending', 'preparing', 'served'])
    latest_order = active_orders.order_by('-id').first()
    
    return JsonResponse({
        'count': active_orders.count(),
        'latest_id': latest_order.id if latest_order else 0,
    })


def reserve_table(request):
    """ثبت درخواست رزرو میز توسط مشتری از منو"""
    if request.method == "POST":
        customer_name = request.POST.get("customer_name", "").strip()
        phone = request.POST.get("phone", "").strip()
        guests_count = request.POST.get("guests_count", 2)
        reservation_date = request.POST.get("reservation_date")
        reservation_time = request.POST.get("reservation_time")
        table_number = request.POST.get("table_number", "").strip()
        notes = request.POST.get("notes", "").strip()

        if customer_name and phone and reservation_date and reservation_time:
            Reservation.objects.create(
                customer_name=customer_name,
                phone=phone,
                guests_count=guests_count,
                reservation_date=reservation_date,
                reservation_time=reservation_time,
                table_number=table_number,
                notes=notes
            )
            return render(request, "orders/reservation_success.html", {
                "name": customer_name,
                "date": reservation_date,
                "time": reservation_time,
                "table": table_number,
            })
        else:
            messages.error(request, "لطفاً تمام فیلدهای ضروری رزرو را تکمیل فرمایید.")

    return render(request, "orders/reserve_table.html")
from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET
from .models import WaiterCall

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import WaiterCall

@csrf_exempt
def call_waiter_api(request):
    """ثبت درخواست صدا زدن توسط مشتری"""
    if request.method == "POST":
        table = request.POST.get("table_number") or request.GET.get("table")
        if table:
            WaiterCall.objects.create(table_number=table)
            return JsonResponse({"status": "ok", "message": "کافه‌من مطلع شد"})
    return JsonResponse({"status": "error"}, status=400)

def active_waiter_calls_api(request):
    """دریافت زنگ‌های فعال توسط داشبورد کافه‌من"""
    calls = WaiterCall.objects.filter(is_resolved=False).values("id", "table_number", "created_at")
    return JsonResponse({"calls": list(calls)})

@csrf_exempt
def resolve_waiter_call_api(request, call_id):
    """خاموش کردن زنگ توسط کافه‌من بعد از رسیدگی"""
    WaiterCall.objects.filter(id=call_id).update(is_resolved=True)
    return JsonResponse({"status": "ok"})
