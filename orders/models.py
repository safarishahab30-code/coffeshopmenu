from django.db import models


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
        verbose_name="دسته‌بندی"
    )
    name = models.CharField("نام آیتم", max_length=100)
    description = models.TextField("توضیحات", blank=True)
    price = models.PositiveIntegerField("قیمت (تومان)")
    image = models.ImageField("تصویر", upload_to="menu_items/", blank=True, null=True)
    sort_order = models.PositiveSmallIntegerField("ترتیب نمایش", default=0)
    is_active = models.BooleanField("فعال در منو", default=True)
    created_at = models.DateTimeField("تاریخ ایجاد", auto_now_add=True)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name = "آیتم منو"
        verbose_name_plural = "آیتم‌های منو"

    def __str__(self):
        return self.name


class Order(models.Model):
    first_name = models.CharField("نام", max_length=50)
    last_name = models.CharField("نام خانوادگی", max_length=50)
    phone = models.CharField("شماره تماس", max_length=15)
    address = models.TextField("آدرس تحویل")
    created_at = models.DateTimeField("تاریخ ثبت سفارش", auto_now_add=True)
    paid = models.BooleanField("پرداخت شده", default=False)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "سفارش"
        verbose_name_plural = "سفارش‌ها"

    def __str__(self):
        return f"سفارش شماره {self.id} - {self.first_name} {self.last_name}"

    def get_total_cost(self):
        return sum(item.get_cost() for item in self.items.all())


class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name="items", on_delete=models.CASCADE, verbose_name="سفارش")
    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE, verbose_name="آیتم منو")
    price = models.PositiveIntegerField("قیمت در زمان خرید")
    quantity = models.PositiveIntegerField("تعداد", default=1)

    def __str__(self):
        return f"{self.quantity} عدد از {self.menu_item.name}"

    def get_cost(self):
        return self.price * self.quantity
class HeroSlide(models.Model):
    title = models.CharField(max_length=200, blank=True, null=True, verbose_name="عنوان اسلاید")
    description = models.TextField(blank=True, null=True, verbose_name="توضیحات اسلاید")
    image = models.ImageField(upload_to='hero_slides/', verbose_name="تصویر اسلاید")
    is_active = models.BooleanField(default=True, verbose_name="فعال باشد؟")
    created_at = models.DateTimeField(auto_now_add=True)
    is_featured = models.BooleanField("پیشنهاد روز", default=False)

    def __str__(self):
        return self.title or f"اسلاید #{self.id}"
