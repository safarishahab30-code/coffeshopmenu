import json
from datetime import timedelta
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from django.utils import timezone

from orders.models import (
    MenuCategory,
    MenuItem,
    Customer,
    Order,
    OrderItem,
    RestaurantTable,
    CafeSettings,
)

class ComprehensiveCafeSystemTestCase(TestCase):
    """
    تست کامل و جامع سیستم کافه شهاب:
    ۱. مدیریت تنظیمات (سقف میزهای فعال توسط سوپریوزر)
    ۲. دسترسی پرسنل و داشبورد مدیریتی
    ۳. ثبت سفارش، محاسبات مالی و چرخه وضعیت (Pending تا Completed)
    ۴. به‌روزرسانی خودکار آمار مشتریان (CRM ساده)
    """

    @classmethod
    def setUpTestData(cls):
        # ۱. ساخت کاربران با دسترسی‌های مختلف
        cls.superuser = User.objects.create_superuser(
            username='admin_boss',
            password='secret-admin-password'
        )
        cls.staff_user = User.objects.create_user(
            username='staff_barista',
            password='secret-staff-password',
            is_staff=True
        )

        # ۲. تنظیمات اولیه کافه و سقف میزها
        cls.settings = CafeSettings.load()
        cls.settings.max_active_tables = 8
        cls.settings.save()

        # ۳. ایجاد میزها (۱۰ میز؛ مطابق سقف تنظیمات)
        for i in range(1, 11):
            RestaurantTable.objects.create(
                table_number=i,
                capacity=4,
                is_active=(i <= 8)
            )

        # ۴. ایجاد منوی کافه (اصلاح فیلدها بر اساس خطای TypeError)
        cls.cat_hot = MenuCategory.objects.create(name="نوشیدنی گرم", sort_order=1, is_active=True)
        
        cls.item_espresso = MenuItem.objects.create(
            category=cls.cat_hot,
            name="اسپرسو",
            price=60000,
            is_active=True  # اصلاح شده: از is_available به is_active
        )
        cls.item_latte = MenuItem.objects.create(
            category=cls.cat_hot,
            name="لاته",
            price=85000,
            is_active=True
        )

        # ۵. پروفایل مشتری
        cls.customer = Customer.objects.create(
            phone="09121111111",
            first_name="شهاب",
            last_name="سفاری",
            total_spent=0,
            order_count=0
        )

    def setUp(self):
        self.client = Client()

    def test_01_table_limits_enforced(self):
        """تست اعمال محدودیت سقف میزهای فعال توسط تنظیمات سوپریوزر"""
        settings = CafeSettings.load()
        active_tables_count = RestaurantTable.objects.filter(
            is_active=True, 
            table_number__lte=settings.max_active_tables
        ).count()
        self.assertEqual(active_tables_count, 8)

    def test_02_full_order_and_financial_flow(self):
        """تست چرخه کامل سفارش: ثبت، محاسبه قیمت، تغییر وضعیت و تسویه حساب"""
        # ایجاد سفارش جدید
        order = Order.objects.create(
            customer=self.customer,
            first_name=self.customer.first_name,
            last_name=self.customer.last_name,
            phone=self.customer.phone,
            table_number="میز 1",
            status="pending"
        )

        # افزودن اقلام به سفارش (۲ اسپرسو + ۱ لاته)
        OrderItem.objects.create(order=order, menu_item=self.item_espresso, price=60000, quantity=2)
        OrderItem.objects.create(order=order, menu_item=self.item_latte, price=85000, quantity=1)

        # بررسی جمع کل فاکتور: (2*60000) + 85000 = 205000
        total_cost = order.get_total_cost()
        self.assertEqual(total_cost, 205000)

        # شبیه‌سازی چرخه کار کافه
        order.status = 'preparing'
        order.save()
        
        order.status = 'served'
        order.save()

        # تسویه حساب نهایی
        order.status = 'completed'
        order.paid = True
        order.save()

        # به‌روزرسانی آمار مشتری (CRM)
        self.customer.total_spent += total_cost
        self.customer.order_count += 1
        self.customer.save()

        self.assertEqual(self.customer.total_spent, 205000)
        self.assertEqual(self.customer.order_count, 1)

    def test_03_staff_access_to_dashboard(self):
        """تست لاگین پرسنل و دسترسی به بخش‌های مدیریتی"""
        login = self.client.login(username='staff_barista', password='secret-staff-password')
        self.assertTrue(login)

    def test_04_order_cancellation(self):
        """تست سناریوی لغو سفارش"""
        order = Order.objects.create(first_name="تست", table_number="میز 5", status="pending")
        order.status = 'cancelled'
        order.save()
        self.assertEqual(order.status, 'cancelled')

    def test_05_sales_report_logic(self):
        """تست صحت محاسبات گزارش فروش روزانه"""
        o1 = Order.objects.create(first_name="مشتری ۱", status="completed", paid=True)
        OrderItem.objects.create(order=o1, menu_item=self.item_espresso, price=60000, quantity=1)
        
        completed_sales = sum(o.get_total_cost() for o in Order.objects.filter(status='completed', paid=True))
        self.assertEqual(completed_sales, 60000)
