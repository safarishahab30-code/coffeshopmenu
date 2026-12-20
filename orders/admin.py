# orders/admin.py
from django.contrib import admin
from django.utils.html import format_html
from .models import (
    MenuCategory,
    MenuItem,
    HeroSlide,
    Order,
    OrderItem,
    CafeSettings,
    Reservation,
)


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
        'mark_as_preparing',
        'mark_as_served',
        'mark_as_completed_and_paid',
        'mark_as_paid',
    ]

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
            'pending': ('#fef3c7', '#92400e', 'در انتظار بررسی'),
            'preparing': ('#dbeafe', '#1e40af', 'در حال آماده‌سازی'),
            'served': ('#ede9fe', '#5b21b6', 'تحویل داده شده (روی میز)'),
            'completed': ('#dcfce7', '#166534', 'تسویه و بسته شده'),
            'cancelled': ('#fee2e2', '#991b1b', 'لغو شده'),
        }
        bg, fg, label = colors.get(obj.status, ('#f3f4f6', '#374151', obj.status))
        return format_html(
            '<span style="background-color: {}; color: {}; padding: 4px 10px; border-radius: 9999px; font-weight: bold; font-size: 12px;">{}</span>',
            bg, fg, label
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
            '<a class="button" style="background:#2563eb; color:white; padding:4px 10px; border-radius:4px; font-size:11px; text-decoration:none;" href="{}">بررسی</a>',
            f"{obj.id}/change/"
        )

    # اکشن‌های گروهی
    @admin.action(description="تغییر وضعیت به: در حال آماده‌سازی")
    def mark_as_preparing(self, request, queryset):
        queryset.update(status='preparing')

    @admin.action(description="تغییر وضعیت به: تحویل به میز (سفارش روی میز)")
    def mark_as_served(self, request, queryset):
        queryset.update(status='served')

    @admin.action(description="تسویه حساب و بستن سفارش (تخلیه میز)")
    def mark_as_completed_and_paid(self, request, queryset):
        queryset.update(status='completed', paid=True)

    @admin.action(description="علامت‌گذاری به عنوان: تسویه‌شده")
    def mark_as_paid(self, request, queryset):
        queryset.update(paid=True)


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
