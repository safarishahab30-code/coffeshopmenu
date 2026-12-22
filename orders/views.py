import csv
import json
from datetime import datetime, timedelta
from decimal import Decimal
from urllib.parse import urlencode
from .cart import Cart
from .forms import OrderCreateForm
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import transaction, IntegrityError
from django.db.models import Sum, Count, F, Q, Prefetch
from django.db.models.functions import TruncDate
from django.http import HttpResponse, JsonResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import (
    MenuItem,
    MenuCategory,
    HeroSlide,
    Order,
    OrderItem,
    Reservation,
    WaiterCall,
    Customer,
    RestaurantTable,
    CafeSettings,
)

# ==============================================================================
# بخش ۱: مدیریت سشن و سبد خرید (مبتنی بر کلاس استاندارد Cart)
# ==============================================================================

def _get_cart_details(request):
    """استخراج کامل آیتم‌های سبد از کلاس Cart به همراه محاسبه قیمت کل"""
    cart = Cart(request)
    cart_items = []
    
    for item in cart:
        product = item['product']
        cart_items.append({
            'item': product,
            'product': product,
            'quantity': item['quantity'],
            'qty': item['quantity'],
            'total_price': item['total_price'],
        })
        
    return cart_items, cart.get_total_price()


def _clear_cart(request):
    """خالی کردن سبد خرید پس از ثبت موفق سفارش با متد اختصاصی کلاس Cart"""
    cart = Cart(request)
    cart.clear()


# ==============================================================================
# بخش ۲: صفحه اصلی (Home)
# ==============================================================================

def home(request):
    """صفحه منوی اصلی و معرفی کافه"""
    # دریافت خودکار شماره میز از پارامتر GET در صورت اسکن مستقیم QR
    table_param = request.GET.get('table')
    if table_param:
        clean_num = str(table_param).replace("میز", "").strip()
        request.session['table_number'] = clean_num
        request.session['is_qr_order'] = True

    slides = HeroSlide.objects.filter(is_active=True)
    categories = MenuCategory.objects.filter(is_active=True).prefetch_related(
        Prefetch('items', queryset=MenuItem.objects.filter(is_active=True))
    )
    featured_items = MenuItem.objects.filter(is_active=True, is_featured=True)
    cafe_settings = CafeSettings.load()

    session_table = request.session.get('table_number', '')

    context = {
        'slides': slides,
        'categories': categories,
        'featured_items': featured_items,
        'cafe_settings': cafe_settings,
        'settings': cafe_settings,
        'session_table': session_table,
    }
    return render(request, 'home.html', context)


# ==============================================================================
# بخش ۳: ویوهای سبد خرید (Cart Views)
# ==============================================================================

def cart_detail(request):
    """نمایش اقلام موجود در سبد خرید مشتری"""
    # ذخیره شماره میز در صورت وجود پارامتر در آدرس
    table_param = request.GET.get('table')
    if table_param:
        clean_num = str(table_param).replace("میز", "").strip()
        request.session['table_number'] = clean_num
        request.session['is_qr_order'] = True

    cart_items, total_price = _get_cart_details(request)
    session_table = request.session.get('table_number', '')

    context = {
        'cart_items': cart_items,
        'total_price': total_price,
        'session_table': session_table,
    }
    return render(request, 'orders/cart_detail.html', context)


@require_POST
def cart_add(request, product_id):
    """افزودن محصول به سبد خرید با استفاده از کلاس Cart"""
    cart = Cart(request)
    product = get_object_or_404(MenuItem, id=product_id, is_active=True)
    
    try:
        quantity = int(request.POST.get('quantity', 1))
        if quantity < 1:
            quantity = 1
    except (ValueError, TypeError):
        quantity = 1

    override = request.POST.get('override', '').strip().lower() in {'1', 'true', 'on', 'yes'}
    cart.add(product=product, quantity=quantity, override_quantity=override)
    
    messages.success(request, f"{product.name} به سبد خرید شما اضافه شد.")
    return redirect('orders:cart_detail')


@require_POST
def cart_remove(request, item_id):
    """حذف یک محصول از سبد خرید"""
    cart = Cart(request)
    product = get_object_or_404(MenuItem, id=item_id)
    cart.remove(product)
    messages.info(request, "آیتم از سبد خرید حذف شد.")
    return redirect('orders:cart_detail')


# ==============================================================================
# بخش ۴: ثبت سفارش و تسویه (Checkout)
# ==============================================================================

def _get_available_tables_list():
    """محاسبه میزهای آزاد با بررسی میزهای فعال و سفارش‌های باز"""
    settings = CafeSettings.load()
    max_tables = settings.max_active_tables or 12

    active_tables = RestaurantTable.objects.filter(
        is_active=True,
        number__lte=max_tables
    ).values_list('number', flat=True)

    active_orders_tables = Order.objects.filter(
        status__in=['pending', 'preparing', 'served']
    ).values_list('table_number', flat=True)

    occupied_numbers = set()
    for t_str in active_orders_tables:
        if t_str and t_str.startswith("میز "):
            try:
                num = int(t_str.replace("میز ", "").strip())
                occupied_numbers.add(num)
            except ValueError:
                continue

    available = [t for t in active_tables if t not in occupied_numbers]
    return sorted(available)


def order_create(request):
    """ثبت نهایی سفارش و فاکتور برای مشتری"""
    cart_items, total_price = _get_cart_details(request)
    if not cart_items:
        messages.warning(request, "سبد خرید شما خالی است.")
        return redirect('orders:cart_detail')

    # بررسی و قفل شماره میز از GET یا سشن
    table_param = request.GET.get('table')
    if table_param:
        clean_tbl = str(table_param).replace("میز", "").strip()
        request.session['table_number'] = clean_tbl
        request.session['is_qr_order'] = True

    session_table = request.session.get('table_number', '')
    is_qr_order = bool(request.session.get('is_qr_order', False) and session_table)
    available_tables = _get_available_tables_list()
    form = OrderCreateForm(request.POST or None)

    if request.method == "POST":
        selected_table = request.POST.get('table_number', '').strip()

        if not form.is_valid():
            messages.error(request, "لطفاً اطلاعات فرم سفارش را کامل و درست وارد کنید.")
        else:
            first_name = form.cleaned_data['first_name'].strip()
            last_name = (form.cleaned_data.get('last_name') or '').strip()
            phone = form.cleaned_data['phone'].strip()
            address = (form.cleaned_data.get('address') or '').strip()

            # تعیین دقیق شماره میز
            if is_qr_order and session_table:
                final_table_number = f"میز {session_table}" if not str(session_table).startswith("میز") else str(session_table)
            elif selected_table == "takeaway":
                final_table_number = "بیرون‌بر"
            elif selected_table:
                clean_num_str = selected_table.replace("میز", "").strip()
                if clean_num_str.isdigit():
                    table_num_int = int(clean_num_str)
                    if not RestaurantTable.objects.filter(number=table_num_int, is_active=True).exists():
                        messages.error(request, "میز انتخاب‌شده نامعتبر است.")
                        return render(request, 'orders/order_create.html', {
                            'form': form,
                            'cart_items': cart_items,
                            'available_tables': available_tables,
                            'session_table': session_table,
                            'is_qr_order': is_qr_order,
                            'total_price': total_price,
                        })
                    final_table_number = f"میز {table_num_int}"
                else:
                    final_table_number = "بیرون‌بر"
            else:
                final_table_number = f"میز {session_table}" if session_table else "بیرون‌بر"

            with transaction.atomic():
                customer, _ = Customer.objects.get_or_create(
                    phone=phone,
                    defaults={'first_name': first_name, 'last_name': last_name}
                )

                order = Order.objects.create(
                    customer=customer,
                    first_name=first_name,
                    last_name=last_name,
                    phone=phone,
                    table_number=final_table_number,
                    address=address if final_table_number == "بیرون‌بر" else None,
                    status='pending',
                    paid=False
                )

                items_to_create = []
                for item_data in cart_items:
                    menu_item = item_data['item']
                    qty = item_data['quantity']
                    items_to_create.append(
                        OrderItem(
                            order=order,
                            menu_item=menu_item,
                            price=menu_item.price,
                            quantity=qty
                        )
                    )

                OrderItem.objects.bulk_create(items_to_create)

                customer.order_count += 1
                customer.total_spent += total_price
                if not customer.first_order_at:
                    customer.first_order_at = timezone.now()
                customer.last_order_at = timezone.now()
                customer.save()

            _clear_cart(request)

            messages.success(request, f"سفارش شماره {order.id} با موفقیت ثبت شد.")
            return redirect('orders:order_invoice', order_id=order.id)

    context = {
        'form': form,
        'cart_items': cart_items,
        'available_tables': available_tables,
        'session_table': session_table,
        'is_qr_order': is_qr_order,
        'total_price': total_price,
    }
    return render(request, 'orders/order_create.html', context)


# ==============================================================================
# بخش ۵: لندینگ کد QR میزها
# ==============================================================================

def table_landing(request, table_uuid):
    """هنگامی که مشتری کد QR روی میز را اسکن می‌کند"""
    table = None
    if hasattr(RestaurantTable, 'uuid'):
        table = RestaurantTable.objects.filter(uuid=table_uuid, is_active=True).first()
    
    if not table:
        table = get_object_or_404(RestaurantTable, number=table_uuid, is_active=True) if str(table_uuid).isdigit() else get_object_or_404(RestaurantTable, is_active=True)

    table_label = str(table.number)
    request.session['table_number'] = table_label
    if hasattr(table, 'uuid'):
        request.session['table_uuid'] = str(table.uuid)
    request.session['is_qr_order'] = True
    
    messages.success(request, f"خوش آمدید! شما در حال ثبت سفارش برای میز {table_label} هستید.")
    return redirect('orders:cart_detail')


# ==============================================================================
# بخش ۶: داشبورد زنده میزها و مدیریت پرسنل
# ==============================================================================

@staff_member_required
def tables_dashboard(request):
    """نمای زنده وضعیت اشغال میزها و آخرین سفارش‌ها برای مدیریت و سالن‌کاران"""
    settings = CafeSettings.load()
    max_tables = settings.max_active_tables or 12

    active_tables_qs = RestaurantTable.objects.filter(
        is_active=True,
        number__lte=max_tables
    ).order_by('number')

    if active_tables_qs.exists():
        table_names = [f"میز {t.number}" for t in active_tables_qs]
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
    """تغییر چرخه وضعیت سفارش"""
    order = get_object_or_404(Order, id=order_id)
    new_status = request.POST.get('status')
    
    valid_statuses = [s[0] for s in Order.STATUS_CHOICES]
    if new_status in valid_statuses:
        order.status = new_status
        if new_status == 'completed':
            order.paid = True
        order.save()
        messages.success(request, f"وضعیت سفارش #{order.id} به '{order.get_status_display()}' تغییر کرد.")
    else:
        messages.error(request, "وضعیت ارسالی نامعتبر است.")

    return redirect(request.META.get('HTTP_REFERER', 'orders:tables_dashboard'))


# ==============================================================================
# بخش ۷: رزرو میز توسط مشتری
# ==============================================================================

def reserve_table(request):
    """ثبت درخواست رزرو میز توسط مشتری"""
    if request.method == "POST":
        customer_name = request.POST.get('customer_name', '').strip()
        phone = request.POST.get('phone', '').strip()
        guests_count = request.POST.get('guests_count', 2)
        reservation_date = request.POST.get('reservation_date')
        reservation_time = request.POST.get('reservation_time')
        table_number = request.POST.get('table_number', '').strip()
        notes = request.POST.get('notes', '').strip()

        if not customer_name or not phone or not reservation_date or not reservation_time:
            messages.error(request, "لطفاً تمام فیلدهای الزامی را تکمیل کنید.")
            return redirect('orders:reserve_table')

        Reservation.objects.create(
            customer_name=customer_name,
            phone=phone,
            guests_count=guests_count,
            reservation_date=reservation_date,
            reservation_time=reservation_time,
            table_number=table_number,
            notes=notes,
            status='pending'
        )
        messages.success(request, "درخواست رزرو شما با موفقیت ثبت شد و پس از بررسی تأیید خواهد شد.")
        return redirect('orders:cart_detail')

    settings = CafeSettings.load()
    tables = RestaurantTable.objects.filter(is_active=True).order_by('number')
    return render(request, 'orders/reserve_table.html', {'tables': tables, 'settings': settings})


# ==============================================================================
# بخش ۸: APIهای زنده فراخوانی گارسون و اعلانات
# ==============================================================================

@require_POST
def call_waiter_api(request):
    """ارسال درخواست فراخوانی گارسون از سوی مشتری روی میز"""
    table_num = request.POST.get('table_number') or request.session.get('table_number', '')
    clean_num = str(table_num).replace("میز", "").strip()
    reason = request.POST.get('reason', 'call')

    if not clean_num.isdigit():
        return JsonResponse({'status': 'error', 'message': 'شماره میز معتبر یافت نشد.'}, status=400)

    call = WaiterCall.objects.create(
        table_number=int(clean_num),
        reason=reason,
        is_resolved=False
    )
    return JsonResponse({
        'status': 'ok',
        'message': f"درخواست شما برای میز {clean_num} ثبت شد. سالن‌کار به‌زودی نزد شما می‌آید.",
        'call_id': call.id
    })


@staff_member_required
def active_waiter_calls_api(request):
    """دریافت زنده درخواست‌های جاری پرسنل"""
    calls = WaiterCall.objects.filter(is_resolved=False).order_by('-created_at')
    data = [
        {
            'id': c.id,
            'table_number': c.table_number,
            'reason_display': c.get_reason_display(),
            'created_at': c.created_at.strftime("%H:%M:%S"),
        }
        for c in calls
    ]
    return JsonResponse({'calls': data})


@staff_member_required
@require_POST
def resolve_waiter_call_api(request, call_id):
    """علامت‌گذاری رسیدگی به درخواست کافه‌من"""
    call = get_object_or_404(WaiterCall, id=call_id)
    call.is_resolved = True
    call.save()
    return JsonResponse({'status': 'ok', 'message': 'درخواست با موفقیت بسته شد.'})

def waiter_calls_live_api(request):
    """API زنده برای دریافت لیست فراخوان‌های فعال گارسون"""
    unresolved_calls = WaiterCall.objects.filter(is_resolved=False).order_by('-created_at')
    calls_data = []
    for call in unresolved_calls:
        calls_data.append({
            'id': call.id,
            'table_number': call.table_number,
            'reason_text': getattr(call, 'get_reason_display', lambda: 'فراخوان گارسون')(),
            'time': call.created_at.strftime('%H:%M') if call.created_at else ''
        })
    
    new_orders_count = Order.objects.filter(status='pending').count()
    return JsonResponse({
        'status': 'ok',
        'calls': calls_data,
        'calls_count': len(calls_data),
        'new_orders_count': new_orders_count
    })

@staff_member_required
def check_new_orders_api(request):
    """بررسی سفارش‌های جدید ثبت‌شده"""
    last_checked_str = request.GET.get('since')
    qs = Order.objects.filter(status='pending')
    
    if last_checked_str:
        try:
            since_dt = datetime.fromisoformat(last_checked_str)
            qs = qs.filter(created_at__gt=since_dt)
        except ValueError:
            pass

    orders_data = [
        {
            'id': o.id,
            'customer': o.first_name,
            'table': o.table_number,
            'created_at': o.created_at.strftime("%H:%M"),
            'total_price': o.get_total_cost_display() if hasattr(o, 'get_total_cost_display') else o.get_total_cost()
        }
        for o in qs[:10]
    ]
    return JsonResponse({'new_orders': orders_data, 'count': qs.count()})


@staff_member_required
def check_new_orders(request):
    return check_new_orders_api(request)


# ==============================================================================
# بخش ۹: فاکتور استاندارد و گزارش‌های مالی
# ==============================================================================

from .reports import get_report_data, export_xlsx, export_pdf

def order_invoice(request, order_id):
    """چاپ فاکتور استاندارد کافه با جزئیات کامل"""
    order = get_object_or_404(
        Order.objects.prefetch_related('items__menu_item'),
        id=order_id
    )
    cafe_settings = CafeSettings.load()
    return render(request, 'orders/invoice.html', {
        'order': order,
        'cafe_settings': cafe_settings,
    })


@staff_member_required
def sales_report(request):
    """داشبورد گزارش فروش روزانه و ماهانه کافه"""
    period = request.GET.get('period', 'daily')
    start_date_str = request.GET.get('start_date')
    end_date_str = request.GET.get('end_date')
    year_str = request.GET.get('year')
    start_hour = request.GET.get('start_hour') or None
    end_hour = request.GET.get('end_hour') or None

    start_date = None
    end_date = None
    year = None

    if start_date_str:
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        except ValueError:
            pass

    if end_date_str:
        try:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        except ValueError:
            pass

    if year_str and year_str.isdigit():
        year = int(year_str)

    data = get_report_data(
        period=period,
        start_date=start_date,
        end_date=end_date,
        year=year,
        start_hour=start_hour,
        end_hour=end_hour
    )

    return render(request, 'orders/sales_report.html', {
        'data': data,
        'period': period,
    })


@staff_member_required
def export_sales_excel(request):
    """خروجی اکسل گزارش فروش"""
    period = request.GET.get('period', 'daily')
    start_date_str = request.GET.get('start_date')
    end_date_str = request.GET.get('end_date')
    year_str = request.GET.get('year')
    start_hour = request.GET.get('start_hour') or None
    end_hour = request.GET.get('end_hour') or None

    start_date = None
    end_date = None
    year = None

    if start_date_str:
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        except ValueError:
            pass

    if end_date_str:
        try:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        except ValueError:
            pass

    if year_str and year_str.isdigit():
        year = int(year_str)

    data = get_report_data(
        period=period,
        start_date=start_date,
        end_date=end_date,
        year=year,
        start_hour=start_hour,
        end_hour=end_hour
    )

    excel_content = export_xlsx(data)
    response = HttpResponse(
        excel_content,
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="sales_report_{period}.xlsx"'
    return response
