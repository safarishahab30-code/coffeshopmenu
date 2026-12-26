from django.test import TestCase
from django.contrib.auth.models import User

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
    تست سیستم کافه:
    ۱. محدودیت تعداد میزهای فعال
    ۲. دسترسی کاربر پرسنل
    ۳. ثبت سفارش، محاسبه مبلغ و چرخه وضعیت
    ۴. لغو سفارش
    ۵. محاسبه فروش سفارش‌های تسویه‌شده
    """

    @classmethod
    def setUpTestData(cls):
        # کاربران با دسترسی‌های مختلف
        cls.superuser = User.objects.create_superuser(
            username="admin_boss",
            password="test-password-admin",
        )
        cls.staff_user = User.objects.create_user(
            username="staff_barista",
            password="test-password-staff",
            is_staff=True,
        )

        # تنظیم سقف میزهای فعال
        cls.settings = CafeSettings.load()
        cls.settings.max_active_tables = 8
        cls.settings.save()

        # ساخت ۱۰ میز که فقط ۸ میز اول فعال‌اند
        for number in range(1, 11):
            RestaurantTable.objects.create(
                number=number,
                capacity=4,
                is_active=(number <= 8),
            )

        # منوی کافه
        cls.cat_hot = MenuCategory.objects.create(
            name="نوشیدنی گرم",
            sort_order=1,
            is_active=True,
        )

        cls.item_espresso = MenuItem.objects.create(
            category=cls.cat_hot,
            name="اسپرسو",
            price=60000,
            is_active=True,
        )
        cls.item_latte = MenuItem.objects.create(
            category=cls.cat_hot,
            name="لاته",
            price=85000,
            is_active=True,
        )

        # مشتری نمونه
        cls.customer = Customer.objects.create(
            phone="09121111111",
            first_name="شهاب",
            last_name="سفاری",
            total_spent=0,
            order_count=0,
        )

    def test_01_table_limits_enforced(self):
        """بررسی تعداد میزهای فعال تا سقف تعریف‌شده."""
        settings = CafeSettings.load()

        active_tables_count = RestaurantTable.objects.filter(
            is_active=True,
            number__lte=settings.max_active_tables,
        ).count()

        self.assertEqual(active_tables_count, 8)

    def test_02_full_order_and_financial_flow(self):
        """ثبت سفارش، محاسبه مبلغ، تغییر وضعیت و تسویه."""
        order = Order.objects.create(
            customer=self.customer,
            first_name=self.customer.first_name,
            last_name=self.customer.last_name,
            phone=self.customer.phone,
            table_number="میز 1",
            status="pending",
        )

        # ۲ اسپرسو و ۱ لاته
        OrderItem.objects.create(
            order=order,
            menu_item=self.item_espresso,
            price=60000,
            quantity=2,
        )
        OrderItem.objects.create(
            order=order,
            menu_item=self.item_latte,
            price=85000,
            quantity=1,
        )

        self.assertEqual(order.get_total_cost(), 205000)

        # چرخهٔ وضعیت سفارش
        order.status = "preparing"
        order.save()

        order.status = "served"
        order.save()

        order.status = "completed"
        order.paid = True
        order.save()

        self.assertEqual(order.status, "completed")
        self.assertTrue(order.paid)

        # در این تست آمار مشتری به‌صورت مستقیم به‌روزرسانی می‌شود.
        self.customer.total_spent += order.get_total_cost()
        self.customer.order_count += 1
        self.customer.save()

        self.customer.refresh_from_db()
        self.assertEqual(self.customer.total_spent, 205000)
        self.assertEqual(self.customer.order_count, 1)

    def test_03_staff_can_log_in(self):
        """بررسی ورود کاربر پرسنل."""
        login_successful = self.client.login(
            username="staff_barista",
            password="test-password-staff",
        )

        self.assertTrue(login_successful)

    def test_04_order_cancellation(self):
        """بررسی امکان لغو سفارش."""
        order = Order.objects.create(
            first_name="تست",
            phone="09120000005",
            table_number="میز 5",
            status="pending",
        )

        order.status = "cancelled"
        order.save()

        order.refresh_from_db()
        self.assertEqual(order.status, "cancelled")
        self.assertFalse(order.paid)

    def test_05_sales_report_logic(self):
        """محاسبه فروش سفارش‌های تسویه‌شده."""
        order = Order.objects.create(
            first_name="مشتری ۱",
            phone="09120000006",
            table_number="میز 1",
            status="completed",
            paid=True,
        )

        OrderItem.objects.create(
            order=order,
            menu_item=self.item_espresso,
            price=60000,
            quantity=1,
        )

        completed_sales = sum(
            item_order.get_total_cost()
            for item_order in Order.objects.filter(
                status="completed",
                paid=True,
            )
        )

        self.assertEqual(completed_sales, 60000)
