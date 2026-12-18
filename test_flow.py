import os
import django

# تنظیم محیط جنگو برای اجرای اسکریپت مستقل
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from orders.models import MenuCategory, MenuItem, Order, OrderItem

def run_cafe_workflow_test():
    print("=" * 60)
    print("شروع تست جامع صفر تا صد جریان سفارشات کافه دنج...")
    print("=" * 60)

    # گام ۱: بررسی دیتابیس و دسته‌بندی‌ها
    print("\n[گام 1] بررسی دسته‌بندی‌ها و آیتم‌های منو در دیتابیس...")
    categories = MenuCategory.objects.all()
    if not categories.exists():
        print("❌ هیچ دسته‌بندی‌ای در دیتابیس یافت نشد! لطفاً ابتدا از ادمین یا اسکریپت اولیه داده اضافه کنید.")
        return
    
    for cat in categories:
        print(f"👉 دسته‌بندی: {cat.name} (تعداد آیتم‌ها: {cat.items.count()})")
        for item in cat.items.all():
            print(f"   - محصول: {item.name} | قیمت: {item.price} تومان")

    # انتخاب یک آیتم تستی (مثلاً اولین آیتم موجود)
    sample_item = MenuItem.objects.filter(is_active=True).first()
    if not sample_item:
        print("❌ هیچ آیتم فعالی در منو یافت نشد!")
        return
    print(f"\n✅ محصول نمونه برای تست انتخاب شد: {sample_item.name} (قیمت: {sample_item.price})")

    # گام ۲: ثبت سفارش اولیه (افزودن به سبد خرید)
    print("\n[گام 2] شبیه‌سازی افزودن به سبد خرید (ایجاد یا به‌روزرسانی سفارش)...")
    # فرض می‌کنیم یک سفارش با وضعیت در حال انتظار (paid=False) داریم
    order, created = Order.objects.get_or_create(paid=False)
    if created:
        print("🛒 یک سبد خرید (سفارش) جدید ایجاد شد.")
    else:
        print("🛒 سبد خرید قبلی بازیابی شد.")

    # افزودن آیتم به سبد
    order_item, item_created = OrderItem.objects.get_or_create(
        order=order,
        menu_item=sample_item,
        defaults={'price': sample_item.price, 'quantity': 1}
    )
    if not item_created:
        order_item.quantity += 1
        order_item.save()
        print(f"🔄 محصول تکراری بود؛ تعداد آن به {order_item.quantity} افزایش یافت.")
    else:
        print(f"➕ محصول با تعداد 1 به سبد خرید اضافه شد.")

    # گام ۳: تغییر تعداد (مثلاً تنظیم روی 3 عدد)
    print("\n[گام 3] تست تغییر تعداد اقلام در سبد خرید...")
    order_item.quantity = 3
    order_item.save()
    print(f"✏️ تعداد محصول '{sample_item.name}' به {order_item.quantity} تغییر یافت.")
    print(f"💰 قیمت کل این ردیف: {order_item.get_cost()} تومان")

    # گام ۴: تسویه حساب (پرداخت)
    print("\n[گام 4] شبیه‌سازی فرآیند تسویه حساب...")
    order.paid = True
    order.save()
    print(f"💳 سفارش ثبت‌شده با موفقیت علامت‌گذاری شد به عنوان: پرداخت‌شده (Paid = {order.paid})")

    # گام ۵: منصرف شدن و پاک کردن / حذف سفارش یا آیتم
    print("\n[گام 5] شبیه‌سازی انصراف و پاک کردن سفارش/آیتم...")
    # برای تست پاک کردن، یک سفارش جدید باز ایجاد می‌کنیم تا پاک کردن سبد خرید را تست کنیم
    cancel_order, _ = Order.objects.get_or_create(paid=False)
    cancel_item, _ = OrderItem.objects.get_or_create(
        order=cancel_order,
        menu_item=sample_item,
        defaults={'price': sample_item.price, 'quantity': 2}
    )
    print(f"🗑️ سبد خرید جدید با یک آیتم ایجاد شد. اکنون اقدام به حذف آیتم (انصراف) می‌کنیم...")
    cancel_item.delete()
    print("✅ آیتم با موفقیت از سبد خرید حذف شد.")
    
    # اگر خواستیم کل سبد خرید را پاک کنیم:
    cancel_order.delete()
    print("✅ کل سفارش/سبد خرید لغو و پاکسازی شد.")

    print("\n" + "=" * 60)
    print("🎉 تست صفر تا صد جریان کافه با موفقیت به پایان رسید!")
    print("=" * 60)

if __name__ == '__main__':
    run_cafe_workflow_test()
