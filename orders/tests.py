from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from io import BytesIO

from .models import MenuCategory, MenuItem, Order, OrderItem, Reservation


class DemoFlowTests(TestCase):
    def test_checkout_and_repeat_submission(self):
        category = MenuCategory.objects.create(name="Coffee")
        product = MenuItem.objects.create(category=category, name="Latte", price=50000, is_featured=True)
        self.assertContains(self.client.get("/"), "Latte")
        self.client.post(f"/cart/add/{product.pk}/")
        self.assertContains(self.client.get("/cart/"), "Latte")
        payload = {"first_name": "Demo", "phone": "09120000000", "table_number": "1"}
        self.assertContains(self.client.post("/cart/create/", payload), "Demo")
        self.assertRedirects(self.client.post("/cart/create/", payload), "/cart/")
        self.client.post(f"/cart/add/{product.pk}/")
        self.assertTrue(self.client.post("/cart/create/", payload).context["form"].errors)
        self.assertEqual(Order.objects.get().get_total_cost(), 50000)

    def test_waiter_call(self):
        url = "/cart/api/waiter-calls/live/"
        self.assertEqual(self.client.get(url).status_code, 302)
        response = self.client.post("/cart/api/call-waiter/", {"table_number": "1", "reason": "bill"})
        call_id = response.json()["call_id"]
        self.client.force_login(get_user_model().objects.create_superuser(username="demo"))
        self.assertEqual(self.client.get("/admin/").status_code, 200)
        self.assertEqual(self.client.get("/tables/").status_code, 200)
        self.assertEqual(self.client.get(url).json()["calls"][0]["id"], call_id)
        self.client.post(f"/cart/api/waiter-calls/{call_id}/resolve/")
        self.assertEqual(self.client.get(url).json()["calls"], [])

    def test_reservation(self):
        self.assertEqual(self.client.get("/cart/reserve/").status_code, 200)
        response = self.client.post("/cart/reserve/", {
            "customer_name": "Demo", "phone": "09120000000", "guests_count": "3",
            "reservation_date": "2030-01-01", "reservation_time": "18:00",
        })
        self.assertTemplateUsed(response, "orders/reservation_success.html")
        self.assertEqual(Reservation.objects.get().guests_count, 3)

    def test_invalid_reservations(self):
        data = dict(customer_name="Demo", phone="09120000000", guests_count=2,
                    reservation_date="2030-05-01", reservation_time="15:00")
        for change in (dict(guests_count=31), dict(guests_count=0), dict(phone=""),
                       dict(reservation_time="25:00"), dict(reservation_date="2020-01-01")):
            self.assertTemplateUsed(self.client.post("/cart/reserve/", data | change), "orders/reserve_table.html")
        self.assertFalse(Reservation.objects.exists())

    def test_cart_changes_and_removal(self):
        product = MenuItem.objects.create(category=MenuCategory.objects.create(name="Coffee"), name="Latte", price=10)
        url = f"/cart/add/{product.pk}/"
        for quantity in (1, 2, 0, 21):
            self.client.post(url, {"quantity": quantity})
        self.assertEqual(self.client.get("/cart/").context["cart"].get_total_price(), 30)
        self.client.post(f"/cart/remove/{product.pk}/")
        self.assertRedirects(self.client.get("/cart/create/"), "/cart/")

    def test_disabled_menu(self):
        product = MenuItem.objects.create(category=MenuCategory.objects.create(name="Coffee"), name="Latte", price=10, is_featured=True)
        url = f"/cart/add/{product.pk}/"
        self.client.post(url)
        product.is_active = False
        product.save()
        self.assertNotContains(self.client.get("/"), "Latte")
        self.assertEqual(self.client.post(url).status_code, 404)
        self.assertRedirects(self.client.get("/cart/create/"), "/cart/")

    def test_full_cafe_takeaway_and_cancel(self):
        for number in range(1, 11):
            Order.objects.create(table_number=f"میز {number}", status="served")
        product = MenuItem.objects.create(category=MenuCategory.objects.create(name="Tea"), name="Tea", price=15)
        self.client.post(f"/cart/add/{product.pk}/")
        self.assertEqual(self.client.get("/cart/create/").context["available_tables"], [])
        self.client.post("/cart/create/", dict(first_name="Demo", phone="09120000000", table_number="takeaway"))
        order = Order.objects.get(first_name="Demo")
        self.assertIn("بیرون", order.table_number)
        self.client.force_login(get_user_model().objects.create_superuser(username="demo"))
        self.client.post(f"/cart/order/{order.pk}/update-status/", {"status":"cancelled"})
        order.refresh_from_db()
        self.assertEqual(order.status, "cancelled")
        self.assertFalse(order.paid)

    def test_staff_only_and_invalid_calls(self):
        self.client.force_login(get_user_model().objects.create_user(username="guest"))
        for route in ("dashboard/", "api/active-calls/", "api/check-new-orders/", "api/waiter-calls/live/", "tables/check-orders/"):
            self.assertEqual(self.client.get("/cart/" + route).status_code, 302)
        for table in ("0", "11", "", "x"):
            self.assertEqual(self.client.post("/cart/api/call-waiter/", {"table_number":table}).status_code, 400)

    def test_admin_menu_history(self):
        self.client.force_login(get_user_model().objects.create_superuser(username="demo"))
        category = MenuCategory.objects.create(name="Coffee")
        url = "/admin/orders/menuitem/"
        data = dict(category=category.pk, name="Latte", price=100, sort_order=1, is_active="on")
        self.client.post(url + "add/", data)
        item = MenuItem.objects.get()
        self.client.post(f"{url}{item.pk}/change/", data | {"price": 120})
        self.assertContains(self.client.get("/"), "120")
        order = Order.objects.create(first_name="Demo")
        order.items.create(menu_item=item, price=120, quantity=2)
        for obj in (item, category):
            self.client.post(f"/admin/orders/{obj._meta.model_name}/{obj.pk}/delete/", {"post":"yes"})
            self.assertEqual(order.get_total_cost(), 240)
        unused = MenuItem.objects.create(category=category, name="Tea", price=10)
        self.client.post(f"{url}{unused.pk}/delete/", {"post":"yes"})
        self.assertFalse(MenuItem.objects.filter(pk=unused.pk).exists())

    def test_admin_pages_and_actions(self):
        self.client.force_login(get_user_model().objects.create_superuser(username="demo"))
        order = Order.objects.create(first_name="Demo", table_number="میز 1")
        reservation = Reservation.objects.create(customer_name="Demo", phone="09120000000",
                                                 reservation_date="2030-01-01", reservation_time="18:00")
        for model in ("order", "reservation", "menuitem", "menucategory", "heroslide", "cafesettings"):
            for suffix in ("", "add/"):
                self.assertEqual(self.client.get(f"/admin/orders/{model}/{suffix}").status_code, 200)
        for obj, actions in (
            (order, [("preparing", "preparing"), ("served", "served"), ("completed_and_paid", "completed")]),
            (reservation, [("confirmed", "confirmed"), ("completed", "completed"), ("rejected", "rejected")]),
        ):
            url = f"/admin/orders/{obj._meta.model_name}/"
            self.assertContains(self.client.get(url + "?q=Demo"), "Demo")
            self.assertEqual(self.client.get(f"{url}{obj.pk}/change/").status_code, 200)
            for action, status in actions:
                self.client.post(url, {"action":"mark_as_" + action, "_selected_action":obj.pk})
                obj.refresh_from_db()
                self.assertEqual(obj.status, status)
        self.assertTrue(order.paid)


class AdminSalesToolsTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(username="sales-admin")
        self.client.force_login(self.user)
        self.category = MenuCategory.objects.create(name="Coffee")
        self.product = MenuItem.objects.create(category=self.category, name="Latte", price=50000)
        self.order = Order.objects.create(
            first_name="Demo",
            phone="09120000000",
            table_number="میز 1",
            status="served",
            paid=True,
        )
        OrderItem.objects.create(order=self.order, menu_item=self.product, price=50000, quantity=2)

    def test_quick_status_endpoint(self):
        url = reverse("admin:orders_order_set_status", args=[self.order.pk])
        response = self.client.post(
            url,
            {"status": "preparing"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["ok"])
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "preparing")

        response = self.client.post(
            url,
            {"status": "completed"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertTrue(response.json()["ok"])
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "completed")
        self.assertTrue(self.order.paid)

    def test_invoice_page(self):
        response = self.client.get(reverse("admin:orders_order_invoice", args=[self.order.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Latte")
        self.assertContains(response, "100,000")
        self.assertContains(response, "چاپ فاکتور")

    def test_sales_report_and_exports(self):
        report_url = reverse("admin:orders_order_sales_report")
        response = self.client.get(report_url, {"period": "daily"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "100,000")
        self.assertContains(response, "Latte")

        monthly_response = self.client.get(report_url, {"period": "monthly"})
        self.assertEqual(monthly_response.status_code, 200)
        self.assertContains(monthly_response, "100,000")

        xlsx_response = self.client.get(report_url, {"period": "daily", "export": "xlsx"})
        self.assertEqual(xlsx_response.status_code, 200)
        self.assertEqual(
            xlsx_response["Content-Type"],
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        from openpyxl import load_workbook

        workbook = load_workbook(BytesIO(xlsx_response.content))
        self.assertEqual(workbook["گزارش فروش"]["A1"].value, "گزارش فروش روزانه")

        pdf_response = self.client.get(report_url, {"period": "daily", "export": "pdf"})
        self.assertEqual(pdf_response.status_code, 200)
        self.assertEqual(pdf_response["Content-Type"], "application/pdf")
        self.assertTrue(pdf_response.content.startswith(b"%PDF"))

    def test_staff_report_routes(self):
        response = self.client.get(reverse("orders:sales_report"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Latte")

        response = self.client.get(reverse("orders:export_sales_excel"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response["Content-Type"],
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
