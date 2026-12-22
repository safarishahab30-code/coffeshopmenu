from django.db import models
import uuid


class MenuCategory(models.Model):
    name = models.CharField("نام دسته‌بندی", max_length=80, unique=True)
    description = models.CharField("توضیح کوتاه", max_length=200, blank=True)
    sort_order = models.PositiveSmallIntegerField("ترتیب نمایش", default=0)
    is_active = models.BooleanField("فعال", default=True)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name = "دسته‌بندی"
        verbose_name_plural = "دسته‌بندی‌ها"

    def __str__(self):
        return self.name


class MenuItem(models.Model):
    category = models.ForeignKey(
        MenuCategory,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="دسته‌بندی",
    )
    name = models.CharField("نام آیتم", max_length=100)
    description = models.TextField("توضیحات", blank=True)
    price = models.PositiveIntegerField("قیمت (تومان)")
    image = models.ImageField("تصویر", upload_to="menu_items/", blank=True, null=True)
    sort_order = models.PositiveSmallIntegerField("ترتیب نمایش", default=0)
    is_active = models.BooleanField("فعال در منو", default=True)
    is_featured = models.BooleanField("پیشنهاد روز", default=False)
    created_at = models.DateTimeField("تاریخ ایجاد", auto_now_add=True)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name = "آیتم منو"
        verbose_name_plural = "آیتم‌های منو"

    def __str__(self):
        return self.name


class HeroSlide(models.Model):
    title = models.CharField("عنوان اسلاید", max_length=200, blank=True, null=True)
    description = models.TextField("توضیحات اسلاید", blank=True, null=True)
    image = models.ImageField("تصویر اسلاید", upload_to="hero_slides/")
    is_active = models.BooleanField("فعال باشد؟", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "اسلاید صفحه اصلی"
        verbose_name_plural = "اسلایدهای صفحه اصلی"

    def __str__(self):
        return self.title or f"اسلاید #{self.id}"


class Customer(models.Model):
    first_name = models.CharField("نام", max_length=50)
    last_name = models.CharField("نام خانوادگی", max_length=50, blank=True)
    phone = models.CharField("شماره تماس", max_length=15, unique=True)
    order_count = models.PositiveIntegerField("تعداد سفارش‌ها", default=0)
    total_spent = models.PositiveBigIntegerField("کل خرید (تومان)", default=0)
    first_order_at = models.DateTimeField("اولین سفارش", null=True, blank=True)
    last_order_at = models.DateTimeField("آخرین سفارش", null=True, blank=True)
    created_at = models.DateTimeField("تاریخ عضویت", auto_now_add=True)

    class Meta:
        ordering = ["-last_order_at", "-created_at"]
        verbose_name = "مشتری باشگاه مشتریان"
        verbose_name_plural = "باشگاه مشتریان"

    def __str__(self):
        return f"{self.first_name} {self.last_name}".strip() + f" - {self.phone}"


class Order(models.Model):
    customer = models.ForeignKey(
        Customer, on_delete=models.SET_NULL, related_name="orders",
        null=True, blank=True, verbose_name="مشتری",
    )
    STATUS_CHOICES = [
        ('pending', 'جدید'),
        ('preparing', 'در حال آماده‌سازی'),
        ('served', 'آماده'),
        ('completed', 'تسویه‌شده'),
        ('cancelled', 'لغو شده'),
    ]

    first_name = models.CharField("نام", max_length=50)
    last_name = models.CharField("نام خانوادگی", max_length=50, blank=True, null=True)
    phone = models.CharField("شماره تماس", max_length=15)
    table_number = models.CharField("شماره میز / مکان", max_length=20, blank=True, null=True)
    address = models.TextField("آدرس تحویل", blank=True, null=True)
    created_at = models.DateTimeField("تاریخ ثبت سفارش", auto_now_add=True)
    paid = models.BooleanField("پرداخت شده", default=False)
    status = models.CharField(
        "وضعیت سفارش",
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "سفارش"
        verbose_name_plural = "سفارش‌ها"

    def __str__(self):
        return f"سفارش شماره {self.id} - {self.first_name}"

    def get_total_cost(self):
        return sum(item.get_cost() for item in self.items.all())

    def get_total_cost_display(self):
        return f"{self.get_total_cost():,}"


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        related_name="items",
        on_delete=models.CASCADE,
        verbose_name="سفارش"
    )
    menu_item = models.ForeignKey(
        MenuItem,
        on_delete=models.CASCADE,
        verbose_name="آیتم منو"
    )
    price = models.PositiveIntegerField("قیمت در زمان خرید")
    quantity = models.PositiveIntegerField("تعداد", default=1)

    class Meta:
        verbose_name = "آیتم سفارش"
        verbose_name_plural = "آیتم‌های سفارش"

    def __str__(self):
        return f"{self.quantity} عدد از {self.menu_item.name}"

    def get_cost(self):
        price = self.price
        if price is None:
            price = getattr(self.menu_item, 'price', 0) or 0
        quantity = self.quantity or 0
        return price * quantity

    def get_cost_display(self):
        return f"{self.get_cost():,}"

    def get_price_display(self):
        return f"{self.price:,}"


class CafeSettings(models.Model):
    phone = models.CharField(max_length=20, verbose_name="تلفن سفارش", blank=True, null=True)
    instagram = models.CharField(max_length=100, verbose_name="اینستاگرام", blank=True, null=True)
    working_hours = models.CharField(max_length=255, verbose_name="ساعات کاری", blank=True, null=True)
    address = models.TextField(verbose_name="آدرس کافه", blank=True, null=True)
    # فیلد جدید و کارآمد برای تعیین سقف تعداد میز فعال کافه توسط سوپریوزر
    max_active_tables = models.PositiveSmallIntegerField(default=12, verbose_name="تعداد کل میزهای فعال کافه")

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, created = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return "تنظیمات وب‌سایت کافه"

    class Meta:
        verbose_name = "تنظیمات کافه"
        verbose_name_plural = "تنظیمات کافه"


class Reservation(models.Model):
    STATUS_CHOICES = [
        ('pending', 'در انتظار تأیید کافه'),
        ('confirmed', 'تأیید شده'),
        ('rejected', 'رد شده'),
        ('cancelled', 'لغو شده'),
        ('completed', 'انجام شده'),
    ]

    customer_name = models.CharField("نام و نام خانوادگی", max_length=100)
    phone = models.CharField("شماره تماس", max_length=15)
    guests_count = models.PositiveSmallIntegerField("تعداد نفرات", default=2)
    reservation_date = models.DateField("تاریخ رزرو")
    reservation_time = models.TimeField("ساعت رزرو")
    table_number = models.CharField("میز درخواستی / تعیین‌شده", max_length=20, blank=True, null=True)
    notes = models.TextField("یادداشت یا درخواست خاص", blank=True, null=True)
    status = models.CharField("وضعیت رزرو", max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField("زمان ثبت درخواست", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "رزرو میز"
        verbose_name_plural = "رزروهای میز"

    def __str__(self):
        return f"رزرو {self.customer_name} برای {self.reservation_date} ساعت {self.reservation_time}"


class WaiterCall(models.Model):
    REASON_CHOICES = [
        ('call', 'سفارش جدید / راهنمایی'),
        ('bill', 'درخواست صورت‌حساب'),
        ('clean', 'تمیز کردن میز'),
    ]

    table_number = models.PositiveIntegerField(verbose_name="شماره میز")
    reason = models.CharField(max_length=20, choices=REASON_CHOICES, default='call', verbose_name="نوع درخواست")
    is_resolved = models.BooleanField(default=False, verbose_name="رسیدگی شد؟")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="زمان ثبت")

    class Meta:
        ordering = ['-created_at']
        verbose_name = "فراخوانی کافه‌من"
        verbose_name_plural = "فراخوانی‌های کافه‌من"

    def __str__(self):
        return f"میز {self.table_number} - {self.get_reason_display()}"
import uuid

from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
class RestaurantTable(models.Model):
    number = models.PositiveIntegerField(unique=True, verbose_name="شماره میز")
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, null=True, blank=True)
    capacity = models.PositiveIntegerField(default=4, verbose_name="ظرفیت")
    is_active = models.BooleanField(default=True, verbose_name="فعال")
    ...

    # ارتباط با کارمند (Staff)
    assigned_staff = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_tables",
        limit_choices_to={'is_staff': True}, # فقط کاربران کارمند نمایش داده شوند
        verbose_name="سالن‌کار مسئول"
    )

    class Meta:
        verbose_name = "میز"
        verbose_name_plural = "میزها"
        ordering = ['number']

    def __str__(self):
        staff_name = self.assigned_staff.username if self.assigned_staff else "بدون مسئول"
        return f"میز {self.number} ({staff_name})"

    def clean(self):
        super().clean()
        # سقف مجاز میز برای هر کارمند (مثلاً حداکثر ۳ یا ۴ میز)
        MAX_TABLES_PER_STAFF = 4
        
        if self.assigned_staff:
            # تعداد میزهای فعلی اختصاص یافته به این کارمند (به جز خود این میز در حالت ادیت)
            current_tables_count = RestaurantTable.objects.filter(
                assigned_staff=self.assigned_staff
            ).exclude(pk=self.pk).count()

            if current_tables_count >= MAX_TABLES_PER_STAFF:
                raise ValidationError({
                    'assigned_staff': f"کاربر {self.assigned_staff.username} در حال حاضر {current_tables_count} میز دارد. حداکثر سقف مجاز برای هر سالن‌کار {MAX_TABLES_PER_STAFF} میز است!"
                })
