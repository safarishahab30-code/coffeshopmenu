import re
from urllib.parse import urlencode
from django.db import transaction
from django.db.models import Prefetch, Sum, F, Q
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse

from .models import (
    MenuCategory, MenuItem, Order, OrderItem, 
    HeroSlide, CafeSettings, Reservation, Customer, 
    RestaurantTable, WaiterCall
)
from .cart import Cart
from .forms import CartAddProductForm, OrderCreateForm, ReservationForm


def home(request):
    menu = MenuItem.objects.filter(is_active=True, category__is_active=True)
    categories = MenuCategory.objects.filter(is_active=True).prefetch_related(Prefetch("items", queryset=menu))
    slides = HeroSlide.objects.filter(is_active=True)
    featured_items = menu.filter(is_featured=True)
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
    product = get_object_or_404(MenuItem, id=product_id, is_active=True, category__is_active=True)
    
    form = CartAddProductForm(request.POST)
    if form.is_valid():
        quantity = form.cleaned_data['quantity']
        override = form.cleaned_data['override']
    elif 'quantity' not in request.POST:
        quantity = 1
        override = False
    else:
        return redirect('orders:cart_detail')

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
    if request.method == "POST":
        with transaction.atomic():
            return _checkout(request)
    return _checkout(request)


def _checkout(request):
    cart = Cart(request)
    items = list(cart)
    if not items:
        return redirect("orders:cart_detail")
    
    active_orders = Order.objects.filter(status__in=["pending", "preparing", "served"])
    occupied_tables = set()
    for o in active_orders:
        nums = re.findall(r'\d+', o.table_number or "")
        if nums:
            occupied_tables.add(int(nums[0]))

    all_table_numbers = list(range(1, 11))
    available_tables = [t for t in all_table_numbers if t not in occupied_tables]

    if request.method == "POST":
        form = OrderCreateForm(request.POST)
        selected = request.POST.get("table_number") or request.session.get("table_number", "")
        number = str(selected).removeprefix("میز").strip()
        if number != "takeaway" and not (len(number) <= 2 and number.isdecimal() and int(number) in available_tables):
            form.add_error(None, "این میز در دسترس نیست. لطفاً دوباره انتخاب کنید.")
        if form.is_valid():
            order = form.save(commit=False)
            customer, _ = Customer.objects.get_or_create(
                phone=order.phone,
                defaults={"first_name": order.first_name, "last_name": order.last_name or ""},
            )
            customer.first_name = order.first_name
            customer.last_name = order.last_name or ""
            customer.save(update_fields=["first_name", "last_name"])
            order.customer = customer
            order.table_number = "نامشخص / بیرون‌بر" if number == "takeaway" else f"میز {int(number)}"
            order.save()
            order_total = 0
            for item in items:
                OrderItem.objects.create(
                    order=order,
                    menu_item=item["product"],
                    price=item["price"],
                    quantity=item["quantity"],
                )
                order_total += item["price"] * item["quantity"]
            customer.order_count += 1
            customer.total_spent += order_total
            customer.first_order_at = customer.first_order_at or order.created_at
            customer.last_order_at = order.created_at
            customer.save(update_fields=["order_count", "total_spent", "first_order_at", "last_order_at"])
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


@login_required
def tables_dashboard(request):
    settings = CafeSettings.load()
    max_tables = settings.max_active_tables or 12

    active_tables_qs = RestaurantTable.objects.filter(
        is_active=True,
        table_number__lte=max_tables
    ).order_by('table_number')

    if active_tables_qs.exists():
        table_names = [f"میز {t.table_number}" for t in active_tables_qs]
    else:
        table_names = [f"میز {i}" for i in range(1, max_tables + 1)]

    active_orders = Order.objects.filter(
        status__in=['pending', 'preparing', 'served']
    ).prefetch_related('items__menu_item')

    tables_data = []
    for t_name in table_names:
        num_str = ''.join(filter(str.isdigit, t_name))
        table_orders = [
            o for o in active_orders 
            if o.table_number and (t_name in o.table_number or num_str == ''.join(filter(str.isdigit, o.table_number)))
        ]
        count = len(table_orders)
        
        tables_data.append({
            'name': t_name,
            'table_number': num_str,
            'order_count': count,
            'has_order': count > 0,
            'orders': table_orders,
        })

    selected_table = request.GET.get('table', '')
    if not selected_table and table_names:
        selected_table = table_names[0]

    displayed_orders = []
    if selected_table:
        selected_num = ''.join(filter(str.isdigit, selected_table))
        displayed_orders = [
            o for o in active_orders 
            if o.table_number and (selected_table in o.table_number or selected_num == ''.join(filter(str.isdigit, o.table_number)))
        ]

    latest_order = active_orders.order_by('-id').first()
    latest_id = latest_order.id if latest_order else 0

    context = {
        'tables_data': tables_data,
        'selected_table': selected_table,
        'displayed_orders': displayed_orders,
        'active_count': active_orders.count(),
        'latest_id': latest_id,
    }
    return render(request, 'orders/tables_dashboard.html', context)


@staff_member_required
@require_POST
def update_order_status(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    new_status = request.POST.get("status")
    
    valid_statuses = [c[0] for c in Order.STATUS_CHOICES]
    if new_status in valid_statuses:
        order.status = new_status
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
    active_orders = Order.objects.filter(status__in=['pending', 'preparing', 'served'])
    latest_order = active_orders.order_by('-id').first()
    return JsonResponse({
        'count': active_orders.count(),
        'latest_id': latest_order.id if latest_order else 0,
    })


def reserve_table(request):
    if request.method == "POST":
        form = ReservationForm(request.POST)
        if form.is_valid():
            reservation = form.save()
            return render(request, "orders/reservation_success.html", {
                "name": reservation.customer_name,
                "date": reservation.reservation_date.isoformat(),
                "time": reservation.reservation_time.strftime("%H:%M"),
                "table": reservation.table_number or "",
            })
        messages.error(request, "اطلاعات رزرو را بررسی کنید.")
    return render(request, "orders/reserve_table.html")


@staff_member_required
def active_waiter_calls_api(request):
    calls = WaiterCall.objects.filter(is_resolved=False).values("id", "table_number", "created_at")
    return JsonResponse({"calls": list(calls)})


@staff_member_required
def check_new_orders_api(request):
    last_order_id = request.GET.get('last_id', '0')
    if not last_order_id.isdecimal() or len(last_order_id) > 18:
        return JsonResponse({'status': 'error'}, status=400)
    
    new_orders = Order.objects.filter(id__gt=last_order_id).order_by('-created_at')
    orders_data = []
    for order in new_orders:
        orders_data.append({
            'id': order.id,
            'customer': f"{order.first_name} {order.last_name}",
            'table': order.table_number if hasattr(order, 'table_number') else "",
            'total': order.get_total_cost() if hasattr(order, 'get_total_cost') else 0,
            'status': order.status if hasattr(order, 'status') else 'ثبت شده'
        })

    return JsonResponse({
        'has_new': bool(orders_data),
        'orders': orders_data
    })


@require_POST
def call_waiter_api(request):
    table_number = request.POST.get('table_number')
    reason = request.POST.get('reason', 'call')

    if not table_number or not table_number.isdecimal() or len(table_number) > 2 or not 1 <= int(table_number) <= 10:
        return JsonResponse({'status': 'error', 'message': 'شماره میز الزامی است.'}, status=400)

    call = WaiterCall.objects.create(
        table_number=table_number,
        reason=reason
    )
    return JsonResponse({
        'status': 'ok',
        'message': f'درخواست میز {call.table_number} ثبت شد.',
        'call_id': call.id
    })


@staff_member_required
def waiter_calls_live_api(request):
    unresolved_calls = WaiterCall.objects.filter(is_resolved=False).order_by('-id')
    data = []
    for c in unresolved_calls:
        data.append({
            'id': c.id,
            'table_number': c.table_number,
            'reason_text': c.get_reason_display(),
            'time': timezone.localtime(c.created_at).strftime('%H:%M:%S'),
        })
    return JsonResponse({'calls': data})


@staff_member_required
@require_POST
def resolve_waiter_call_api(request, call_id):
    try:
        call = WaiterCall.objects.get(id=call_id)
        call.is_resolved = True
        call.save()
        return JsonResponse({'status': 'ok'})
    except WaiterCall.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'یافت نشد'}, status=404)


@staff_member_required
def order_invoice(request, order_id):
    order = get_object_or_404(Order.objects.prefetch_related('items__menu_item'), id=order_id)
    cafe_settings = CafeSettings.load()
    return render(request, "orders/invoice.html", {
        "order": order,
        "cafe_settings": cafe_settings,
    })


@staff_member_required
def sales_report(request):
    now = timezone.localtime()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    start_hour = request.GET.get('start_hour')
    end_hour = request.GET.get('end_hour')

    valid_orders = Order.objects.filter(paid=True).exclude(status='cancelled')

    if start_hour and start_hour.isdigit():
        valid_orders = valid_orders.filter(created_at__hour__gte=int(start_hour))
    if end_hour and end_hour.isdigit():
        valid_orders = valid_orders.filter(created_at__hour__lte=int(end_hour))

    today_orders = valid_orders.filter(created_at__gte=today_start)
    today_count = today_orders.count()
    today_sales = sum(o.get_total_cost() for o in today_orders)

    month_orders = valid_orders.filter(created_at__gte=month_start)
    month_count = month_orders.count()
    month_sales = sum(o.get_total_cost() for o in month_orders)

    top_items = (
        OrderItem.objects.filter(order__in=valid_orders)
        .values('menu_item__name')
        .annotate(total_qty=Sum('quantity'), total_amount=Sum(F('price') * F('quantity')))
        .order_by('-total_qty')[:5]
    )

    recent_orders = valid_orders.order_by('-created_at')[:10]

    context = {
        'today_sales': today_sales,
        'today_count': today_count,
        'month_sales': month_sales,
        'month_count': month_count,
        'top_items': top_items,
        'recent_orders': recent_orders,
        'start_hour': start_hour,
        'end_hour': end_hour,
    }
    return render(request, "orders/sales_report.html", context)


@staff_member_required
def export_sales_excel(request):
    from .reports import export_xlsx, get_report_data

    today = timezone.localdate()
    data = get_report_data(
        period="daily",
        start_date=today.replace(day=1),
        end_date=today,
    )
    response = HttpResponse(
        export_xlsx(data),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="sales-report-{today:%Y%m%d}.xlsx"'
    return response


def cafe_dashboard_view(request):
    active_tables = RestaurantTable.objects.filter(is_active=True).order_by('table_number')
    context = {
        'active_tables': active_tables,
    }
    return render(request, 'orders/dashboard.html', context)


def table_landing(request, table_uuid):
    table = get_object_or_404(RestaurantTable, uuid=table_uuid, is_active=True)
    request.session['table_number'] = f"میز {table.table_number}"
    messages.success(request, f"خوش آمدید! شما روی میز شماره {table.table_number} هستید.")
    return redirect('home')
