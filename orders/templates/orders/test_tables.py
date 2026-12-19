import pytest
from django.urls import reverse
from django.contrib.auth import get_user_model
from orders.models import MenuCategory, MenuItem, Order, OrderItem

User = get_user_model()


@pytest.fixture
def cafe_setup(db):
    """
    راه‌اندازی داده‌های پایه:
    - ایجاد ادمین (کافه‌من)
    - ایجاد دسته‌بندی و آیتم‌های منو
    """
    admin_user = User.objects.create_superuser(
        username="cafeman",
        email="cafeman@cafe.com",
        password="securepassword123"
    )

    category = MenuCategory.objects.create(name="نوشیدنی گرم", sort_order=1)
    
    espresso = MenuItem.objects.create(
        category=category,
        name="اسپرسو دوبل",
        price=55000,
        is_active=True
    )
    
    cheesecake = MenuItem.objects.create(
        category=category,
        name="چیز کیک نیویورکی",
        price=85000,
        is_active=True
    )

    return {
        "admin": admin_user,
        "espresso": espresso,
        "cheesecake": cheesecake,
    }


@pytest.mark.django_db
class TestCafeOrderingAndDashboard:

    def test_table_1_ordering_flow(self, client, cafe_setup):
        """
        تست ۱: سفارش مشتری برای میز ۱ و بررسی ثبت صحیح شماره میز و آیتم‌ها در دیتابیس
        """
        # ۱. مشتری وارد شده و شماره میز ۱ در سشن ذخیره می‌شود
        session = client.session
        session['table_number'] = 1
        session.save()

        # ۲. اضافه کردن اسپرسو به سبد خرید
        add_url = reverse("orders:cart_add", args=[cafe_setup["espresso"].id])
        client.post(add_url, {"quantity": 2, "override": False})

        # ۳. ثبت نهایی سفارش توسط مشتری
        order_url = reverse("orders:order_create")
        payload = {
            "first_name": "شهاب",
            "last_name": "صفری",
            "phone": "09123456789",
        }
        response = client.post(order_url, payload)
        assert response.status_code == 200

        # بررسی در دیتابیس: باید سفارشی برای 'میز 1' با وضعیت 'pending' ساخته شده باشد
        order = Order.objects.filter(phone="09123456789").first()
        assert order is not None
        assert order.table_number == "میز 1"
        assert order.status == "pending"
        assert order.items.count() == 1
        assert order.items.first().quantity == 2
        assert order.get_total_cost() == 110000

    def test_dashboard_access_control(self, client, cafe_setup):
        """
        تست ۲: امنیت؛ کاربر عادی نباید بدون لاگین ادمین/پرسنل به داشبورد دسترسی داشته باشد
        """
        dashboard_url = reverse("orders:tables_dashboard")
        response = client.get(dashboard_url)
        # باید به صفحه لاگین ریدایرکت شود (کد ۳۰۲)
        assert response.status_code == 302
        assert "/admin/login/" in response.url

    def test_dashboard_shows_active_order_for_table_1(self, client, cafe_setup):
        """
        تست ۳: کافه‌من لاگین کرده و داشبورد سفارش فعال میز ۱ را نشان می‌دهد
        """
        # ایجاد یک سفارش نمونه برای میز ۱
        order = Order.objects.create(
            first_name="مشتری تست",
            phone="09000000000",
            table_number="میز 1",
            status="pending"
        )
        OrderItem.objects.create(
            order=order,
            menu_item=cafe_setup["espresso"],
            price=cafe_setup["espresso"].price,
            quantity=1
        )

        # لاگین کافه‌من
        client.force_login(cafe_setup["admin"])

        # باز کردن داشبورد
        dashboard_url = reverse("orders:tables_dashboard")
        response = client.get(dashboard_url)
        assert response.status_code == 200

        # بررسی وجود ساختار میز ۱ و فعال بودن آن در context ویو
        tables_data = response.context["tables_data"]
        table_1_data = next((t for t in tables_data if t["name"] == "میز 1"), None)
        assert table_1_data is not None
        assert table_1_data["has_order"] is True
        assert table_1_data["order_count"] == 1

        # کلیک روی میز ۱ (?table=میز 1)
        response_detail = client.get(f"{dashboard_url}?table=میز 1")
        assert response_detail.status_code == 200
        assert len(response_detail.context["displayed_orders"]) == 1
        assert response_detail.context["displayed_orders"][0].id == order.id

    def test_cafeman_status_lifecycle_updates(self, client, cafe_setup):
        """
        تست ۴: چرخه کامل کار کافه‌من:
        pending -> preparing -> completed (و آزاد شدن میز)
        """
        order = Order.objects.create(
            first_name="امیر",
            phone="09111111111",
            table_number="میز 1",
            status="pending"
        )

        client.force_login(cafe_setup["admin"])
        update_url = reverse("orders:update_order_status", args=[order.id])

        # گام اول: کافه‌من سفارش را تأیید و آماده‌سازی می‌کند
        response1 = client.post(update_url, {"status": "preparing", "table": "میز 1"})
        assert response1.status_code == 302
        order.refresh_from_db()
        assert order.status == "preparing"

        # گام دوم: سفارش آماده شده و تحویل داده می‌شود (completed)
        response2 = client.post(update_url, {"status": "completed", "table": "میز 1"})
        assert response2.status_code == 302
        order.refresh_from_db()
        assert order.status == "completed"

        # گام سوم: حالا که سفارش تحویل شده، میز ۱ در داشبورد باید خالی (خاموش) شود
        dashboard_url = reverse("orders:tables_dashboard")
        response_dash = client.get(dashboard_url)
        tables_data = response_dash.context["tables_data"]
        table_1_data = next((t for t in tables_data if t["name"] == "میز 1"), None)
        assert table_1_data["has_order"] is False
        assert table_1_data["order_count"] == 0
