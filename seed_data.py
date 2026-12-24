import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from orders.models import MenuCategory, MenuItem

print('در حال پاکسازی دادههای قبلی...')
MenuItem.objects.all().delete()
MenuCategory.objects.all().delete()

print('ایجاد دستهبندیها...')
c1 = MenuCategory.objects.create(name='نوشیدنی گرم', description='انواع قهوه و چای', sort_order=1)
c2 = MenuCategory.objects.create(name='دسر و کیک', description='کیکهای تازه روز', sort_order=2)

print('ایجاد یتمهای منو...')
MenuItem.objects.create(
    category=c1,
    name='لاته ویژه',
    description='اسپرسو به همراه شیر بخارداده شده و فوم نرم',
    price=130000,
    is_active=True,
    sort_order=1
)
MenuItem.objects.create(
    category=c1,
    name='مریکانو',
    description='اسپرسو رقیق شده با ب داغ',
    price=95000,
    is_active=True,
    sort_order=2
)
MenuItem.objects.create(
    category=c2,
    name='کیک شکلاتی',
    description='کیک شکلاتی خیس با سس گاناش',
    price=140000,
    is_active=True,
    sort_order=1
)

print('دادههای نمونه با موفقیت اضافه شدند!')
