from django.contrib.auth import get_user_model
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from playwright.sync_api import sync_playwright, expect

from .models import MenuCategory, MenuItem, Order, Reservation


class BrowserDemo(StaticLiveServerTestCase):
    def test_demo(self):
        get_user_model().objects.create_superuser(username="demo", password="demo-only")
        category = MenuCategory.objects.create(name="Coffee")
        MenuItem.objects.create(category=category, name="Latte", price=50000, is_featured=True)
        errors = []
        with sync_playwright() as driver:
            browser = driver.chromium.launch(channel="chrome", headless=True)
            customer = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True)
            staff = browser.new_page()
            for page in (customer, staff):
                page.set_default_timeout(8000)
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on("response", lambda response: errors.append(response.url) if response.status >= 400 else None)
            staff.goto(self.live_server_url + "/tables/")
            staff.fill("#id_username", "demo")
            staff.fill("#id_password", "demo-only")
            staff.click('input[type="submit"]')
            expect(staff.locator(".table-card")).to_have_count(11)
            customer.goto(self.live_server_url)
            customer.click(".btn-call-nav")
            customer.fill("#waiterTableInput", "1")
            customer.select_option("#waiterReasonInput", "bill")
            customer.click("#waiterSubmitBtn")
            expect(customer.locator("#waiterCallNotice")).to_be_visible()
            expect(staff.locator(".table-card.calling-waiter")).to_have_count(1)
            staff.click(".alert-card-item button")
            expect(staff.locator(".alert-card-item")).to_have_count(0)
            customer.locator(".sidebar-link").nth(1).click()
            customer.click(".btn-add:visible")
            customer.click(".btn-cart-nav")
            customer.fill('[name="quantity"]', "2")
            customer.press('[name="quantity"]', "Tab")
            expect(customer.locator("body")).to_contain_text("100000")
            customer.click('a[href="/cart/create/"]')
            customer.fill("#id_first_name", "Demo")
            customer.fill("#id_phone", "09120000000")
            customer.select_option("#table_number", "1")
            customer.click(".btn-primary-cafe")
            expect(customer.locator("body")).to_contain_text("Demo")
            staff.locator(".table-card .badge-active").first.click(timeout=11000)
            staff.click(".btn-preparing")
            staff.click(".btn-completed")
            expect(staff.locator(".badge-active")).to_have_count(0)
            customer.goto(self.live_server_url + "/cart/reserve/")
            for field, value in {"customer_name":"Demo", "phone":"09120000000", "reservation_date":"2030-01-01", "reservation_time":"18:00"}.items():
                customer.fill(f'[name="{field}"]', value)
            customer.click('button[type="submit"]')
            staff.goto(self.live_server_url + "/admin/orders/reservation/")
            expect(staff.locator("#result_list")).to_contain_text("Demo")
            browser.close()
        self.assertTrue(Order.objects.get().paid)
        self.assertEqual(Reservation.objects.count(), 1)
        self.assertEqual(errors, [])
