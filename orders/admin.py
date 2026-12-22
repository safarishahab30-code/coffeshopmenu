# orders/admin.py
from datetime import date
import jdatetime

from django.contrib import admin
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse, HttpResponseNotAllowed, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html
from .models import (
    MenuCategory,
    MenuItem,
    HeroSlide,
    Order,
    OrderItem,
    CafeSettings,
    Reservation,
    Customer,
)
from .reports import export_pdf, export_xlsx, get_report_data


# -------------------------------------------------------------
# ۱. مدیریت دسته‌بندی‌های منو
# -------------------------------------------------------------
class MenuHistoryAdmin(admin.ModelAdmin):
    def get_deleted_objects(self, objs, request):
        deleted, counts, permissions, protected = super().get_deleted_objects(objs, request)
        items = OrderItem.objects.filter(**{self.history_lookup: objs})
        protected.extend(str(item) for item in items.select_related("menu_item"))
        return deleted, counts, permissions, protected


@admin.register(MenuCategory)
class MenuCategoryAdmin(MenuHistoryAdmin):
    history_lookup = "menu_item__category__in"
    list_display = ('name', 'sort_order', 'is_active')
    list_editable = ('sort_order', 'is_active')
    search_fields = ('name',)
    list_filter = ('is_active',)


# -------------------------------------------------------------
# ۲. مدیریت آیتم‌های منو
# -------------------------------------------------------------
@admin.register(MenuItem)
class MenuItemAdmin(MenuHistoryAdmin):
    history_lookup = "menu_item__in"
    list_display = ('name', 'category', 'price_display', 'is_active', 'is_featured', 'sort_order')
    list_editable = ('is_active', 'is_featured', 'sort_order')
    list_filter = ('category', 'is_active', 'is_featured')
    search_fields = ('name', 'description')

    @admin.display(description="قیمت (تومان)")
    def price_display(self, obj):
        return f"{obj.price:,.0f} تومان"


# -------------------------------------------------------------
# ۳. مدیریت آیتم‌های سفارش (Inline داخل خود صفحه سفارش)
# -------------------------------------------------------------
class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('menu_item', 'price', 'quantity', 'item_total_display')
    can_delete = False

    @admin.display(description="جمع ردیف")
    def item_total_display(self, obj):
        cost = obj.get_cost() if obj else 0
        return f"{cost:,.0f} تومان"


# -------------------------------------------------------------
# ۴. مدیریت اصلی سفارش‌ها
# -------------------------------------------------------------
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    change_list_template = "admin/orders/order/change_list.html"
    change_form_template = "admin/orders/order/change_form.html"
    list_display = (
        'id',
        'customer_name',
        'table_display',
        'status_badge',
        'paid_badge',
        'total_cost_display',
        'created_at_display',
        'quick_actions',
    )
    list_filter = ('status', 'paid', 'created_at', 'table_number')
    search_fields = ('id', 'first_name', 'last_name', 'phone', 'table_number')
    ordering = ('-created_at',)
    list_per_page = 20
    inlines = [OrderItemInline]

    actions = [
        'mark_as_pending',
        'mark_as_preparing',
        'mark_as_served',
        'mark_as_completed_and_paid',
        'mark_as_paid',
        'mark_as_cancelled',
    ]

    def get_urls(self):
        custom_urls = [
            path(
                "sales-report/",
                self.admin_site.admin_view(self.sales_report_view),
                name="orders_order_sales_report",
            ),
            path(
                "<path:object_id>/set-status/",
                self.admin_site.admin_view(self.set_status_view),
                name="orders_order_set_status",
            ),
            path(
                "<path:object_id>/invoice/",
                self.admin_site.admin_view(self.invoice_view),
                name="orders_order_invoice",
            ),
        ]
        return custom_urls + super().get_urls()

    @admin.display(description="مشتری")
    def customer_name(self, obj):
        return f"{obj.first_name} {obj.last_name or ''}".strip()

    @admin.display(description="محل / شماره میز")
    def table_display(self, obj):
        num = (obj.table_number or "").strip()
        if not num or num in ["-", "بیرون‌بر", "takeaway"]:
            return format_html(
                '<span style="background-color: #f3f4f6; color: #4b5563; padding: 3px 8px; border-radius: 6px; font-weight: bold; font-size: 12px;">بیرون‌بر</span>'
            )
        return format_html(
            '<span style="background-color: #eff6ff; color: #1d4ed8; padding: 3px 8px; border-radius: 6px; font-weight: bold; font-size: 12px;">{}</span>',
            num
        )

    @admin.display(description="وضعیت سفارش")
    def status_badge(self, obj):
        colors = {
            'pending': ('#fef3c7', '#92400e', 'جدید'),
            'preparing': ('#dbeafe', '#1e40af', 'در حال آماده‌سازی'),
            'served': ('#ede9fe', '#5b21b6', 'آماده'),
            'completed': ('#dcfce7', '#166534', 'تسویه‌شده'),
            'cancelled': ('#fee2e2', '#991b1b', 'لغو شده'),
        }
        bg, fg, label = colors.get(obj.status, ('#f3f4f6', '#374151', obj.status))
        return format_html(
            '<span data-order-id="{}" data-status="{}" data-status-url="{}" style="background-color: {}; color: {}; padding: 4px 10px; border-radius: 9999px; font-weight: bold; font-size: 12px;">{}</span>',
            obj.pk,
            obj.status,
            reverse("admin:orders_order_set_status", args=[obj.pk]),
            bg,
            fg,
            label,
        )

    @admin.display(description="وضعیت پرداخت")
    def paid_badge(self, obj):
        return format_html('<span style="color: {}; font-weight: bold;">{}</span>',
                           "#16a34a" if obj.paid else "#dc2626",
                           "✔ تسویه‌شده" if obj.paid else "✖ تسویه‌نشده")

    @admin.display(description="مبلغ کل سفارش")
    def total_cost_display(self, obj):
        return f"{obj.get_total_cost():,.0f} تومان"

    @admin.display(description="زمان ثبت")
    def created_at_display(self, obj):
        return obj.created_at.strftime("%H:%M - %Y/%m/%d")

    @admin.display(description="جزئیات")
    def quick_actions(self, obj):
        return format_html(
            '<a class="button" style="background:#2563eb; color:white; padding:4px 10px; border-radius:4px; font-size:11px; text-decoration:none;" href="{}">بررسی</a> '
            '<a class="button" style="background:#176452; color:white; padding:4px 10px; border-radius:4px; font-size:11px; text-decoration:none;" target="_blank" href="{}">فاکتور</a>',
            reverse("admin:orders_order_change", args=[obj.pk]),
            reverse("admin:orders_order_invoice", args=[obj.pk]),
        )

    # اکشن‌های گروهی
    @admin.action(description="تغییر وضعیت به: جدید")
    def mark_as_pending(self, request, queryset):
        queryset.update(status='pending')

    @admin.action(description="تغییر وضعیت به: در حال آماده‌سازی")
    def mark_as_preparing(self, request, queryset):
        queryset.update(status='preparing')

    @admin.action(description="تغییر وضعیت به: آماده")
    def mark_as_served(self, request, queryset):
        queryset.update(status='served')

    @admin.action(description="تسویه حساب و بستن سفارش (تخلیه میز)")
    def mark_as_completed_and_paid(self, request, queryset):
        queryset.update(status='completed', paid=True)

    @admin.action(description="علامت‌گذاری به عنوان: تسویه‌شده")
    def mark_as_paid(self, request, queryset):
        queryset.update(paid=True)

    @admin.action(description="تغییر وضعیت به: لغو شده")
    def mark_as_cancelled(self, request, queryset):
        queryset.update(status='cancelled')

    def set_status_view(self, request, object_id):
        order = get_object_or_404(Order, pk=object_id)
        if not self.has_change_permission(request, order):
            raise PermissionDenied
        if request.method != "POST":
            return HttpResponseNotAllowed(["POST"])

        new_status = request.POST.get("status")
        if new_status not in dict(Order.STATUS_CHOICES):
            if request.headers.get("x-requested-with") == "XMLHttpRequest":
                return JsonResponse({"ok": False, "error": "وضعیت نامعتبر است."}, status=400)
            messages.error(request, "وضعیت نامعتبر است.")
            return redirect("admin:orders_order_changelist")

        order.status = new_status
        update_fields = ["status"]
        if new_status == "completed":
            order.paid = True
            update_fields.append("paid")
        order.save(update_fields=update_fields)

        if request.headers.get("x-requested-with") == "XMLHttpRequest":
            return JsonResponse({
                "ok": True,
                "status": order.status,
                "status_label": order.get_status_display(),
            })
        messages.success(request, f"وضعیت سفارش #{order.pk} به «{order.get_status_display()}» تغییر کرد.")
        return redirect("admin:orders_order_changelist")

    def invoice_view(self, request, object_id):
        order = get_object_or_404(
            Order.objects.select_related("customer").prefetch_related("items__menu_item"),
            pk=object_id,
        )
        if not self.has_view_permission(request, order):
            raise PermissionDenied
        return render(
            request,
            "admin/orders/order/invoice.html",
            {
                "order": order,
                "cafe_settings": CafeSettings.load(),
                "printed_at": timezone.localtime(),
            },
        )
    def sales_report_view(self, request):
        if not self.has_view_permission(request):
            raise PermissionDenied

        period = request.GET.get("period", "daily")
        if period not in ("daily", "monthly"):
            period = "daily"

        import jdatetime
        j_today = jdatetime.date.fromgregorian(date=timezone.localdate())
        start_date = None
        end_date = None
        year = j_today.year

        # دریافت فیلترهای ساعت (در صورت انتخاب توسط کاربر)
        start_hour = request.GET.get("start_hour", "")
        end_hour = request.GET.get("end_hour", "")

        if period == "daily":
            start_str = request.GET.get("start", "")
            end_str = request.GET.get("end", "")
            try:
                if start_str:
                    parts = list(map(int, start_str.split('-')))
                    start_date = jdatetime.date(parts[0], parts[1], parts[2]).togregorian()
                else:
                    start_date = jdatetime.date(j_today.year, j_today.month, 1).togregorian()
            except Exception:
                start_date = jdatetime.date(j_today.year, j_today.month, 1).togregorian()
            
            try:
                if end_str:
                    parts = list(map(int, end_str.split('-')))
                    end_date = jdatetime.date(parts[0], parts[1], parts[2]).togregorian()
                else:
                    end_date = timezone.localdate()
            except Exception:
                end_date = timezone.localdate()

            if start_date > end_date:
                start_date, end_date = end_date, start_date
        else:
            try:
                year = int(request.GET.get("year", j_today.year))
            except (TypeError, ValueError):
                year = j_today.year
            year = max(1380, min(1500, year))

        # ارسال پارامترهای ساعت به تابع گزارش‌گیری
        data = get_report_data(
            period=period,
            start_date=start_date,
            end_date=end_date,
            year=year,
            start_hour=start_hour if start_hour.isdigit() else None,
            end_hour=end_hour if end_hour.isdigit() else None,
        )

        export_format = request.GET.get("export")
        if export_format in ("xlsx", "pdf"):
            if export_format == "xlsx":
                content = export_xlsx(data)
                response = HttpResponse(
                    content,
                    content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
                response["Content-Disposition"] = f'attachment; filename="sales-report-{j_today:%Y%m%d}.xlsx"'
            else:
                content = export_pdf(data)
                response = HttpResponse(content, content_type="application/pdf")
                response["Content-Disposition"] = f'attachment; filename="sales-report-{j_today:%Y%m%d}.pdf"'
            return response

        params = request.GET.copy()
        params.pop("export", None)
        context = {
            **data,
            "export_query": params.urlencode(),
            "available_years": range(j_today.year - 5, j_today.year + 2),
            "start_hour": start_hour,
            "end_hour": end_hour,
        }
        return render(request, "admin/orders/order/sales_report.html", context)

# -------------------------------------------------------------
# ۵. مدیریت رزرو میزها
# -------------------------------------------------------------
from django.utils.html import format_html

@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'customer_name',
        'phone_call_link',   # شماره تماس با قابلیت لمس و تماس فوری
        'guests_count',
        'reservation_date',
        'reservation_time',
        'table_number',
        'status_badge',
        'created_at_display',
    )
    # با کلیک روی ID یا نام مشتری، وارد صفحه جزئیات رزرو می‌شود
    list_display_links = ('id', 'customer_name')

    list_filter = ('status', 'reservation_date', 'table_number')
    search_fields = ('customer_name', 'phone', 'table_number', 'notes')
    ordering = ('-reservation_date', '-reservation_time')
    list_per_page = 20

    actions = ['mark_as_confirmed', 'mark_as_completed', 'mark_as_rejected']

    @admin.display(description='شماره تماس (تماس فوری)')
    def phone_call_link(self, obj):
        if obj.phone:
            return format_html('<a href="tel:{}" dir="ltr" style="font-weight: bold; color: #2563eb;">📞 {}</a>', obj.phone, obj.phone)
        return "-"

    @admin.display(description="وضعیت رزرو")
    def status_badge(self, obj):
        colors = {
            'pending': ('#fef3c7', '#92400e', 'در انتظار تأیید'),
            'confirmed': ('#dbeafe', '#1e40af', 'تأیید شده'),
            'completed': ('#dcfce7', '#166534', 'انجام شده'),
            'rejected': ('#fee2e2', '#991b1b', 'رد شده'),
            'cancelled': ('#f3f4f6', '#4b5563', 'لغو شده'),
        }
        bg, fg, label = colors.get(obj.status, ('#f3f4f6', '#374151', obj.status))
        return format_html(
            '<span style="background-color: {}; color: {}; padding: 4px 10px; border-radius: 9999px; font-weight: bold; font-size: 12px;">{}</span>',
            bg, fg, label
        )

    @admin.display(description="زمان ثبت")
    def created_at_display(self, obj):
        return obj.created_at.strftime("%H:%M - %Y/%m/%d")

    @admin.action(description="تأیید رزروهای انتخابی")
    def mark_as_confirmed(self, request, queryset):
        queryset.update(status='confirmed')

    @admin.action(description="تغییر وضعیت به انجام‌شده")
    def mark_as_completed(self, request, queryset):
        queryset.update(status='completed')

    @admin.action(description="رد رزروهای انتخابی")
    def mark_as_rejected(self, request, queryset):
        queryset.update(status='rejected')


# -------------------------------------------------------------
# ۶. اسلایدر صفحه اصلی و تنظیمات کافه
# -------------------------------------------------------------
@admin.register(HeroSlide)
class HeroSlideAdmin(admin.ModelAdmin):
    list_display = ('title', 'is_active', 'created_at')
    list_filter = ('is_active',)


@admin.register(CafeSettings)
class CafeSettingsAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'phone', 'instagram', 'working_hours')

    def has_add_permission(self, request):
        return not CafeSettings.objects.exists()


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("customer_name", "phone", "order_count", "total_spent_display", "last_order_at")
    search_fields = ("first_name", "last_name", "phone")
    ordering = ("-last_order_at", "-created_at")
    list_per_page = 30

    @admin.display(description="نام مشتری")
    def customer_name(self, obj):
        return f"{obj.first_name} {obj.last_name}".strip()

    @admin.display(description="مجموع خرید")
    def total_spent_display(self, obj):
        return f"{obj.total_spent:,.0f} تومان"
from django.contrib import admin
from .models import RestaurantTable, CafeSettings
@admin.register(RestaurantTable)
class RestaurantTableAdmin(admin.ModelAdmin):
    list_display = ('number', 'capacity', 'assigned_staff', 'is_active')
    list_filter = ('is_active', 'assigned_staff')
    search_fields = ('number', 'assigned_staff__username')
    ordering = ('number',)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(assigned_staff=request.user)

    def get_readonly_fields(self, request, obj=None):
        # هنگام افزودن میز جدید (obj is None)، شماره میز باید قابل نوشتن باشد
        if obj is None:
            if not request.user.is_superuser:
                return ['assigned_staff']
            return []
        
        # هنگام ویرایش میز موجود
        if not request.user.is_superuser:
            return ['assigned_staff', 'number']
        return []
