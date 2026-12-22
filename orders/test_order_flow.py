from django.test import TestCase
from django.urls import reverse

from .models import Customer, MenuCategory, MenuItem, Order, RestaurantTable


class CustomerOrderFlowTests(TestCase):
    def setUp(self):
        category = MenuCategory.objects.create(name="Coffee")
        self.product = MenuItem.objects.create(
            category=category,
            name="Latte",
            price=50000,
            is_active=True,
        )
        RestaurantTable.objects.create(number=1, is_active=True)

    def test_customer_can_add_to_cart_and_submit_order(self):
        add_response = self.client.post(
            reverse("orders:cart_add", args=[self.product.pk]),
            {"quantity": 2},
        )
        self.assertRedirects(add_response, reverse("orders:cart_detail"))

        cart_response = self.client.get(reverse("orders:cart_detail"))
        self.assertEqual(cart_response.status_code, 200)
        self.assertContains(cart_response, "Latte")
        self.assertContains(cart_response, "100000")

        checkout_response = self.client.get(reverse("orders:order_create"))
        self.assertEqual(checkout_response.status_code, 200)
        self.assertContains(checkout_response, 'name="first_name"')
        self.assertContains(checkout_response, 'name="phone"')

        order_response = self.client.post(
            reverse("orders:order_create"),
            {
                "first_name": "Demo",
                "last_name": "Customer",
                "phone": "09120000000",
                "table_number": "1",
                "address": "",
            },
        )
        order = Order.objects.get()
        self.assertRedirects(
            order_response,
            reverse("orders:order_invoice", args=[order.pk]),
        )
        self.assertEqual(order.table_number, "میز 1")
        self.assertEqual(order.get_total_cost(), 100000)
        self.assertEqual(order.items.get().quantity, 2)

        customer = Customer.objects.get(phone="09120000000")
        self.assertEqual(customer.order_count, 1)
        self.assertEqual(customer.total_spent, 100000)

        empty_cart_response = self.client.get(reverse("orders:cart_detail"))
        self.assertNotContains(empty_cart_response, "Latte")

    def test_invalid_checkout_keeps_cart_and_shows_form_errors(self):
        self.client.post(
            reverse("orders:cart_add", args=[self.product.pk]),
            {"quantity": 1},
        )

        response = self.client.post(
            reverse("orders:order_create"),
            {"first_name": "", "phone": "", "table_number": "1"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Latte")
        self.assertTrue(response.context["form"].errors)
        self.assertFalse(Order.objects.exists())
